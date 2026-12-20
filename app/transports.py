"""Real transports and an isolated simulator. No connection occurs on import."""
import asyncio
import time
from core import SILENT, b0, bf

WRITE = '0000150a-0000-1000-8000-00805f9b34fb'
NOTIFY = '0000150b-0000-1000-8000-00805f9b34fb'
BATTERY = '00001500-0000-1000-8000-00805f9b34fb'

class Demo:
    interval = .1
    count = 1
    async def connect(self):
        self.actual = (0, 0)
    async def configure(self, limits, balance):
        bf(limits, balance)
    async def output(self, values, frames):
        b0(*values, frames[0][0], frames[1][0])
        self.actual = tuple(values)
    async def stop(self):
        self.actual = (0, 0)
    async def close(self):
        await self.stop()

class Bluetooth:
    interval = .1
    count = 1
    def __init__(self, device, emit):
        self.device = device; self.emit = emit
        self.actual = (0, 0); self.last_requested = None; self.seq = 0
        self.waiting = None; self.limits = (0, 0); self.failed = False
        self.hardware_waiting = None
        self.wheel_stops = [False,False]
        self.wheel_armed = False
        self.connecting = False
        self.closing = False

    @staticmethod
    async def scan(emit=None):
        from bleak import BleakScanner
        import sys
        remembered = []
        if sys.platform == 'win32':
            try:
                from windows_devices import remembered_coyotes
                remembered = await remembered_coyotes()
            except Exception as e:
                if emit: emit('log', f'อ่านอุปกรณ์ที่ Windows จำไว้ไม่สำเร็จ: {e}')
        try:
            devices = await BleakScanner.discover(timeout=12, return_adv=True)
        except Exception as e:
            if remembered:
                if emit: emit('log', f'สแกนสดไม่สำเร็จ ({e}) — แสดง COYOTE ที่ Windows จำไว้แทน ยังไม่ยืนยันว่าออนไลน์')
                return remembered
            raise RuntimeError('Windows เริ่มสแกน Bluetooth ไม่สำเร็จ: ' + str(e) + '\nลองเปิดโปรแกรมจากไฟล์ CoyoteThai.exe โดยตรง และตรวจสวิตช์ Bluetooth ของ Windows') from e
        if emit:
            emit('log', f'สแกน BLE สำเร็จ พบสัญญาณ {len(devices)} อุปกรณ์ (รวมอุปกรณ์ที่ไม่ใช่ COYOTE)')
        from verified_devices import addresses
        known = addresses()
        live = [(dev, adv.local_name or dev.name or 'COYOTE 3.0 • ยืนยันช่อง GATT ไว้แล้ว')
                for dev, adv in devices.values()
                if (adv.local_name or dev.name or '').startswith('47L121000') or dev.address.upper() in known]
        addresses = {dev.address.upper() for dev, _ in live}
        result = live + [(dev, name) for dev, name in remembered if dev.address.upper() not in addresses]
        if emit: emit('log', f'COYOTE: พบสัญญาณสด {len(live)} เครื่อง / Windows จำไว้ {len(remembered)} เครื่อง')
        return result

    async def connect(self):
        from bleak import BleakClient
        self.emit('log', 'กำลังเปิดการเชื่อมต่อ GATT กับ COYOTE 3.0')
        self.client = BleakClient(self.device, disconnected_callback=self._lost, timeout=12)
        self.connecting = True
        try:
            await self.client.connect()
            self.emit('log', 'GATT เชื่อมแล้ว — ตรวจช่องควบคุมและสมัครรับสถานะ')
            self.write_char = self.client.services.get_characteristic(WRITE)
            if not self.write_char or not self.client.services.get_characteristic(NOTIFY):
                raise RuntimeError('ไม่พบช่องสื่อสารของ COYOTE 3.0')
            await self.client.start_notify(NOTIFY, self._notify)
            self.emit('log', 'รับสถานะได้แล้ว — กำลังยืนยันระดับศูนย์')
            await self.configure((0, 0), (0, 0, 0, 0))
            await self.stop()
            try:
                from verified_devices import remember_connected
                remember_connected(self.client.address)
            except Exception as e:
                self.emit('log', f'บันทึกที่อยู่อุปกรณ์ไม่ได้: {e}')
            try:
                battery = await self.client.read_gatt_char(BATTERY)
                if battery: self.emit('battery', int(battery[0]))
                characteristic=self.client.services.get_characteristic(BATTERY)
                if characteristic and 'notify' in characteristic.properties:
                    await self.client.start_notify(characteristic,lambda _,data:self.emit('battery',int(data[0])) if data else None)
            except Exception:
                self.emit('log', 'อ่านแบตเตอรี่ไม่ได้ แต่เชื่อมต่อช่องควบคุมแล้ว')
        except BaseException:
            await self.client.disconnect()
            raise
        finally:
            self.connecting = False

    def _lost(self, _):
        self.failed = True
        if not (self.connecting or self.closing):
            self.emit('lost', 'Bluetooth ขาดการเชื่อมต่อ — หยุดส่งและต้องเชื่อมต่อใหม่')

    def reset_wheel_stops(self):
        self.wheel_stops[:] = [False,False]
        self.wheel_armed = True

    def gate_wheels(self, values):
        return tuple(0 if stopped else value for value,stopped in zip(values,self.wheel_stops))

    def _notify(self, _, data):
        self.emit('ble-log','RX 150B '+bytes(data).hex(' ').upper())
        if self.hardware_waiting:
            expected,future=self.hardware_waiting
            if bytes(data)==expected and not future.done():future.set_result(True)
        if len(data) >= 4 and data[0] == 0xB1:
            previous=self.actual
            self.actual = (data[2], data[3])
            if self.wheel_armed and data[1]==0:
                for ch,(before,after) in enumerate(zip(previous,self.actual)):
                    if before>0 and after==0 and not self.wheel_stops[ch]:
                        self.wheel_stops[ch]=True
                        self.emit('wheel-stop',ch)
                        self.emit('ble-log','WHEEL ZERO '+ 'AB'[ch])
            if any(v > l for v, l in zip(self.actual, self.limits)):
                self.failed = True
                self.emit('lost', 'ค่าที่อุปกรณ์รายงานเกินขีดจำกัด — หยุดการทำงาน')
            if self.waiting and data[1] == self.waiting[0] and not self.waiting[1].done():
                self.waiting[1].set_result(self.actual)
            self.emit('actual', self.actual)

    async def _write(self, data):
        if not self.client.is_connected:
            raise ConnectionError('Bluetooth ไม่ได้เชื่อมต่อ')
        self.emit('ble-log','TX 150A '+bytes(data).hex(' ').upper())
        try:
            await asyncio.wait_for(self.client.write_gatt_char(self.write_char, data, response=True), .8)
        except Exception as error:
            self.emit('ble-log','TX error '+str(error))
            raise

    async def hardware_options(self, profile=None, wheel=None):
        # Packet constants and firmware gate observed in the user-supplied APK.
        # These extensions are not part of the public BLE V3 specification.
        if profile not in (None,'standard','soft'):raise ValueError('โปรไฟล์ไม่ถูกต้อง')
        if wheel is not None and (type(wheel) is not int or not (1<=wheel<=50 or wheel==255)):raise ValueError('ข้อจำกัดล้อต้องเป็น 1–50 หรือปิด')
        version=await asyncio.wait_for(self.client.read_gatt_char('00001501-0000-1000-8000-00805f9b34fb'),5)
        if not version or version[0]==0:raise RuntimeError('อ่านเวอร์ชันฮาร์ดแวร์ไม่ได้ จึงไม่ส่งคำสั่งเพิ่มเติม')
        if wheel is not None and version[0]<10:raise RuntimeError('ข้อจำกัดล้อต้องใช้เวอร์ชันอุปกรณ์ 10 ขึ้นไป ตามเงื่อนไขใน APK')
        self.emit('log',f'เวอร์ชันอุปกรณ์ที่อ่านได้: {version[0]}')
        commands=[]
        if profile:
            payload=bytes.fromhex('043232321E509632' if profile=='standard' else '04283C321E509632')
            commands.append((b'\xbc'+payload,b'\xbd'+payload,'โปรไฟล์ '+profile))
        if wheel is not None:commands.append((bytes([0xc4,wheel]),bytes([0xc4,wheel]),'ข้อจำกัดล้อ '+str(wheel)))
        for command,expected,name in commands:
            future=asyncio.get_running_loop().create_future();self.hardware_waiting=expected,future
            try:
                await self._write(command)
                await asyncio.wait_for(future,5)
                self.emit('log',name+' — อุปกรณ์ตอบรับตรงคำสั่งแล้ว')
            except Exception as e:
                raise RuntimeError(name+' ไม่ได้รับการยืนยัน; คำสั่งก่อนหน้านี้อาจมีผลแล้ว: '+str(e)) from e
            finally:self.hardware_waiting=None

    async def configure(self, limits, balance):
        await self._write(bf(limits, balance))
        self.limits = tuple(limits)

    async def output(self, values, frames):
        if self.failed:
            raise ConnectionError('การเชื่อมต่อไม่พร้อม ต้องเชื่อมต่อใหม่')
        if any(v > l for v, l in zip(values, self.limits)):
            raise ValueError('ระดับเกินขีดจำกัด')
        values=self.gate_wheels(values)
        frames=[([SILENT] if self.wheel_stops[ch] else frame) for ch,frame in enumerate(frames)]
        change = tuple(values) != self.last_requested
        if change:
            self.seq = self.seq % 15 + 1
            future = asyncio.get_running_loop().create_future()
            self.waiting = self.seq, future
        try:
            await self._write(b0(*values, frames[0][0], frames[1][0], self.seq if change else 0, change))
            if change:
                actual = await asyncio.wait_for(future, .8)
                if actual != self.gate_wheels(values):
                    raise RuntimeError('อุปกรณ์ตอบรับระดับไม่ตรงคำสั่ง — หยุดเพื่อให้ตรวจสอบ')
                self.last_requested = actual
        finally:
            self.waiting = None
        return self.gate_wheels(values)

    async def stop(self):
        self.wheel_armed=False
        # Zero soft limits immediately, then demand a zero-intensity B1 acknowledgement.
        await self.configure((0, 0), (0, 0, 0, 0))
        self.seq = self.seq % 15 + 1
        future = asyncio.get_running_loop().create_future()
        self.waiting = self.seq, future
        try:
            await self._write(b0(0, 0, seq=self.seq, change=True))
            actual = await asyncio.wait_for(future, .8)
            if actual != (0, 0):
                raise RuntimeError('ยังไม่ได้รับการยืนยันระดับศูนย์')
            self.last_requested = (0, 0)
        finally:
            self.waiting = None

    async def close(self):
        self.closing = True
        try:
            if self.client.is_connected:
                await self.stop()
        finally:
            await self.client.disconnect()
