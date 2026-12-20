"""Experimental offline Love Spouse Bluetooth output, independent of COYOTE GATT."""

import asyncio
import re
from dataclasses import dataclass
from time import monotonic
from uuid import UUID

MODELS = ('YCHT005', 'AATD688', 'AAGS080')
FAMILY = 'wbMSE'
MODES = tuple(range(1, 10))
MIN_DWELL = .32
STOP_DWELL = .7

# Captured classic commands for the wbMSE family documented in
# https://github.com/buttplugio/docs.buttplug.io/issues/2
# Catalog matches: arz321/MuSe-Protocol base/1250.json, 5827.json, and 8415.json.
PREFIX = bytes.fromhex('6d b6 43 ce 97 fe 42 7c')
COMMANDS = tuple(bytes.fromhex(data) for data in (
    'e5 15 7d', 'e4 9c 6c', 'e7 07 5e', 'e6 8e 4f', 'e1 31 3b',
    'e0 b8 2a', 'e3 23 18', 'e2 aa 09', 'ed 5d f1', 'ec d4 e0',
))

def valid_model_code(code):
    return isinstance(code, str) and re.fullmatch(r'[A-Z0-9][A-Z0-9-]{0,31}', code) is not None


def manufacturer_payload(family, command):
    if family != FAMILY or type(command) is not int or not 0 <= command < len(COMMANDS):
        raise ValueError('ตระกูล BLE หรือหมายเลขรูปแบบการสั่นไม่ถูกต้อง')
    return PREFIX + COMMANDS[command]


class WindowsBLEError(RuntimeError):
    def __init__(self, status, error):
        self.status = status
        self.error = error
        reason = f'{status} / {error}' if error else status
        super().__init__(f'Windows BLE: {reason}')


# The iOS reference carries the command at PDU byte 13. Windows GATT puts
# the 128-bit service UUID at byte 17 on the verified controller, after Flags
# and a short service UUID. Correct the channel-37 BLE whitening for that shift.
# Reference: https://github.com/buttplugio/docs.buttplug.io/issues/2
def _whitening_bytes(size):
    register = 37 | 0x40
    for _ in range(size):
        byte = 0
        for bit in range(8):
            outgoing = register & 1
            byte |= outgoing << bit
            register = (register >> 1) ^ (0x44 if outgoing else 0)
        yield byte


_WHITENING = bytes(_whitening_bytes(29))
_WINDOWS_GATT_MASK = bytes(a ^ b for a, b in zip(_WHITENING[15:26], _WHITENING[17:28]))
_WINDOWS_GATT_TAIL = bytes((0x0b ^ _WHITENING[24] ^ _WHITENING[28],)) + bytes.fromhex('4a8b0019')


def windows_command_uuid(family, command):
    payload = manufacturer_payload(family, command)
    on_air = bytes(byte ^ mask for byte, mask in zip(payload, _WINDOWS_GATT_MASK))
    # A BLE advertisement serializes the UUID least-significant octet first.
    return UUID(bytes=(on_air + _WINDOWS_GATT_TAIL)[::-1])


class WindowsAdvertiser:
    """Windows BLE GATT advertising. STARTED is a radio status, not a device ACK."""

    stop_dwell = 1.5

    def __init__(self):
        self._providers = {}
        self._active = None

    @staticmethod
    async def radio_status():
        from winrt.windows.devices.bluetooth import BluetoothAdapter

        adapter = await BluetoothAdapter.get_default_async()
        if adapter is None:
            return 'NOT_FOUND', None, None
        radio = await adapter.get_radio_async()
        state = radio.state.name if radio is not None else 'UNKNOWN'
        return state, adapter.is_low_energy_supported, adapter.is_peripheral_role_supported

    async def _provider(self, uuid):
        from winrt.windows.devices.bluetooth.genericattributeprofile import GattServiceProvider

        if uuid not in self._providers:
            result = await GattServiceProvider.create_async(uuid)
            if result.service_provider is None:
                raise WindowsBLEError('CREATE_SERVICE', result.error.name)
            self._providers[uuid] = result.service_provider
        return self._providers[uuid]

    async def stop(self):
        from winrt.windows.devices.bluetooth.genericattributeprofile import GattServiceProviderAdvertisementStatus as Status

        provider = self._active
        if provider is None:
            return
        terminal = (Status.CREATED, Status.STOPPED, Status.ABORTED)
        if provider.advertisement_status not in terminal:
            try:
                provider.stop_advertising()
            except OSError as error:
                # WinRT may retain STARTED after it has stopped this service.
                if error.winerror != -2147483634:  # E_ILLEGAL_METHOD_CALL
                    raise
        self._active = None
        # Give Windows time to clear the previous service from advertising.
        await asyncio.sleep(.15)

    async def _publish(self, uuid, timeout=1.5, transitions=None):
        from winrt.windows.devices.bluetooth.genericattributeprofile import (
            GattServiceProviderAdvertisingParameters,
            GattServiceProviderAdvertisementStatus as Status,
        )

        provider = await self._provider(uuid)
        if provider is self._active and provider.advertisement_status == Status.STARTED:
            return
        await self.stop()

        params = GattServiceProviderAdvertisingParameters()
        params.is_connectable = True
        params.is_discoverable = True
        errors = []
        announced = False

        def on_status_changed(_, event):
            nonlocal announced
            if transitions is not None:
                transitions.append(f'{event.status.name}/{event.error.name}')
            if event.status == Status.STARTED and event.error.name == 'SUCCESS':
                announced = True
            if event.error.name != 'SUCCESS':
                errors.append(event.error.name)

        token = provider.add_advertisement_status_changed(on_status_changed)
        started = False
        try:
            self._active = provider
            provider.start_advertising(params)
            deadline = monotonic() + timeout
            while monotonic() < deadline:
                status = provider.advertisement_status
                if status == Status.STARTED and announced:
                    started = True
                    return
                if status == Status.STARTED_WITHOUT_ALL_ADVERTISEMENT_DATA:
                    raise WindowsBLEError(status.name, 'INCOMPLETE_ADVERTISEMENT')
                if status == Status.ABORTED and errors:
                    break
                await asyncio.sleep(.03)
            raise WindowsBLEError(provider.advertisement_status.name, errors[-1] if errors else '')
        except OSError as error:
            raise WindowsBLEError(provider.advertisement_status.name, str(error)) from error
        finally:
            provider.remove_advertisement_status_changed(token)
            if not started:
                await self.stop()

    async def send(self, family, command):
        uuid = windows_command_uuid(family, command)
        if command:
            # Prepare STOP before allowing the first nonzero output.
            await self._provider(windows_command_uuid(family, 0))
        await self._publish(uuid, 3 if not command else 1.5)

    async def test_radio(self, log=None):
        from winrt.windows.devices.bluetooth.genericattributeprofile import GattServiceProviderAdvertisementStatus as Status

        # These custom UUIDs contain no Love Spouse command.
        first = UUID('ea4ea047-2947-4ef5-8cfa-99584619fa09')
        second = UUID('814f1902-3551-4a83-afab-5d2e8e57c385')
        for index, (uuid, hold) in enumerate(((first, .4), (first, .8), (second, 1.2), (first, .4)), 1):
            transitions = []
            try:
                await self._publish(uuid, transitions=transitions)
                await asyncio.sleep(hold)
                status = self._active.advertisement_status
                if status != Status.STARTED:
                    raise WindowsBLEError(status.name, 'TX_INTERRUPTED')
            finally:
                await self.stop()
                if log:
                    log(f'GATT TX {index}/4: {", ".join(transitions) or "no status event"}')


@dataclass(frozen=True)
class LoveSettings:
    model: str
    family: str
    source: str = 'solo'
    style: str = 'standard'
    mode: int = 1
    strength: int = 35
    thresholds: tuple = (34,67)
    mapped_modes: tuple = (1,2,3)
    delay_ms: int = 0
    duration_ms: int = 300000
    sequence: tuple = ()

    def validate(self):
        from core import bounded
        if not valid_model_code(self.model) or self.family != FAMILY:
            raise ValueError('เลือกหมายเลขรุ่นและตระกูล BLE ของช่อง C')
        if self.source not in ('solo','parallel','a','b','max') or self.style not in ('standard','custom'):
            raise ValueError('การตั้งค่าช่อง C ไม่ถูกต้อง')
        if self.source in ('a','b','max') and self.style!='custom':
            raise ValueError('ช่อง C แบบตาม A/B ต้องใช้กำหนดความแรง')
        bounded(self.mode,1,9,'รูปแบบสั่น')
        bounded(self.strength,0,100,'ความแรง C')
        bounded(self.thresholds[0],1,98,'เกณฑ์กลาง')
        bounded(self.thresholds[1],self.thresholds[0]+1,100,'เกณฑ์สูง')
        for mode in self.mapped_modes:
            bounded(mode,1,9,'รูปแบบสั่นสำหรับความแรง')
        bounded(self.delay_ms,0,3600000,'หน่วง C')
        bounded(self.duration_ms,1,3600000,'เวลา C')
        if len(self.sequence)>30:
            raise ValueError('ลำดับ C รองรับได้สูงสุด 30 ช่วง')
        for percent,duration in self.sequence:
            bounded(percent,0,100,'ความแรงช่วง C')
            bounded(duration,320,3600000,'เวลาช่วง C (ms)')
        return self

    def command(self, levels, elapsed=0):
        if self.style == 'standard':
            return self.mode
        level = self.strength
        if self.source in ('a','b','max'):
            source = {'a':levels[0],'b':levels[1],'max':max(levels)}[self.source]
            level *= source / 100
        elif self.sequence:
            phase = elapsed*1000 % sum(duration for _,duration in self.sequence)
            for percent,duration in self.sequence:
                if phase<duration:
                    level = min(level,percent)
                    break
                phase -= duration
        if level <= 0:
            return 0
        low,high = self.thresholds
        return self.mapped_modes[(level>=low)+(level>=high)]


class LoveChannel:
    """A separate task prevents Windows advertisement timing from blocking COYOTE's loop."""

    def __init__(self, emit, publisher=None, heartbeat=None):
        self.emit = emit
        self.heartbeat = heartbeat
        self.publisher = publisher or WindowsAdvertiser()
        self.task = None
        self.settings = None
        self.muted = False
        self.stop_requested = False
        self.levels = (0.,0.)
        self.ticked = 0.
        self._simulated = False

    def start(self, settings, *, simulated=False, probe=False, publisher=None):
        if self.task is not None:
            raise RuntimeError('หยุดช่อง C ก่อนเริ่มใหม่')
        self.settings = settings.validate()
        self.stop_requested = False
        self.muted = False
        self.levels = (0.,0.)
        self.ticked = monotonic()
        self._simulated = simulated
        self.task = asyncio.create_task(self._run(probe,publisher or self.publisher))
        self.emit('love-state',True)

    def update(self, settings):
        if self.task and self.settings and (settings.model,settings.family,settings.source)==(
                self.settings.model,self.settings.family,self.settings.source):
            try:
                self.settings = settings.validate()
            except ValueError:
                return

    def follow(self, commands, limits, muted):
        if self.settings is not None and self.settings.source!='solo':
            self.levels = tuple(100*value/cap if cap else 0. for value,cap in zip(commands,limits))
            self.muted = muted
            self.ticked = monotonic()

    def request_stop(self, *, linked_only=False):
        if not linked_only or (self.settings is not None and self.settings.source!='solo'):
            self.stop_requested = True

    async def stop(self):
        self.request_stop()
        if self.task is not None:
            await self.task

    async def _send_output(self, publisher, family, command):
        self.emit('love-output', (command, 'sending', ''))
        try:
            await publisher.send(family,command)
        except Exception as error:
            self.emit('love-output', (command, 'failed', str(error)))
            raise
        self.emit('love-output', (command, 'sent', ''))

    async def _run(self, probe, publisher):
        started = monotonic()
        family = self.settings.family
        sent = None
        changed = started-MIN_DWELL
        vibrate_sent = False
        failure = None
        try:
            while not self.stop_requested:
                if not self._simulated and not getattr(publisher,'available',True):
                    raise ConnectionError('ยังไม่ได้เชื่อมตัวส่ง Android ผ่าน USB')
                now = monotonic()
                settings = self.settings
                elapsed = now-started
                delay = settings.delay_ms/1000
                end = delay+settings.duration_ms/1000
                if elapsed >= end or (settings.source!='solo' and now-self.ticked>1.5):
                    break
                if self.heartbeat and now-self.heartbeat()>2:
                    self.emit('love-status','หน้าจอไม่ตอบสนอง · กำลังหยุดช่อง C')
                    break
                command = 0 if self.muted or elapsed<delay else settings.command(self.levels,elapsed-delay)
                if command != sent and (command==0 or now-changed>=MIN_DWELL):
                    if self._simulated:
                        self.emit('love-output', (command, 'simulated', ''))
                    elif sent is not None or command:
                        await self._send_output(publisher,family,command)
                        vibrate_sent = vibrate_sent or bool(command)
                        if probe and sent is None and command:
                            started = monotonic()
                            elapsed = 0
                    sent = command
                    changed = monotonic()
                phase = 'muted' if self.muted else 'delay' if elapsed < delay else 'playing' if sent else 'zero'
                self.emit('love-tick',(sent or 0,elapsed,max(0.,end-elapsed),self._simulated,phase))
                await asyncio.sleep(.1)
        except Exception as error:
            failure=str(error)
            self.emit('love-status',failure)
        finally:
            if not self._simulated:
                self.emit('love-stopping',None)
                try:
                    await self._send_output(publisher,family,0)
                    await asyncio.sleep(getattr(publisher,'stop_dwell',STOP_DWELL))
                    self.emit('love-status','ส่ง STOP ช่อง C แล้ว · อุปกรณ์ไม่มีข้อความยืนยัน')
                    if probe and vibrate_sent:
                        self.emit('love-probe',(self.settings.model,family))
                except Exception as error:
                    message='ส่ง STOP ช่อง C ไม่สำเร็จ · '+str(error)
                    if failure and failure!=str(error):message=failure+' · '+message
                    self.emit('love-status',message)
                finally:
                    try:
                        await publisher.stop()
                    except Exception as error:
                        self.emit('love-status',str(error))
            self.task = None
            self.settings = None
            self.emit('love-state',False)
