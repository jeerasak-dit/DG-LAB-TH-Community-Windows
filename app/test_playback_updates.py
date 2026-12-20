import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from core import SILENT, Wave, frequency_code
from engine import Engine
from playback_history import PlaybackHistory, period_ms

def test_capture_retains_muted_gaps_and_uses_last_1200_frames():
    history=PlaybackHistory()
    a=bytes([120]*4+[40]*4)
    b=bytes([100]*4+[70]*4)
    for _ in range(1200):
        history.feed([[a],[b]],(5,5))
    history.feed([[a,b],[b,a]],(0,5))
    snapshot=history.snapshot()
    assert snapshot.first==2 and snapshot.end==1202
    waves=snapshot.make_waves('Clip',(0,1),1200,1202)
    assert [wave.frames for wave in waves]==[(SILENT,SILENT),(b,a)]
    with pytest.raises(ValueError):
        snapshot.make_waves('Clip',(0,),1,1201)
    assert [period_ms(frequency_code(v)) for v in (10,100,200,600,800,1000)]==[10,100,200,600,800,1000]

def test_manual_mute_keeps_playback_time_and_ramps_back():
    async def check():
        queue=asyncio.Queue()
        engine=Engine(lambda kind,value: queue.put_nowait(value) if kind=='tick' else None)
        await engine.connect('demo')
        wave=Wave('Test',(bytes([100]*4+[40]*4),))
        await engine.start(dict(limits=[50,50],targets=[5,5],seconds=5,ramp=10,
                                segments=[(wave,wave,5)],balance=[0]*4))
        async def next_tick_matching(predicate):
            while True:
                tick=await asyncio.wait_for(queue.get(),1)
                if predicate(tick):return tick
        try:
            before=await next_tick_matching(lambda t:t['command'][0]>=3)
            engine.set_mute(True)
            muted=await next_tick_matching(lambda t:t['muted'])
            assert muted['elapsed']>before['elapsed']
            assert muted['command']==(0,0) and muted['frames']==[[SILENT],[SILENT]]
            assert engine.targets==(5,5)
            engine.set_mute(False)
            resumed=await next_tick_matching(lambda t:not t['muted'])
            assert resumed['elapsed']>muted['elapsed'] and resumed['command'][0]<before['command'][0]
        finally:
            await engine.stop()
    asyncio.run(check())

def test_reconnect_falls_back_to_scan_without_selecting_wrong_device(monkeypatch):
    import verified_devices
    from transports import Bluetooth
    address='AA:BB:CC:DD:EE:FF'
    other=SimpleNamespace(address='AA:BB:CC:DD:EE:00')
    last=SimpleNamespace(address=address)
    monkeypatch.setattr(verified_devices,'last_connected',lambda:address)
    scan=AsyncMock(return_value=[(other,'Other'),(last,'Last')])
    monkeypatch.setattr(Bluetooth,'scan',scan)
    engine=Engine(lambda *_:None)
    engine.connect=AsyncMock(side_effect=[OSError('cached request failed'),None])
    asyncio.run(engine.reconnect_latest())
    scan.assert_awaited_once()
    assert engine.connect.await_args_list[0].args[1].address==address
    assert engine.connect.await_args_list[1].args==('ble',last)

def test_loopback_silence_does_not_reuse_stale_audio():
    import time
    import numpy as np
    from audio_control import AudioSource,Mapping
    source=AudioSource('loopback',[Mapping(),Mapping()])
    source.stream=SimpleNamespace(is_active=lambda:True)
    source._publish(np.full((100,2),.2),None)
    assert min(source.read_levels())>0
    source.stamp=time.monotonic()-1
    assert source.read_levels()==[0.,0.]
    source.stream.is_active=lambda:False
    with pytest.raises(RuntimeError):source.read_levels()
