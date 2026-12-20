import asyncio
import random
import pytest
from axiom import DEFAULT,NAMES,AxiomRuntime,make_wave,validate
from core import SILENT,validate_frame

def test_all_patterns_and_feel_preserve_envelopes():
    assert len(NAMES)==len(set(NAMES))==8
    for name in NAMES:
        original=make_wave(name,rng=random.Random(42))
        changed=make_wave(name,45,rng=random.Random(42))
        assert len(original.frames)==len(changed.frames)
        for a,b in zip(original.frames,changed.frames):
            validate_frame(a);validate_frame(b)
            assert a[4:]==b[4:] and b[:4]==bytes([45]*4)

def test_rounds_update_and_alternating_channels():
    r=AxiomRuntime(dict(DEFAULT,patterns=['wave','pulse'],bmode=2),rng=random.Random(4))
    assert r.sample(0)[1]==[0,0]
    first=r.sample(5); assert first[1][0]>0 and first[1][1]==0
    old=first[0][0].name
    end=r.end
    r.update(dict(DEFAULT,patterns=['wave','pulse'],bmode=2,feel=45))
    assert r.end==end and r.round==1
    assert r.sample(end)[1]==[0,0]
    second=r.sample(r.end)
    assert second[1][0]==0 and second[1][1]>0 and second[0][0].name!=old
    assert second[0][0].frames[0][:4]==bytes([45]*4)

def test_invalid_selection():
    for changes in (dict(patterns=[]),dict(low=90,high=20),dict(feel=12),dict(active=0)):
        with pytest.raises(ValueError):validate(dict(DEFAULT,**changes))

def test_engine_axiom_mute_limits_and_live_switch(monkeypatch):
    import engine as module
    Original=module.AxiomRuntime
    class FastRuntime(Original):
        def __init__(self,*a,**kw):super().__init__(*a,**kw);self.end=0
    monkeypatch.setattr(module,'AxiomRuntime',FastRuntime)
    async def check():
        q=asyncio.Queue();e=module.Engine(lambda k,v:q.put_nowait(v) if k=='tick' else None)
        await e.connect('demo')
        wave=make_wave('steady')
        source=dict(mode=14,segments=[(wave,wave,60)],tracks=None,live_manual=False,auto=None,axiom=dict(DEFAULT,low=100,high=100,bmode=1))
        await e.start(dict(source,limits=[10,12],targets=[20,20],duration_ms=3000,ramp_ms=10,balance=[0]*4))
        try:
            tick=await asyncio.wait_for(q.get(),1)
            tick=await asyncio.wait_for(q.get(),1)
            assert 0<tick['command'][0]<=10 and tick['command'][1]<=12
            e.set_mute(True)
            tick=await asyncio.wait_for(q.get(),1)
            assert tick['command']==(0,0) and tick['frames']==[[SILENT],[SILENT]]
            e.update_playback({'source':dict(source,mode=0,axiom=None,live_manual=True)})
            tick=await asyncio.wait_for(q.get(),1)
            assert 'axiom' not in tick and tick['command']==(0,0)
            e.set_mute(False)
            tick=await asyncio.wait_for(q.get(),1)
            assert tick['command'][0]<=10
        finally:await e.stop()
    asyncio.run(check())
