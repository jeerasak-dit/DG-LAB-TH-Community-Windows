import asyncio
import copy
import json
import random
import zipfile
import pytest
from android_wave import *
from channel_settings import ChannelSettings,ChannelRuntime
from wave_archive import read_wave_archive
from core import parse_wave,SILENT
from engine import Engine
from transports import Demo

@pytest.mark.parametrize('index',range(24))
def test_community_presets_compile_and_roundtrip(index):
    source=android_presets()[index]
    compiled=source.compile()
    assert len(compiled.frames)>=1
    assert AndroidWave.parse(source.serialize(),source.name).compile()==compiled
    assert parse_wave(json.dumps(compiled.document()))==compiled

def test_community_presets_are_unique():
    waves=android_presets()
    assert len(waves)==24
    assert len({w.name for w in waves})==24
    assert len({w.serialize() for w in waves})==24

def test_speed_expands_points_correctly_and_pads_final_frame():
    wave=AndroidWave('speed',rest=1,speed=4,sections=[Section(duration=0,points=[Point(10),Point(20)])])
    assert wave.compile().frames==(bytes([10,10,10,10,10,20,0,0]),)
    wave.speed=2
    assert wave.compile().frames==(bytes([10]*4+[10,10,20,20]),bytes([10]*4+[0]*4))

def test_sections_repeat_to_complete_points_not_truncate():
    wave=AndroidWave('round',sections=[Section(duration=4,points=[Point(1),Point(2),Point(3)])])
    assert [f[4] for f in wave.compile().frames]==[1,2,3,1,2,3]
    wave.sections.append(Section(enabled=0));assert len(wave.compile().frames)==6

def test_four_period_modes_known_vectors():
    # 10→30 ms, two points per repeat, duration=4 points.
    expected={1:[10,10,10,10],2:[10,20,20,30],3:[10,30,10,30],4:[10,10,30,30]}
    for mode,values in expected.items():
        wave=AndroidWave('mode',sections=[Section(start=0,end=20,duration=3,mode=mode)])
        assert [f[0] for f in wave.compile().frames]==values

@pytest.mark.parametrize('bad',[
 'Dungeonlab+pulse:0,3,8=0,20,0,1,1/0-1,100-1',
 'Dungeonlab+pulse:0,1,8=84,20,0,1,1/0-1,100-1',
 'Dungeonlab+pulse:0,1,8=0,20,0,1,1/0-1',
 'Dungeonlab+pulse:0,1,8=0,20,0,1,1/NaN-1,100-1',
 'Dungeonlab+pulse:0,1,8=0,20,0,1,0/0-1,100-1',
 'Dungeonlab+pulse:0,1,8=0,20,0,1,1,0,0/0-1,100-1'])
def test_bad_pulse_rejected(bad):
    with pytest.raises(ValueError):AndroidWave.parse(bad)

def test_json_editor_metadata_cannot_disagree_with_output():
    doc=android_presets()[0].compile().document();doc['frames'][0]='0A0A0A0A64646464'
    with pytest.raises(ValueError):parse_wave(json.dumps(doc))

def test_zip_is_parsed_without_extracting_paths(tmp_path):
    archive=tmp_path/'waves.zip'
    with zipfile.ZipFile(archive,'w') as z:
        z.writestr('../../outside.pulse',android_presets()[0].serialize())
        z.writestr('notes.txt','ignored')
    waves=read_wave_archive(archive)
    assert len(waves)==1 and waves[0].name=='outside'
    assert not (tmp_path/'outside.pulse').exists()
    with zipfile.ZipFile(archive,'w') as z:z.writestr('huge.pulse','a'*200001)
    with pytest.raises(ValueError):read_wave_archive(archive)

def test_profiles_default_values_and_strict_roundtrip():
    a,b=[ChannelSettings.android_default(ch) for ch in (0,1)]
    assert (a.comfort,a.absolute,a.auto_max,a.auto_min_time,a.auto_max_time)==(80,100,10,20,40)
    assert (b.comfort,b.absolute,b.heat_up,b.heat_delay,b.heat_hold)==(100,200,10,1,30)
    assert ChannelSettings.from_dict(a.document())==a
    for bad in [dict(auto='false'),dict(comfort=101),dict(warm_low=121),dict(interval_min=50,interval_max=40),dict(variation_curve='NaN,0'),dict(unknown=1)]:
        with pytest.raises(ValueError):ChannelSettings.from_dict(bad)

FULL=bytes([10]*4+[100]*4)

def test_warmup_zero_target_and_restart_are_isolated():
    settings=ChannelSettings(warm_low=10,warm_high=10)
    r=ChannelRuntime(settings,20)
    strength,frame,state=r.step(FULL,10,0)
    assert strength==10 and frame[4:]==bytes([1]*4) and state['warm']==1
    assert r.step(FULL,0,.1)[0:2]==(0,SILENT)
    assert ChannelRuntime(settings,20).scale==0

def test_auto_increase_restore_and_hard_limit():
    s=ChannelSettings(warmup=False,auto=True,auto_min_time=1,auto_max_time=1,auto_max=4,restore=True,restore_time=1)
    r=ChannelRuntime(s,12)
    for i in range(50):strength,_,state=r.step(FULL,10,i*.1)
    assert state['extra']==4 and strength==12
    for i in range(40):r.step(SILENT,10,5+i*.1)
    assert r.extra==0

def test_comfort_heat_limit_holds_then_releases():
    s=ChannelSettings(warmup=False,comfort=5,absolute=10,heat_up=1,heat_hold=2)
    r=ChannelRuntime(s,20)
    for i in range(10):strength,_,state=r.step(FULL,10,i*.1)
    assert strength==5 and state['heat']==100
    for i in range(10,20):assert r.step(FULL,10,i*.1)[0]==5
    for i in range(20,31):strength,_,state=r.step(FULL,10,i*.1)
    assert strength==10

def test_heat_decay_waits_before_decreasing():
    r=ChannelRuntime(ChannelSettings(warmup=False,comfort=5,heat_up=20,heat_delay=3),20)
    for i in range(10):r.step(FULL,10,i*.1)
    before=r.heat
    for i in range(10):r.step(FULL,4,1+i*.1)
    assert r.heat==before

def test_variation_restores_and_zero_target_does_not_activate():
    s=ChannelSettings(warmup=False,variation=True,variation_min=3,variation_max=3,interval_min=1,interval_max=1,interval_random=False,variation_duration_min=1)
    r=ChannelRuntime(s,20,random.Random(0))
    for i in range(10):strength,_,state=r.step(FULL,5,i*.1)
    assert strength==8 and state['variation']==3
    assert r.step(FULL,0,1)[0]==0
    assert r.step(FULL,5,2)[0]==5

def test_channel_delay_stop_and_intermittent_gates():
    r=ChannelRuntime(ChannelSettings(warmup=False,delay=True,delay_seconds=1,stop_timer=True,stop_seconds=2),20)
    assert r.step(FULL,10,0)[0]==0
    assert r.step(FULL,10,1)[0]==10
    assert r.step(FULL,10,3)[0]==0
    r=ChannelRuntime(ChannelSettings(warmup=False,intermittent=True,work_min=1,work_max=1,pause_min=1,pause_max=1),20)
    assert [r.step(FULL,10,t)[0] for t in (0,1,2,3)]==[10,0,10,0]

def test_adaptive_limit_never_overrides_windows_hard_cap():
    s=ChannelSettings(warmup=False,mode='simple',absolute=10,comfort=5,adaptive=True,adaptive_up=1,adaptive_max=20)
    r=ChannelRuntime(s,12)
    for i in range(100):strength,_,state=r.step(FULL,12,i*.1)
    assert state['limit']==12 and strength==12

def test_engine_applies_profiles_and_cancels_session():
    class Record(Demo):
        def __init__(self):self.history=[]
        async def output(self,values,frames):self.history.append((values,frames));await super().output(values,frames)
    async def check():
        engine=Engine(lambda *_:None);transport=Record();await transport.connect();engine.transport=transport;engine.ready=True
        wave=AndroidWave('test',sections=[Section(points=[Point(100),Point(100)])]).compile()
        s=ChannelSettings(delay=True,delay_seconds=2).document()
        await engine.start(dict(limits=[20,20],targets=[10,10],balance=[160,160,0,0],seconds=1,ramp=10,segments=[(wave,wave,1)],channel_settings=[s,s]))
        await engine.task
        assert transport.history and all(values==(0,0) and frames[0][0]==SILENT for values,frames in transport.history)
        assert transport.actual==(0,0)
    asyncio.run(check())
