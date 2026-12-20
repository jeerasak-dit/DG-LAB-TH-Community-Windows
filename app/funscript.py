"""Independent motion-to-pulse mapping for timestamped Funscript files."""
from bisect import bisect_right
from dataclasses import dataclass
import json
from pathlib import Path
from math import exp, sqrt
from core import SILENT, frequency_code

AXES=('L0','L1','L2','R0','R1','R2')

def parse_actions(rows):
    if not isinstance(rows,list) or not 2<=len(rows)<=300_000:
        raise ValueError('แต่ละแกนต้องมีจุด Funscript 2–300,000 จุด')
    positions={}
    for row in rows:
        at,pos=row['at'],row['pos']
        if type(at) is not int or type(pos) is not int or not 0<=at<=21_600_000 or not 0<=pos<=100:
            raise ValueError('Funscript ต้องใช้เวลาเป็น ms และตำแหน่ง 0–100')
        positions[at]=pos/100
    if len(positions)<2:raise ValueError('Funscript ต้องมีเวลาที่ต่างกันอย่างน้อยสองค่า')
    return tuple((at/1000,pos) for at,pos in sorted(positions.items()))

def read_funscript(path):
    path=Path(path)
    if path.stat().st_size>24_000_000:raise ValueError('Funscript ใหญ่เกิน 24 MB')
    doc=json.loads(path.read_text('utf-8-sig'))
    if not isinstance(doc,dict):raise ValueError('รูปแบบ Funscript ไม่ถูกต้อง')
    result={}
    if 'actions' in doc:result['L0']=parse_actions(doc['actions'])
    axes=doc.get('axes',[])
    if not isinstance(axes,list):raise ValueError('รูปแบบข้อมูลหลายแกนไม่ถูกต้อง')
    for item in axes:
        if not isinstance(item,dict):raise ValueError('ข้อมูลแกน Funscript ไม่ถูกต้อง')
        axis=item.get('id')
        if axis in AXES and axis not in result:result[axis]=parse_actions(item['actions'])
    if not result:raise ValueError('ไม่พบแกนการเคลื่อนไหวที่รองรับ')
    return result

@dataclass(frozen=True)
class ScriptMapping:
    scale: float=1
    motion: float=.6
    pan: float=1
    window: float=.12
    energy: float=.2
    direction: float=.1
    flip: bool=False
    normalize: bool=False
    low_hz: float=10
    high_hz: float=60
    speed: float=1
    offset: float=0
    start_at: float=0

class MotionAxis:
    def __init__(self, actions, normalize, main):
        self.times,positions=zip(*actions)
        if normalize:
            low,high=min(positions),max(positions)
            if main and high>low:
                positions=tuple((p-low)/(high-low) for p in positions)
            elif not main and max(abs(p-.5) for p in positions)>0:
                span=max(abs(p-.5) for p in positions)
                positions=tuple(.5+(p-.5)*.5/span for p in positions)
        self.positions=positions

    def state(self,t,blend):
        i=bisect_right(self.times,t)-1
        if i<0:return self.positions[0],0
        if i>=len(self.times)-1:return self.positions[-1],0
        duration=self.times[i+1]-self.times[i]
        u=(t-self.times[i])/duration
        delta=self.positions[i+1]-self.positions[i]
        fraction=(1-blend)*u+blend*u*u*(3-2*u)
        return self.positions[i]+delta*fraction, delta*((1-blend)+blend*6*u*(1-u))/duration

class FunscriptPlayer:
    def __init__(self, name, actions, mapping):
        if not 1<=mapping.low_hz<=mapping.high_hz<=100:
            raise ValueError('ช่วงความถี่ต้องอยู่ใน 1–100 Hz และค่าต่ำไม่เกินค่าสูง')
        self.name=name
        self.mapping=mapping
        self.axes={key:MotionAxis(rows,mapping.normalize,key=='L0') for key,rows in actions.items()}
        self.primary=self.axes.get('L0')
        self.first=min(a.times[0] for a in self.axes.values())
        self.end=max(a.times[-1] for a in self.axes.values())
        self.duration=(self.end-mapping.offset-mapping.start_at)/mapping.speed
        if self.duration<=0:raise ValueError('ตำแหน่งเริ่มอยู่หลังจบ Funscript')
        self.weights=[exp(-.5*(i/1.5)**2) for i in range(-3,4)]

    def values(self,t):
        settings=self.mapping
        at=self.position(t)
        if not self.first<=at<self.end:return ((10,0),(10,0))
        pos,direction=self.primary.state(at,settings.motion) if self.primary else (.5,0)
        energy=0.
        for i,weight in zip(range(-3,4),self.weights):
            nearby=at+i*settings.window/6
            energy+=weight*sum(axis.state(nearby,settings.motion)[1]**2 for axis in self.axes.values())/len(self.axes)
        activity=sqrt(energy/sum(self.weights))*settings.scale
        amplitude=activity/(1+activity)
        base=(1-settings.energy)*pos+settings.energy*amplitude
        shift=(1 if direction>0 else -1 if direction<0 else 0)*settings.direction*amplitude*.25
        if settings.flip:shift=-shift
        result=[]
        for side in (-1,1):
            frequency=settings.low_hz+(settings.high_hz-settings.low_hz)*min(1,max(0,base+side*shift))
            period=frequency_code(round(1000/frequency))
            gain=1-settings.pan+settings.pan*(.5+side*(pos-.5))
            result.append((period,round(100*amplitude*gain)))
        return tuple(result)

    def position(self,t):
        return self.mapping.start_at+t*self.mapping.speed+self.mapping.offset

    def frames(self, elapsed, count):
        channels=[[],[]]
        for i in range(count):
            samples=[self.values(elapsed+i*.1+j*.025) for j in range(4)]
            for ch in range(2):
                periods,levels=zip(*(sample[ch] for sample in samples))
                channels[ch].append(bytes(periods+levels) if any(levels) else SILENT)
        return channels
