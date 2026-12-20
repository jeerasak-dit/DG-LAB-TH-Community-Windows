"""Validated local channel settings and deterministic output processing.

Defaults are numeric configuration facts from the supplied APK (modules 97270,
90515, 506). The execution engine is independently implemented and remains
subject to the separate Windows hard limit and explicit start/stop controls.
"""
from dataclasses import dataclass, asdict, fields
import math
import random
from core import bounded, validate_frame, parse_wave, SILENT

@dataclass
class ChannelSettings:
    mode: str = 'complex'
    comfort: int = 80
    absolute: int = 100
    heat_up: int = 20
    heat_down: int = 10
    heat_delay: int = 3
    heat_hold: int = 60
    adaptive: bool = False
    adaptive_max: int = 20
    adaptive_scope: int = 3
    adaptive_up: int = 20
    adaptive_down: int = 20
    warmup: bool = True
    warm_low: int = 10
    warm_high: int = 60
    cooldown: bool = True
    cool_delay: int = 10
    cool_low: int = 60
    cool_high: int = 10
    auto: bool = False
    auto_max: int = 10
    auto_min_time: int = 20
    auto_max_time: int = 40
    auto_random: bool = False
    restore: bool = False
    restore_time: int = 60
    variation: bool = False
    variation_mode: str = 'classic'
    variation_min: int = 1
    variation_max: int = 10
    interval_min: int = 20
    interval_max: int = 40
    interval_random: bool = True
    variation_duration_min: int = 30
    variation_duration_max: int = 180
    duration_random: bool = False
    variation_curve: str = '0,25,50,75,100,75,50,25,0'
    override_wave: dict | None = None
    delay: bool = False
    delay_seconds: int = 60
    stop_timer: bool = False
    stop_seconds: int = 60
    intermittent: bool = False
    work_min: int = 10
    work_max: int = 30
    work_random: bool = True
    pause_min: int = 10
    pause_max: int = 30
    pause_random: bool = True

    def validate(self):
        defaults=ChannelSettings()
        for item in fields(self):
            value=getattr(self,item.name);default=getattr(defaults,item.name)
            if type(default) is bool and type(value) is not bool:raise ValueError('สวิตช์ไม่ถูกต้อง: '+item.name)
        if self.mode not in ('simple','complex'):raise ValueError('โหมดขีดจำกัดไม่ถูกต้อง')
        if self.variation_mode not in ('classic','rhythm'):raise ValueError('โหมดเปลี่ยนระดับไม่ถูกต้อง')
        for key in ('comfort','absolute','adaptive_max','auto_max'):bounded(getattr(self,key),1 if key!='adaptive_max' else 0,200,key)
        if self.comfort>self.absolute:raise ValueError('ระดับสบายต้องไม่เกินขีดจำกัดสูงสุด')
        bounded(self.adaptive_scope,1,3,'ขอบเขตการปรับอัตโนมัติ')
        for key in ('warm_low','warm_high','cool_low','cool_high'):bounded(getattr(self,key),5,120,key)
        if self.warm_low>self.warm_high or self.cool_low<self.cool_high:raise ValueError('เวลาอุ่น/เย็นที่ระดับต่ำและสูงเรียงไม่ถูกต้อง')
        bounded(self.cool_delay,1,120,'เวลารอก่อนลดสเกล')
        for key in ('heat_up','heat_down','heat_delay','heat_hold','adaptive_up','adaptive_down'):bounded(getattr(self,key),1,3600,key)
        for key in ('auto_min_time','auto_max_time','restore_time'):bounded(getattr(self,key),1,1200,key)
        for key in ('variation_min','variation_max'):bounded(getattr(self,key),1,50,key)
        for key in ('interval_min','interval_max','variation_duration_min','variation_duration_max','work_min','work_max','pause_min','pause_max'):bounded(getattr(self,key),1,3600,key)
        for key in ('delay_seconds','stop_seconds'):bounded(getattr(self,key),1,86400,key)
        for low,high in [('auto_min_time','auto_max_time'),('variation_min','variation_max'),('interval_min','interval_max'),('variation_duration_min','variation_duration_max'),('work_min','work_max'),('pause_min','pause_max')]:
            if getattr(self,low)>getattr(self,high):raise ValueError('ค่าต่ำสุดต้องไม่เกินค่าสูงสุด: '+low)
        self.curve()
        if self.override_wave is not None:
            import json
            parse_wave(json.dumps(self.override_wave))
        return self

    def curve(self):
        if not isinstance(self.variation_curve,str) or len(self.variation_curve)>2000:raise ValueError('เส้นระดับยาวเกินกำหนด')
        try:values=[int(x.strip()) for x in self.variation_curve.split(',')]
        except ValueError:raise ValueError('เส้นระดับต้องเป็นตัวเลข 0–100 คั่นด้วยจุลภาค')
        if not 2<=len(values)<=100:raise ValueError('เส้นระดับต้องมี 2–100 จุด')
        for value in values:bounded(value,0,100,'จุดเส้นระดับ')
        return values

    def document(self):return asdict(self.validate())

    @classmethod
    def from_dict(cls,doc):
        if not isinstance(doc,dict) or set(doc)-{x.name for x in fields(cls)}:raise ValueError('ข้อมูลการตั้งค่ามีช่องที่ไม่รองรับ')
        return cls(**doc).validate()

    @classmethod
    def android_default(cls,channel=0):
        if channel==1:return cls(comfort=100,absolute=200,heat_up=10,heat_delay=1,heat_hold=30)
        return cls()

class ChannelRuntime:
    def __init__(self,settings,hard_limit,rng=None):
        self.s=settings.validate();self.hard=bounded(hard_limit,0,200,'ขีดจำกัด Windows')
        self.rng=rng or random.Random();self.scale=0. if settings.warmup else 1.
        self.heat=0.;self.hold=0.;self.idle=0.;self.heat_below=0.;self.adapt=0;self.adapt_up=0.;self.adapt_down=0.
        self.extra=0;self.auto_time=0.;self.restore_time=0.;self.auto_next=self.pick(settings.auto_min_time,settings.auto_max_time,settings.auto_random)
        self.variation_wait=0.;self.variation_end=0.;self.variation_start=0.;self.variation_value=0
        self.variation_next=self.pick(settings.interval_min,settings.interval_max,settings.interval_random)
        self.work=True;self.switch_at=None;self.curve=settings.curve()
        self.override=None
        if settings.override_wave:
            import json
            self.override=parse_wave(json.dumps(settings.override_wave))

    def pick(self,low,high,randomized):return self.rng.randint(low,high) if randomized else low

    def step(self,frame,target,elapsed,dt=.1):
        frame=validate_frame(frame);bounded(target,0,self.hard,'ระดับเป้าหมาย')
        if not math.isfinite(dt) or not 0<dt<=.5:raise ValueError('ช่วงเวลาประมวลผลไม่ถูกต้อง')
        s=self.s
        local=elapsed-(s.delay_seconds if s.delay else 0)
        gated=local<0 or (s.stop_timer and local>=s.stop_seconds)
        if s.intermittent and local>=0:
            if self.switch_at is None:self.switch_at=self.pick(s.work_min,s.work_max,s.work_random)
            while local>=self.switch_at:
                self.work=not self.work
                self.switch_at+=self.pick(s.work_min,s.work_max,s.work_random) if self.work else self.pick(s.pause_min,s.pause_max,s.pause_random)
            gated=gated or not self.work
        if gated:frame=SILENT
        emitting=any(frame[4:]) and target>0 and not gated
        self.idle=0 if emitting else self.idle+dt

        if s.adaptive:
            if emitting:
                self.adapt_down=0;self.adapt_up+=dt
                while self.adapt_up+1e-9>=s.adaptive_up:
                    self.adapt_up-=s.adaptive_up;self.adapt=min(s.adaptive_max,self.adapt+1)
            else:
                self.adapt_up=0;self.adapt_down+=dt
                while self.adapt_down+1e-9>=s.adaptive_down:
                    self.adapt_down-=s.adaptive_down;self.adapt=max(0,self.adapt-1)
        if s.auto:
            if emitting:
                self.restore_time=0;self.auto_time+=dt
                if self.auto_time+1e-9>=self.auto_next and self.extra<s.auto_max:
                    self.auto_time-=self.auto_next;self.extra+=1
                    self.auto_next=self.pick(s.auto_min_time,s.auto_max_time,s.auto_random)
            elif s.restore and self.extra:
                self.restore_time+=dt
                if self.restore_time+1e-9>=s.restore_time:
                    self.restore_time-=s.restore_time;self.extra-=1;self.auto_time=0

        variation=0
        if s.variation and not gated and target>0:
            if elapsed>=self.variation_end:
                if emitting:self.variation_wait+=dt
                if self.variation_wait+1e-9>=self.variation_next:
                    self.variation_wait=0;self.variation_start=elapsed
                    self.variation_end=elapsed+self.pick(s.variation_duration_min,s.variation_duration_max,s.duration_random)
                    self.variation_value=self.rng.randint(s.variation_min,s.variation_max)
                    self.variation_next=self.pick(s.interval_min,s.interval_max,s.interval_random)
            if elapsed<self.variation_end:
                tick=max(0,int(round((elapsed-self.variation_start)*10)))
                if s.variation_mode=='classic':variation=self.variation_value
                else:
                    low,high=min(self.curve),max(self.curve)
                    v=self.curve[tick%len(self.curve)]
                    variation=s.variation_max if high==low else int(math.floor(s.variation_min+(v-low)/(high-low)*(s.variation_max-s.variation_min)+.5))
                if self.override:frame=self.override.sample(tick)

        scope=2 if s.mode=='simple' else s.adaptive_scope
        absolute=min(self.hard,200,s.absolute+(self.adapt if scope&2 else 0))
        comfort=min(absolute,s.comfort+(self.adapt if scope&1 else 0))
        requested=min(absolute,target+self.extra+variation) if target>0 and not gated else 0
        if s.mode=='complex':
            if self.hold>0:
                self.hold=max(0,self.hold-dt);self.heat=100*self.hold/s.heat_hold
            elif emitting and requested>comfort:
                self.heat_below=0
                self.heat=min(100,self.heat+dt*100/s.heat_up)
                if self.heat>=100-1e-7:self.hold=float(s.heat_hold)
            else:
                self.heat_below+=dt
                if self.heat_below+1e-9>=s.heat_delay:self.heat=max(0,self.heat-dt*100/s.heat_down)
        limit=comfort if self.hold>0 and s.mode=='complex' else absolute
        requested=min(requested,limit)
        if s.warmup:
            if emitting:
                seconds=s.warm_low+(s.warm_high-s.warm_low)*requested/200
                self.scale=min(1.,self.scale+dt/seconds)
            elif s.cooldown and self.idle>=s.cool_delay:
                seconds=s.cool_high+(s.cool_low-s.cool_high)*requested/200
                self.scale=max(0.,self.scale-dt/seconds)
        else:self.scale=1.
        output=frame[:4]+bytes(math.ceil(x*self.scale) for x in frame[4:])
        if requested==0:output=SILENT
        return requested,output,{'limit':limit,'heat':round(self.heat),'warm':round(self.scale*100),'extra':self.extra,'variation':variation,'gated':gated}
