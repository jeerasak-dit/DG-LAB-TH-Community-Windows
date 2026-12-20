import asyncio
import json
import pytest
from core import Wave,SILENT,validate_frame
from engine import Engine
from funscript import read_funscript, FunscriptPlayer, ScriptMapping

def test_script_file_parses_main_and_combined_axes(tmp_path):
    path=tmp_path/'example.funscript'
    rows=[{'at':0,'pos':20},{'at':500,'pos':50},{'at':1000,'pos':80}]
    path.write_text(json.dumps({'version':'2.0','actions':rows,'axes':[{'id':'R0','actions':rows}]}),'utf-8')
    axes=read_funscript(path)
    assert tuple(axes)==('L0','R0')
    player=FunscriptPlayer('example',axes,ScriptMapping(normalize=True,offset=.1,speed=2))
    assert player.duration==pytest.approx(.45)
    frames=player.frames(.03,3)
    assert all(validate_frame(f)==f for channel in frames for f in channel)
    assert any(frame!=SILENT for channel in frames for frame in channel)
    assert player.frames(.5,1)==[[SILENT],[SILENT]]

def test_script_rejects_bad_positions_and_invalid_frequency():
    from funscript import parse_actions
    with pytest.raises(ValueError):parse_actions([{'at':0,'pos':False},{'at':1,'pos':10}])
    points={'L0':((0,.1),(1,.9))}
    with pytest.raises(ValueError):FunscriptPlayer('bad',points,ScriptMapping(low_hz=50,high_hz=10))
    with pytest.raises(ValueError):FunscriptPlayer('bad',points,ScriptMapping(start_at=1))

def test_per_channel_gating_and_wave_switch_leave_other_channel_playing():
    async def check():
        ticks=asyncio.Queue()
        engine=Engine(lambda kind,value:ticks.put_nowait(value) if kind=='tick' else None)
        await engine.connect('demo')
        a=Wave('a',(bytes([85]*4+[20]*4),))
        b=Wave('b',(bytes([90]*4+[30]*4),))
        c=Wave('new A',(bytes([95]*4+[40]*4),))
        await engine.start(dict(limits=[10,10],targets=[4,5],seconds=8,ramp=10,
            segments=[(a,b,8)],balance=[0]*4,live_manual=True))
        async def until(predicate):
            while True:
                tick=await asyncio.wait_for(ticks.get(),1)
                if predicate(tick):return tick
        try:
            before=await until(lambda t:t['command']==(4,5))
            engine.set_channel_state((True,True),(True,False))
            mute=await until(lambda t:t['gated']==(True,False))
            assert mute['elapsed']>before['elapsed'] and mute['command']==(0,5)
            assert mute['frames']==[[SILENT],[b.frames[0]]]
            engine.set_channel_state((True,True),(False,False))
            engine.change_manual_wave(0,c)
            changed=await until(lambda t:t['wave_names']==['new A','b'])
            assert changed['command']==(0,5)
            assert changed['frames']==[[c.frames[0]],[b.frames[0]]]
            engine.set_channel_state((False,True),(False,False))
            off=await until(lambda t:t['enabled']==(False,True))
            assert off['command']==(0,5) and off['frames'][0]==[SILENT]
        finally:await engine.stop()
    asyncio.run(check())

def test_engine_funscript_stops_at_end_before_timer():
    async def check():
        emitted=[]
        engine=Engine(lambda kind,value:emitted.append((kind,value)))
        await engine.connect('demo')
        wave=Wave('placeholder',(SILENT,))
        player=FunscriptPlayer('test',{'L0':((0,0),(.6,1))},ScriptMapping())
        await engine.start(dict(limits=[10,10],targets=[4,5],seconds=20,ramp=10,
                                segments=[(wave,wave,20)],balance=[0]*4,funscript=player))
        await asyncio.wait_for(engine.task,2)
        ticks=[value for kind,value in emitted if kind=='tick']
        assert any(t['command'][0]>0 and t['frames'][0]!=[SILENT] for t in ticks)
        assert ticks[-1]['script_time'][1]==.6 and engine.transport.actual==(0,0)
    asyncio.run(check())
