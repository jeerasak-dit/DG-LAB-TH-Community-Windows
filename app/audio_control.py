"""Audio envelopes modulate validated pulses; never increase channel intensity."""
import math,time,threading
from dataclasses import dataclass
import numpy as np
from core import frequency_code,validate_frame

@dataclass
class Mapping:
    gain: float=4.0
    gate: float=.02
    band: str='all'
    route: str='mix'
    mode: str='amplitude'
    quiet_ms: int=200
    loud_ms: int=30
    release: float=.15

    def validate(self):
        if not math.isfinite(self.gain) or not .1<=self.gain<=50:raise ValueError('ความไวเสียงต้องอยู่ระหว่าง 0.1–50')
        if not math.isfinite(self.gate) or not 0<=self.gate<1:raise ValueError('จุดตัดเสียงไม่ถูกต้อง')
        if self.band not in ('all','bass','mid','treble') or self.route not in ('mix','left','right') or self.mode not in ('amplitude','period','both'):raise ValueError('รูปแบบการแมปเสียงไม่ถูกต้อง')
        if not 10<=self.quiet_ms<=1000 or not 10<=self.loud_ms<=1000 or not .01<=self.release<=2:raise ValueError('ช่วงคาบหรือการลดระดับไม่ถูกต้อง')
        return self

def envelope(samples,rate,mapping):
    x=np.asarray(samples,dtype=np.float32)
    if x.size==0:return 0.
    if not np.isfinite(x).all():raise ValueError('ข้อมูลเสียงมีค่าที่ไม่ถูกต้อง')
    if x.ndim==2:
        # Average energy rather than summing opposite-phase stereo channels.
        if mapping.route=='left':x=x[:,0]
        elif mapping.route=='right':x=x[:,min(1,x.shape[1]-1)]
    if mapping.band!='all':
        low,high={'bass':(20,250),'mid':(250,2000),'treble':(2000,16000)}[mapping.band]
        spectrum=np.fft.rfft(x,axis=0);freq=np.fft.rfftfreq(len(x),1/rate)
        spectrum[(freq<low)|(freq>=high)]=0
        x=np.fft.irfft(spectrum,n=len(x),axis=0)
    rms=float(np.sqrt(np.mean(x*x)))
    return min(1.,max(0.,(rms-mapping.gate)/(1-mapping.gate)*mapping.gain))

def map_frame(frame,level,mapping):
    validate_frame(frame)
    if not math.isfinite(level):raise ValueError('ระดับเสียงไม่ถูกต้อง')
    level=max(0.,min(1.,level))
    periods=frame[:4]
    if mapping.mode in ('period','both'):
        code=frequency_code(round(mapping.quiet_ms+(mapping.loud_ms-mapping.quiet_ms)*level))
        periods=bytes([code]*4)
    gain=level if mapping.mode in ('amplitude','both') else (1 if level>0 else 0)
    return periods+bytes(math.floor(v*gain) for v in frame[4:])

class AudioSource:
    def __init__(self,mode,mappings,device=None,filename=None,monitor=False):
        self.mode=mode;self.mappings=[m.validate() for m in mappings];self.device=device;self.filename=filename;self.monitor=monitor
        self.stream=None;self.file=None;self.lock=threading.Lock();self.block=None;self.stamp=0.;self.levels=[0.,0.];self.ended=False;self.error=None;self.rate=48000

    def _publish(self,data,status):
        with self.lock:
            if status:self.error='ระบบเสียงส่งข้อมูลไม่ทัน: '+str(status)
            self.block=data.copy();self.stamp=time.monotonic()

    def start(self):
        self.started=time.monotonic()
        try:
            if self.mode=='loopback':
                from loopback_audio import Loopback
                self.stream=Loopback(self.device,self._publish)
                self.rate=self.stream.rate
                self.stream.start()
                return
            import sounddevice as sd
            if self.mode=='live':
                info=sd.query_devices(self.device,'input');self.rate=int(info['default_samplerate'])
                channels=min(2,int(info['max_input_channels']))
                self.stream=sd.InputStream(device=self.device,samplerate=self.rate,channels=channels,dtype='float32',blocksize=max(1,self.rate//10),callback=lambda data,n,t,status:self._publish(data,status))
            else:
                import soundfile as sf
                self.file=sf.SoundFile(self.filename)
                if self.file.channels not in (1,2) or self.file.frames<=0:raise ValueError('รองรับไฟล์เสียงโมโนหรือสเตอริโอที่ไม่ว่าง')
                self.rate=self.file.samplerate
                def callback(out,n,t,status):
                    try:
                        data=self.file.read(n,dtype='float32',always_2d=True);out.fill(0)
                        if len(data):
                            self._publish(data,status)
                            if self.monitor:out[:len(data)]=data
                        if len(data)<n:
                            self.ended=True
                            raise sd.CallbackStop
                    except sd.CallbackStop:raise
                    except Exception as e:
                        self.error=str(e);out.fill(0);raise sd.CallbackAbort
                self.stream=sd.OutputStream(samplerate=self.rate,channels=self.file.channels,dtype='float32',blocksize=max(1,self.rate//10),callback=callback)
            self.stream.start()
        except BaseException:
            self.close();raise

    def read_levels(self):
        with self.lock:block=self.block;stamp=self.stamp;error=self.error
        now=time.monotonic()
        if error:raise RuntimeError(error)
        if self.ended:raise EOFError('ไฟล์เสียงจบแล้ว')
        if self.mode=='loopback':
            if not self.stream or not self.stream.is_active():
                raise RuntimeError('การรับเสียงจาก Windows หยุดลง')
            if not stamp or now-stamp>.25:
                # WASAPI may produce no packets while the endpoint is silent.
                self.levels=[0.,0.]
                return self.levels
        if not stamp:
            if now-self.started>1:raise RuntimeError('ไม่ได้รับข้อมูลเสียง')
            return [0.,0.]
        if now-stamp>.5:raise RuntimeError('ข้อมูลเสียงหยุดเกิน 0.5 วินาที')
        dt=max(0.,now-getattr(self,'read_stamp',now-.1));self.read_stamp=now
        result=[]
        for i,m in enumerate(self.mappings):
            raw=envelope(block,self.rate,m)
            # Hard silence gate overrides release, preventing output in silence.
            value=0. if raw==0 else max(raw,self.levels[i]*math.exp(-dt/m.release))
            result.append(value)
        self.levels=result;return result

    def close(self):
        if self.stream:
            try:
                if self.mode!='loopback':self.stream.abort()
            finally:
                try:self.stream.close()
                finally:self.stream=None
        if self.file:self.file.close();self.file=None
