"""Loopback-only USB transport for the DG-LAB Android BLE sender."""
import asyncio
import hmac
import secrets
from contextlib import suppress
from pathlib import Path

USB_PORT = 54817


class PhoneRelay:
    def __init__(self, emit, port=USB_PORT):
        self.emit=emit
        self.port=port
        self.server=None
        self.token=''
        self.connection=None
        self.exchange_lock=asyncio.Lock()

    @property
    def available(self):
        return self.connection is not None and not self.connection[1].is_closing()

    async def listen(self):
        if self.server is None:
            self.token=secrets.token_hex(8)
            self.server=await asyncio.start_server(self._client,'127.0.0.1',self.port,limit=256)
        self.emit('love-usb-code',self.token)

    @staticmethod
    async def _read(reader, timeout=1.2):
        line=await asyncio.wait_for(reader.readline(),timeout)
        if not line:
            raise ConnectionError('มือถือปิดการเชื่อมต่อ USB')
        return line.rstrip(b'\r\n')

    async def _client(self, reader, writer):
        pair=(reader,writer)
        try:
            request=(await self._read(reader,3)).split(b' ')
            if len(request)!=3 or request[0]!=b'DGLAB-C1' or self.connection is not None:
                return
            _,nonce,proof=request
            if len(nonce)!=32 or any(value not in b'0123456789abcdef' for value in nonce):
                return
            key=self.token.encode('ascii')
            expected=hmac.digest(key,b'android:'+nonce,'sha256').hex().encode('ascii')
            if not hmac.compare_digest(proof,expected):
                return
            self.connection=pair
            server_proof=hmac.digest(key,b'windows:'+nonce,'sha256').hex().encode('ascii')
            writer.write(b'OK '+server_proof+b'\n')
            await writer.drain()
            self.emit('love-usb-link',True)
            while self.connection is pair:
                await self._exchange(b'PING',pair)
                await asyncio.sleep(.45)
        except (OSError,ValueError,RuntimeError,asyncio.TimeoutError):
            pass
        finally:
            if self.connection is pair:
                self.connection=None
                self.emit('love-usb-link',False)
            writer.close()
            with suppress(OSError):
                await writer.wait_closed()

    async def _exchange(self, command, pair=None):
        async with self.exchange_lock:
            active=self.connection
            if active is None or (pair is not None and pair is not active):
                raise ConnectionError('ยังไม่ได้เชื่อมตัวส่ง Android ผ่าน USB')
            reader,writer=active
            try:
                writer.write(command+b'\n')
                await asyncio.wait_for(writer.drain(),1)
                reply=await self._read(reader)
            except (OSError,ValueError,asyncio.TimeoutError) as error:
                writer.close()
                raise ConnectionError('ตัวส่ง Android ขาดการตอบกลับ') from error
            if reply!=b'OK':
                raise RuntimeError(reply.decode('ascii',errors='replace'))

    async def send(self, family, command):
        from love_spouse import manufacturer_payload

        manufacturer_payload(family,command)
        await self._exchange(f'V {command}'.encode('ascii'))

    async def stop(self):
        # LoveChannel sends V 0 explicitly. Keep the USB link available for the next session.
        pass

    async def close(self):
        if self.connection is not None:
            writer=self.connection[1]
            self.connection=None
            self.emit('love-usb-link',False)
            writer.close()
            with suppress(OSError):
                await writer.wait_closed()
        if self.server is not None:
            self.server.close()
            await self.server.wait_closed()
            self.server=None
        self.token=''

    async def set_up_usb(self, path):
        adb=Path(path)
        if adb.name.casefold()!='adb.exe' or not adb.is_file():
            raise ValueError('เลือกไฟล์ adb.exe จาก Android SDK Platform-Tools')
        import subprocess
        process=await asyncio.create_subprocess_exec(
            str(adb),'-d','reverse',f'tcp:{self.port}',f'tcp:{self.port}',
            stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            _,errors=await asyncio.wait_for(process.communicate(),10)
        except asyncio.TimeoutError as error:
            process.kill()
            await process.communicate()
            raise RuntimeError('ตั้ง USB ไม่สำเร็จใน 10 วินาที') from error
        if process.returncode:
            raise RuntimeError('ADB ตั้ง USB ไม่สำเร็จ · '+errors.decode(errors='replace').strip())
        self.emit('love-status','ตั้งทาง USB แล้ว · เปิดแอปตัวส่งบนมือถือและใส่รหัส')
