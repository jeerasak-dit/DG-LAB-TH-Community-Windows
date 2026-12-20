import asyncio
import json
import time
import pytest
from core import *
from engine import Engine
from transports import Demo, Bluetooth

def test_packet_matches_official_example():
    frame=bytes.fromhex('0A0A0A0A000A141E')
    assert b0(0,0,frame,SILENT).hex()=='b00000000a0a0a0a000a141e0a0a0a0a00000000'
    assert b0(5,8,seq=1,change=True)[:4]==bytes([0xB0,0x1F,5,8])
    assert len(b0(0,0))==20
    assert bf((20,30),(1,2,3,4))==bytes([0xBF,20,30,1,2,3,4])

@pytest.mark.parametrize('value',[-1,201,True,1.5,'4'])
def test_invalid_intensity_rejected(value):
    with pytest.raises(ValueError):b0(value,0)

@pytest.mark.parametrize('period,encoded',[(10,10),(100,100),(101,100),(600,200),(601,200),(1000,240)])
def test_period_encoding(period,encoded):assert frequency_code(period)==encoded

def test_wave_import_rejects_bad_fields_and_frames():
    with pytest.raises(ValueError):parse_wave('{"format":"other","version":1}')
    for invalid in ['0000000000000000','0A0A0A0A65646464','0A0A',list([10]*4+[True]*4)]:
        with pytest.raises(ValueError):validate_frame(invalid)
    with pytest.raises(ValueError):b0(0,0,seq=0,change=True)

def test_all_presets_and_generated_roundtrip():
    assert len(presets())==24
    for wave in presets()+[generate_wave('ทดสอบ','sine',100,50,3)]:
        assert parse_wave(json.dumps(wave.document()))==wave

class Recording(Demo):
    def __init__(self):self.sent=[];self.stops=0
    async def output(self,values,frames):
        self.sent.append(tuple(values));await super().output(values,frames)
    async def stop(self):self.stops+=1;await super().stop()

def config(seconds=1):
    wave=generate_wave('test','steady',100,50,1)
    return dict(limits=[10,12],targets=[8,10],balance=[0]*4,seconds=seconds,ramp=10,segments=[(wave,wave,1)])

def test_play_ramps_and_timer_stops_zero():
    async def check():
        events=[];engine=Engine(lambda k,v:events.append((k,v)))
        transport=Recording();await transport.connect();engine.transport=transport;engine.ready=True
        await engine.start(config());await engine.task
        assert transport.sent[0]==(0,0)
        assert all(0<=a<=8 and 0<=b<=10 for a,b in transport.sent)
        assert transport.actual==(0,0) and engine.task is None
        assert ('playing',False) in events
    asyncio.run(check())

def test_immediate_stop_cancels_without_output():
    async def check():
        engine=Engine(lambda *_:None);engine.transport=Recording();await engine.transport.connect();engine.ready=True
        await engine.start(config());await engine.stop()
        assert engine.transport.actual==(0,0)
        assert not engine.transport.sent and engine.task is None
    asyncio.run(check())

def test_gui_watchdog_and_failed_output_invalidate_session():
    async def check(fail):
        engine=Engine(lambda *_:None);transport=Recording();await transport.connect();engine.transport=transport;engine.ready=True
        if fail:
            async def broken(*_):raise ConnectionError('lost')
            transport.output=broken
        await engine.start(config(10))
        if not fail:engine.heartbeat=time.monotonic()-3
        await engine.task
        assert not engine.ready and transport.actual==(0,0)
    asyncio.run(check(False));asyncio.run(check(True))

def test_bluetooth_waits_for_matching_ack_and_zeroes_limits():
    async def check():
        bt=Bluetooth('fake',lambda *_:None);sent=[]
        async def write(data):
            sent.append(data)
            if data[0]==0xB0 and data[1]>>4:
                # Wrong sequence must not release the waiter.
                bt._notify(None,bytes([0xB1,0,data[2],data[3]]))
                assert not bt.waiting[1].done()
                bt._notify(None,bytes([0xB1,data[1]>>4,data[2],data[3]]))
        bt._write=write
        await bt.configure((20,20),(0,0,0,0));await bt.output((2,3),[[SILENT],[SILENT]])
        assert bt.actual==(2,3)
        await bt.stop()
        assert bt.actual==(0,0) and bt.limits==(0,0)
        assert sent[-2][:3]==bytes([0xBF,0,0])
    asyncio.run(check())

def test_bluetooth_missing_ack_fails():
    async def check():
        bt=Bluetooth('fake',lambda *_:None)
        async def write(_):pass
        bt._write=write;bt.limits=(10,10)
        with pytest.raises(TimeoutError):await bt.output((1,1),[[SILENT],[SILENT]])
        assert bt.waiting is None and bt.last_requested is None
    asyncio.run(check())

def test_offline_engine_rejects_bridge_mode():
    async def check():
        engine=Engine(lambda *_:None)
        with pytest.raises(ValueError):
            await engine.connect('bridge', 'wss://example.invalid/v4')
        assert not engine.ready and engine.transport is None
    asyncio.run(check())
