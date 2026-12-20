import asyncio
import hmac
from contextlib import suppress

from love_spouse import FAMILY, LoveChannel, LoveSettings, MODELS
from love_usb import PhoneRelay


def test_usb_authentication_vibration_and_stop():
    async def check():
        events=[]
        received=[]
        bridge=PhoneRelay(lambda *event:events.append(event),port=0)
        await bridge.listen()
        port=bridge.server.sockets[0].getsockname()[1]
        nonce=b'0123456789abcdef0123456789abcdef'
        key=bridge.token.encode('ascii')
        signature=lambda role:hmac.digest(key,role+b':'+nonce,'sha256').hex().encode('ascii')
        reader,writer=await asyncio.open_connection('127.0.0.1',port)
        writer.write(b'DGLAB-C1 '+nonce+b' incorrect\n')
        await writer.drain()
        assert await asyncio.wait_for(reader.readline(),1)==b''
        assert not bridge.available
        writer.close()
        await writer.wait_closed()

        async def phone():
            reader,writer=await asyncio.open_connection('127.0.0.1',port)
            try:
                writer.write(b'DGLAB-C1 '+nonce+b' '+signature(b'android')+b'\n')
                await writer.drain()
                assert await reader.readline()==b'OK '+signature(b'windows')+b'\n'
                while line:=await reader.readline():
                    received.append(line)
                    writer.write(b'OK\n')
                    await writer.drain()
            finally:
                writer.close()
                with suppress(OSError):
                    await writer.wait_closed()

        task=asyncio.create_task(phone())
        try:
            async def until(predicate):
                while not predicate():
                    await asyncio.sleep(.01)
            await asyncio.wait_for(until(lambda:bridge.available),1)
            channel=LoveChannel(lambda *event:events.append(event))
            config=LoveSettings(MODELS[2],FAMILY,mode=9,duration_ms=2000)
            channel.start(config,publisher=bridge)
            await asyncio.wait_for(until(lambda:b'V 9\n' in received),1)
            await channel.stop()
            assert b'V 0\n' in received
            assert bridge.available
        finally:
            await bridge.close()
            await asyncio.wait_for(task,2)
        assert ('love-usb-link',True) in events and ('love-usb-link',False) in events
    asyncio.run(check())
