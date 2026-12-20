import asyncio,base64,json,time,zlib
from types import SimpleNamespace
import numpy as np
import pytest
from audio_control import Mapping,envelope,map_frame,AudioSource
from core import presets,SILENT
from wave_qr import parse_qr,read_image
from transports import Bluetooth,Demo
from engine import Engine

def test_stereo_phase_does_not_cancel_and_routing_works():
    t=np.arange(4800)/48000;x=.5*np.sin(2*np.pi*100*t)
    m=Mapping(gain=1,gate=0)
    assert envelope(np.column_stack([x,-x]),48000,m)>.3
    m.route='right';assert envelope(np.column_stack([x,np.zeros_like(x)]),48000,m)==0

def test_bands_reject_outside_frequency():
    t=np.arange(4800)/48000;x=.5*np.sin(2*np.pi*100*t)
    assert envelope(x,48000,Mapping(band='bass'))>.9
    assert envelope(x,48000,Mapping(band='treble'))==0

@pytest.mark.parametrize('mode',['amplitude','period','both'])
def test_audio_never_amplifies_frame_and_silence_is_zero(mode):
    frame=bytes([100]*4+[10,30,70,100]);m=Mapping(mode=mode)
    assert map_frame(frame,0,m)[4:]==bytes(4)
    assert all(a<=b for a,b in zip(map_frame(frame,.5,m)[4:],frame[4:]))

def test_stale_audio_fails_closed():
    source=AudioSource('live',[Mapping(),Mapping()]);source.started=time.monotonic()
    source.block=np.ones((100,1));source.stamp=time.monotonic()-1
    with pytest.raises(RuntimeError):source.read_levels()
    source.stamp=time.monotonic();source.block[:]=0;source.levels=[1.,1.]
    assert source.read_levels()==[0,0]

def test_qr_android_container_and_image(tmp_path):
    import qrcode
    wave=presets()[0];payload=wave.android_source
    qr='https://dungeon-lab.cn#DGLAB-PULSE#'+zlib.compress(base64.b64encode(payload.encode())).hex()
    assert parse_qr(qr).frames==wave.frames
    path=tmp_path/'wave.png';qrcode.make(qr).save(path)
    assert read_image(path).frames==wave.frames

def test_qr_rejects_links_and_decompression_bomb():
    with pytest.raises(ValueError):parse_qr('https://example.com/wave')
    bomb='https://dungeon-lab.cn#DGLAB-PULSE#'+zlib.compress(b'a'*300000).hex()
    with pytest.raises(ValueError):parse_qr(bomb)

def test_hardware_exact_ack_and_old_firmware_gate():
    async def check():
        writes=[];bt=Bluetooth('fake',lambda *_:None)
        async def version(_):return bytes([10])
        bt.client=SimpleNamespace(read_gatt_char=version)
        async def write(data):
            writes.append(data)
            bt._notify(None,(b'\xbd'+data[1:]) if data[0]==0xbc else data)
        bt._write=write
        await bt.hardware_options('soft',10)
        assert writes==[bytes.fromhex('BC04283C321E509632'),bytes.fromhex('C40A')]
        async def old(_):return bytes([9])
        bt.client.read_gatt_char=old;writes.clear()
        with pytest.raises(RuntimeError):await bt.hardware_options('standard',10)
        assert writes==[]
    asyncio.run(check())

def test_engine_audio_error_stops_and_closes():
    class Audio:
        mappings=[Mapping(),Mapping()];closed=False
        def start(self):pass
        def read_levels(self):raise RuntimeError('lost audio')
        def close(self):self.closed=True
    async def check():
        e=Engine(lambda *_:None);await e.connect('demo');audio=Audio();w=presets()[0]
        await e.start({'limits':[10,10],'targets':[5,5],'seconds':10,'ramp':10,'segments':[(w,w,10)],'balance':[0]*4,'audio':audio})
        task=e.task;await task
        assert audio.closed and e.transport.actual==(0,0) and not e.ready
    asyncio.run(check())

def test_streamed_file_eof_without_audio_hardware(monkeypatch,tmp_path):
    import soundfile as sf,sounddevice as sd
    path=tmp_path/'audio.wav';sf.write(path,np.zeros((2400,2)),48000)
    class Stream:
        def __init__(self,**kw):self.callback=kw['callback']
        def start(self):
            out=np.ones((4800,2),dtype=np.float32)
            with pytest.raises(sd.CallbackStop):self.callback(out,4800,None,None)
            assert np.all(out==0)
        def abort(self):pass
        def close(self):pass
    monkeypatch.setattr(sd,'OutputStream',Stream)
    audio=AudioSource('file',[Mapping(),Mapping()],filename=str(path));audio.start()
    with pytest.raises(EOFError):audio.read_levels()
    audio.close();assert audio.file is None and audio.stream is None
