"""DG-LAB Opossum V1 and PawPrint V1.1 Bluetooth codecs and sessions."""

import asyncio
from contextlib import suppress
from struct import pack, unpack

from core import bounded
from transports import BATTERY, NOTIFY, WRITE

ARM_BUTTONS = {0:'SEL 1', 1:'SEL 2', 2:'HOME', 8:'Up', 9:'Down', 10:'Left',
               11:'Right', 12:'B', 13:'A', 14:'G', 15:'D'}
NAMES = {'opossum': '47L127000', 'paw': '47L120300'}


def opp_pulse(a, b):
    if len(a) != 4 or len(b) != 4:
        raise ValueError('Opossum B0 requires four samples per channel')
    return bytes([0xb0]) + bytes(7) + bytes(bounded(n,0,100,'B0 A') for n in a) + bytes(4) + bytes(bounded(n,0,100,'B0 B') for n in b)


def opp_levels(a, b):
    return bytes((0xb3, bounded(a,0,200,'Opossum A'), bounded(b,0,200,'Opossum B')))


def opp_display(a, b):
    return bytes.fromhex('B2FFFF00FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF0809') + opp_levels(a,b)[1:]


def paw_settings(color, mode, values=()):
    color = bounded(color,1,6,'PawPrint indicator')
    if mode in (0, 0xd0):
        body = bytes(14) if mode == 0 else bytes([1])+bytes(13)
    elif mode == 3:
        event, low, high, reaction, rise, decrease, fall, increase = values
        body = pack('>BHHHBBBB', bounded(event,1,24,'event'), bounded(low,1,65535,'delay'),
                    bounded(high,low,65535,'delay'), bounded(reaction,1,65535,'reaction'),
                    bounded(rise,0,120,'rise'), bounded(decrease,0,255,'decrease'),
                    bounded(fall,0,120,'fall'), bounded(increase,0,255,'increase')) + bytes(3)
    elif mode == 4:
        pairs, cooldown = values
        pairs = [(bounded(event,0,24,'event'), bounded(chance,0,200,'probability')) for event,chance in pairs]
        assigned = [event for event,_ in pairs if event]
        if len(pairs)!=6 or len(set(assigned))!=len(assigned) or sum(p for e,p in pairs if e)>200:
            raise ValueError('PawPrint: use six slots, distinct event IDs and a total at most 100%')
        body = bytes(n for event,chance in pairs for n in (event,chance if event else 0))
        body += pack('>H', bounded(cooldown,0,65535,'cooldown'))
    elif mode == 15:
        event, pull, low, high, mapping = values
        body = bytes((bounded(event,1,24,'event'), bounded(pull,0,1,'pull-up'),
                      bounded(low,0,255,'voltage'), bounded(high,low,255,'voltage'),
                      bounded(mapping,0,255,'range'))) + bytes(9)
    elif mode == 5:
        event, release, kind, activate, clear, rise, decrease, fall, increase, motion, threshold, mapping = values
        flags = (bounded(release,0,1,'release') << 7) | (bounded(kind,0,1,'motion') << 6)
        flags |= (bounded(activate,0,7,'debounce') << 3) | bounded(clear,0,7,'debounce')
        body = bytes((bounded(event,0,24,'event'), flags, bounded(rise,0,120,'rise'),
                      bounded(decrease,0,255,'decrease'), bounded(fall,0,120,'fall'),
                      bounded(increase,0,255,'increase'), bounded(motion,0,24,'motion event')))
        if not kind:
            above, level = threshold
            body += pack('>BH', bounded(above,0,1,'comparison'), bounded(level,0,400,'acceleration')) + bytes(3)
        else:
            if len(threshold)!=6 or any(low>high for low,high in zip(threshold[::2],threshold[1::2])):
                raise ValueError('PawPrint: check XYZ lower and upper bounds')
            body += pack('6b', *(bounded(n,-128,127,'angle') for n in threshold))
        body += bytes([bounded(mapping,0,255,'range')])
    else:
        raise ValueError('Unknown PawPrint mode')
    return bytes((0x50,color,mode)) + body


def paw_lights(first, second=None, speed=0):
    first = bounded(first,0,7,'color')
    if second is None:
        return bytes((0x70,first))
    return bytes((0x70, first, bounded(second,0,7,'color'), bounded(speed,1,3,'speed')))


def paw_report(data):
    kind = data[0] if data else None
    if kind == 0x51 and len(data)==4 and data[2]==3 and data[3]<=100:
        return 'battery', data[3]
    if kind in (0x5a,0x5b,0x5c) and len(data)==(3 if kind==0x5b else 4) and 1<=data[2]<=24:
        return 'trigger', (kind, data[2], data[3] if len(data)==4 else None)
    if kind == 0xd0 and len(data)==9:
        x,y,z = unpack('3b',data[5:8])
        voltage = min(2.1, ((data[8]+4)//8)*.07)
        return 'sample', (bool(data[3]),data[4],x,y,z,voltage,data[2])
    if len(data)==14 and data[:2]==bytes((0xf1,0x61)):
        values = unpack('>6h',data[2:])
        return 'angles', tuple(max(-128,min(127,int(n/2))) for n in values)
    return None


class AccessoryLink:
    def __init__(self, kind, emit):
        self.kind = kind
        self.emit = emit
        self.devices = []
        self.client = None
        self.write_lock = asyncio.Lock()
        self.display_task = None
        self.display_levels = None
        self.display_error = None
        self.indicator = None

    @property
    def connected(self):
        return self.client is not None and self.client.is_connected

    def event(self, event, data):
        self.emit(f'{self.kind}-{event}',data)

    async def scan(self, latest=None):
        from bleak import BleakScanner
        found = await BleakScanner.discover(timeout=7, return_adv=True)
        def matches(device, adv, name):
            return any((n or '').startswith(name) for n in (device.name,adv.local_name))
        self.devices = [dev for dev,adv in found.values() if matches(dev,adv,NAMES[self.kind])]
        old = self.kind=='paw' and any(matches(dev,adv,'47L120100') for dev,adv in found.values())
        self.event('devices',([device.address for device in self.devices],old))
        if latest:
            index = next((i for i,d in enumerate(self.devices) if d.address.casefold()==latest.casefold()),None)
            if index is None:
                raise RuntimeError('Latest accessory was not found')
            await self.connect(index)

    async def connect(self, index):
        from bleak import BleakClient
        if not 0<=index<len(self.devices):
            raise ValueError('Select an accessory from the scan results')
        await self.close()
        device = self.devices[index]
        loop = asyncio.get_running_loop()
        client = BleakClient(device, timeout=12, disconnected_callback=lambda sender:loop.call_soon_threadsafe(self.disconnected,sender))
        self.client = client
        try:
            await client.connect()
            await client.start_notify(NOTIFY, lambda _,data:self.notification(client,bytes(data)))
            await self.write(paw_settings(1,0) if self.kind=='paw' else bytes((0x50,1,1)))
            if self.kind=='opossum':
                await self.silence()
            self.event('link',device.address)
            if self.kind=='opossum':
                with suppress(Exception):
                    await client.start_notify(BATTERY, lambda _,data:self.notify_battery(client,data))
                with suppress(Exception):
                    self.notify_battery(client,await asyncio.wait_for(client.read_gatt_char(BATTERY),3))
        except BaseException:
            await self.close()
            raise

    def disconnected(self, client):
        if self.client is client:
            self.client = None
            self.indicator = None
            self.event('link',None)

    def notify_battery(self, client, data):
        if self.client is client and len(data)==1 and data[0]<=100:
            self.event('battery',data[0])

    def notification(self, client, data):
        if self.client is not client:
            return
        if self.kind == 'paw':
            report = paw_report(data)
            if report:
                self.event(*report)
                if report[0]!='angles' and self.indicator!=data[1]:
                    self.indicator = data[1]
                    self.event('indicator',data[1])
        elif len(data)==3 and data[0]==0xb3 and max(data[1:])<=200:
            self.display_levels = tuple(data[1:])
            self.event('levels',self.display_levels)
            if self.display_task is None or self.display_task.done():
                self.display_task = asyncio.create_task(self.sync_display(client))
        elif len(data)==16 and data[0]==0xd0:
            mask = int.from_bytes(data[2:4],'big')
            self.event('buttons',(data[1],tuple(name for bit,name in ARM_BUTTONS.items() if mask & (1<<bit))))

    async def sync_display(self, client):
        while self.client is client and self.display_levels is not None:
            levels, self.display_levels = self.display_levels, None
            try:
                await self.write(opp_display(*levels))
                self.display_error = None
            except Exception as error:
                if self.display_error!=str(error):
                    self.display_error=str(error)
                    self.event('notice',f'B2: {error}')

    async def write(self, data):
        async with self.write_lock:
            if not self.connected:
                raise RuntimeError('Accessory is disconnected')
            await asyncio.wait_for(self.client.write_gatt_char(WRITE,data,response=True),2)

    async def silence(self):
        zero = (0,0,0,0)
        try:
            await self.write(opp_pulse(zero,zero))
        finally:
            await self.write(opp_levels(0,0))

    async def close(self):
        client = self.client
        if client is None:
            return
        try:
            if client.is_connected:
                try:
                    if self.kind=='paw':
                        await self.write(paw_settings(1,0))
                    else:
                        await self.silence()
                finally:
                    await client.disconnect()
        finally:
            self.disconnected(client)
