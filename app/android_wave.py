"""Independent reader/writer and compiler for Android's declarative .pulse format.

Only the numeric pulse format is interpreted; no scripts or expressions are run.
"""
from dataclasses import dataclass, field
import math
from core import Wave, bounded, frequency_code, THAI_NAMES
from android_data import PRESET_RECORDS

PERIODS = tuple(range(10,51)) + tuple(range(52,81,2)) + (85,90,95,100) + tuple(range(110,201,10)) + (233,266,300,333,366,400,450,500,550,600,700,800,900,1000)
DURATIONS = tuple(range(1,51)) + tuple(range(52,81,2)) + (85,90,95,100) + tuple(range(110,201,10)) + (233,266,300,333,366,400,450,500,550,600,700,800,900,1000,1200,1400,1600,1800,2000,2500,3000)
HEADER = 'Dungeonlab+pulse:'

@dataclass
class Point:
    level: float = 100
    anchor: int = 1

    def validate(self):
        if type(self.level) not in (int,float) or not math.isfinite(self.level) or not 0 <= self.level <= 100:
            raise ValueError('ระดับจุดต้องอยู่ระหว่าง 0–100')
        bounded(self.anchor,0,1,'จุดยึด')

@dataclass
class Section:
    start: int = 0
    end: int = 20
    duration: int = 9
    mode: int = 1
    enabled: int = 1
    points: list[Point] = field(default_factory=lambda:[Point(0),Point(100)])

    def validate(self):
        bounded(self.start,0,len(PERIODS)-1,'คาบเริ่ม')
        bounded(self.end,0,len(PERIODS)-1,'คาบปลาย')
        bounded(self.duration,0,len(DURATIONS)-1,'ระยะเวลาช่วง')
        bounded(self.mode,1,4,'รูปแบบการไล่คาบ');bounded(self.enabled,0,1,'เปิดใช้ช่วง')
        if not 2 <= len(self.points) <= 100:
            raise ValueError('แต่ละช่วงต้องมี 2–100 จุด')
        for point in self.points:point.validate()

@dataclass
class AndroidWave:
    name: str = 'คลื่นของฉัน'
    rest: int = 0
    speed: int = 1
    balance: int = 8  # V2 metadata, preserved in .pulse; not the V3 BF balance parameter.
    sections: list[Section] = field(default_factory=lambda:[Section()])

    def validate(self):
        if not isinstance(self.name,str) or not 1<=len(self.name.strip())<=80:raise ValueError('ชื่อคลื่นต้องยาว 1–80 ตัวอักษร')
        bounded(self.rest,0,100,'เวลาพัก หน่วย 0.1 วินาที')
        if type(self.speed) is not int or self.speed not in (1,2,4):raise ValueError('ความเร็วต้องเป็น 1, 2 หรือ 4')
        bounded(self.balance,1,16,'ข้อมูลสมดุล V2')
        if not 1<=len(self.sections)<=10:raise ValueError('รองรับคลื่น 1–10 ช่วง')
        for section in self.sections:section.validate()
        if not any(s.enabled for s in self.sections):raise ValueError('ต้องเปิดใช้อย่างน้อยหนึ่งช่วง')

    def serialize(self):
        self.validate()
        parts=[]
        for s in self.sections:
            settings=','.join(map(str,[s.start,s.end,s.duration,s.mode,s.enabled]))
            points=','.join(f'{p.level:g}-{p.anchor}' for p in s.points)
            parts.append(settings+'/'+points)
        return HEADER+f'{self.rest},{self.speed},{self.balance}='+'+section+'.join(parts)

    @classmethod
    def parse(cls,text,name='คลื่นนำเข้า'):
        if not isinstance(text,str) or len(text)>200_000:raise ValueError('ไฟล์คลื่นใหญ่เกินกำหนด')
        text=text.strip('\ufeff \t\r\n')
        if not text.startswith(HEADER):raise ValueError('ไม่พบหัวไฟล์ Dungeonlab+pulse:')
        body=text[len(HEADER):]
        rest,speed,balance=0,1,8
        if '=' in body:
            setting,body=body.split('=',1)
            values=setting.split(',')
            if len(values)!=3:raise ValueError('ข้อมูลหัวคลื่นไม่ครบ')
            rest,speed,balance=map(int,values)
        sections=[]
        for text_section in body.split('+section+'):
            if text_section.count('/')!=1:raise ValueError('รูปแบบช่วงคลื่นไม่ถูกต้อง')
            setting,raw_points=text_section.split('/')
            values=setting.split(',')
            if len(values)!=5:raise ValueError('รองรับช่วง COYOTE 5 ค่าเท่านั้น ไม่ใช่คลื่นอุปกรณ์อื่น')
            points=[]
            for raw in raw_points.split(','):
                fields=raw.split('-')
                if len(fields)!=2:raise ValueError('รูปแบบจุดคลื่นไม่ถูกต้อง')
                points.append(Point(float(fields[0]),int(fields[1])))
            sections.append(Section(*map(int,values),points))
        result=cls(name,rest,speed,balance,sections);result.validate();return result

    def compile(self):
        self.validate(); samples=[]
        for s in self.sections:
            if not s.enabled:continue
            count=len(s.points); repeats=math.ceil(DURATIONS[s.duration]/count)
            start,end=PERIODS[s.start],PERIODS[s.end]
            for repeat in range(repeats):
                for index,point in enumerate(s.points):
                    fraction=index/(count-1)
                    if s.mode==1:period=start
                    elif s.mode==2:period=start+(end-start)*(repeat+fraction)/repeats
                    elif s.mode==3:period=start+(end-start)*fraction
                    else:period=start if repeats==1 else start+(end-start)*repeat/(repeats-1)
                    samples.append((frequency_code(math.floor(period)),math.floor(point.level)))
        samples.extend([(10,0)]*self.rest)
        while len(samples)%self.speed:samples.append((10,0))
        frames=[]
        for offset in range(0,len(samples),self.speed):
            group=samples[offset:offset+self.speed]
            repeated=[sample for sample in group for _ in range(4//self.speed)]
            frames.append(bytes([v[0] for v in repeated]+[v[1] for v in repeated]))
        return Wave(self.name,tuple(frames),self.serialize())

def android_presets():
    return [AndroidWave.parse(record['pulse'],THAI_NAMES[i]) for i,record in enumerate(PRESET_RECORDS)]

def load_wave_text(text,name):
    if text.lstrip('\ufeff \t\r\n').startswith(HEADER):return AndroidWave.parse(text,name).compile()
    from core import parse_wave
    return parse_wave(text)
