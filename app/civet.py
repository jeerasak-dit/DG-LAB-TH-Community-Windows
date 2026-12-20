import asyncio
from transports import WRITE, NOTIFY, BATTERY

class Civet:
    def __init__(self, emit):
        self.emit = emit
        self.client = None
        self.devices = []
        self.power_reply = None

    async def scan(self):
        from bleak import BleakScanner
        found = await BleakScanner.discover(timeout=8, return_adv=True)
        self.devices = [device for device, adv in found.values()
                        if any((name or '').startswith('47L124000') for name in (adv.local_name, device.name))]
        self.emit('civet-devices', [f'Civet • {device.address}' for device in self.devices])

    async def reconnect(self, address):
        await self.scan()
        index = next((i for i, device in enumerate(self.devices)
                      if device.address.casefold() == address.casefold()), None)
        if index is None:
            raise RuntimeError('ไม่พบ Civet เครื่องล่าสุด')
        await self.connect(index)

    async def connect(self, index):
        from bleak import BleakClient
        await self.close()
        client = BleakClient(self.devices[index], timeout=12, disconnected_callback=self.disconnected)
        self.client = client
        try:
            await client.connect()
            await client.start_notify(NOTIFY, self.notification)
            self.emit('civet-link', (self.devices[index].address, None))
            self.emit('civet-status', 'เชื่อม Civet แล้ว')
            try:
                battery = await asyncio.wait_for(client.read_gatt_char(BATTERY), 3)
                if battery and battery[0] <= 100:
                    self.emit('civet-link', (self.devices[index].address, battery[0]))
                    self.emit('civet-status', f'เชื่อม Civet แล้ว • แบต {battery[0]}%')
            except Exception:
                pass
        except BaseException:
            await self.close()
            raise

    def disconnected(self, client):
        if self.client is client:
            self.emit('civet-link', None)
            self.emit('civet-status', 'Civet ตัดการเชื่อมต่อ')
            self.emit('civet-pressure', None)

    def notification(self, _, data):
        if len(data) >= 5 and data[0] == 0x66 and self.power_reply and not self.power_reply.done():
            self.power_reply.set_result(tuple(data[1:5]))
        if len(data) == 17 and data[0] == 0xD0:
            self.emit('civet-pressure', int.from_bytes(data[8:10], 'little', signed=True) / 100)

    async def power_settings(self, values=None):
        client = self.client
        if not client or not client.is_connected:
            raise RuntimeError('เชื่อม Civet ก่อน')
        if values is not None:
            brightness, standby, auto_off, standby_brightness = values
            if not (1 <= brightness <= 100 and 0 <= standby_brightness <= brightness
                    and 1 <= standby <= 255 and 1 <= auto_off <= 255):
                raise ValueError('ค่า Power Saving ไม่ถูกต้อง')
            # Android encodes these four fields first, with neutral values for other settings.
            packet = bytes([0x66, *values]) + bytes.fromhex('0001010100000000')
            await asyncio.wait_for(client.write_gatt_char(WRITE, packet, response=True), 4)
        self.power_reply = asyncio.get_running_loop().create_future()
        try:
            await asyncio.wait_for(client.write_gatt_char(WRITE, bytes([0x66])+bytes(12), response=True), 4)
            readback = await asyncio.wait_for(self.power_reply, 3)
        except asyncio.TimeoutError as exc:
            raise RuntimeError('Civet ไม่ตอบค่าประหยัดพลังงาน') from exc
        finally:
            self.power_reply = None
        self.emit('civet-power', readback)
        if values is not None and tuple(values) != readback:
            raise RuntimeError('ค่า Power Saving ที่อ่านกลับต่างจากค่าที่ส่ง')

    async def setting(self, action):
        if not self.client or not self.client.is_connected:
            raise RuntimeError('เชื่อม Civet ก่อน')
        if action in ('start', 'stop'):
            data = bytes([0x50, 1, 0xD0 if action == 'start' else 0]) + bytes(14)
        elif action == 'zero':
            data = bytes.fromhex('66000000000000000000000002')
        else:
            orientation = {'normal':1, 'flipped':3}[action]
            data = bytes([0x66]) + bytes(9) + bytes([orientation, 0, 0])
        await asyncio.wait_for(self.client.write_gatt_char(WRITE, data, response=True), 4)
        if action == 'stop':
            self.emit('civet-pressure', None)

    async def close(self):
        client = self.client
        if client:
            try:
                if client.is_connected:
                    try:
                        await self.setting('stop')
                    finally:
                        await client.disconnect()
            finally:
                self.client = None
                self.emit('civet-link', None)
                self.emit('civet-status', 'ยังไม่ได้เชื่อม Civet')
                self.emit('civet-pressure', None)
