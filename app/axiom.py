"""Offline Axiom round scheduler using built-in procedural waveform patterns.

Uses the existing Windows output pipeline; never opens its own Bluetooth link.
"""
import math
import random
from core import Wave, frequency_code
from axiom_data import CUSTOM

BUILTINS = ('vibrate','steady','wave','pulse','climb','tickle','throb','chaos')
NAMES = BUILTINS + tuple(CUSTOM)
DEFAULT = dict(patterns=list(NAMES), low=30, high=70, feel=0, bmode=0,
               active=180000, rest=120000)

def validate(options):
    if not isinstance(options,dict): raise ValueError('Axiom: invalid settings')
    o=dict(options)
    if not isinstance(o.get('patterns'),(list,tuple)) or not o['patterns'] or any(n not in NAMES for n in o['patterns']):
        raise ValueError('Axiom: เลือกคลื่นอย่างน้อยหนึ่งแบบ / Select at least one pattern')
    for k,lo,hi in [('low',5,100),('high',5,100),('feel',0,45),('bmode',0,3),('active',20000,300000),('rest',10000,300000)]:
        if type(o.get(k)) is not int or not lo<=o[k]<=hi: raise ValueError('Axiom: invalid '+k)
    if o['low']>o['high'] or o['feel'] not in (0,10,20,30,45): raise ValueError('Axiom: invalid range or Pulse feel')
    o['patterns']=list(dict.fromkeys(o['patterns']))
    return o

def make_wave(name, feel=0, rng=None):
    rng=rng or random.Random()
    if name in CUSTOM:
        steps=CUSTOM[name]
    elif name in ('vibrate','steady','throb'):
        steps=[({'vibrate':10,'steady':20,'throb':150}[name],100)]
    elif name=='wave': steps=[(20,50-50*math.cos(2*math.pi*k/160)) for k in range(160)]
    elif name=='pulse': steps=[(15,100)]*20+[(15,0)]*20
    elif name=='climb': steps=[(25,100*k/320) for k in range(320)]
    elif name=='tickle': steps=[(10,20+rng.random()*30) for _ in range(40)]
    elif name=='chaos': steps=[(10+rng.random()*90,rng.random()*100) for _ in range(80)]
    else: raise ValueError(name)
    # Repeat short/non-aligned cycles to preserve every 25 ms sample.
    size=math.lcm(len(steps),4)
    frames=[]
    for i in range(0,size,4):
        chunk=[steps[(i+j)%len(steps)] for j in range(4)]
        frames.append(bytes([frequency_code(feel or int(ms+.5)) for ms,_ in chunk]+
                            [max(0,min(100,int(a+.5))) for _,a in chunk]))
    return Wave('Axiom · '+name,tuple(frames),tags=('Axiom',))

class AxiomRuntime:
    def __init__(self, options, now=0, rng=None):
        self.options=validate(options); self.rng=rng or random.Random()
        self.phase='lead'; self.end=now+5; self.round=0; self.last=None
        self.waves=[make_wave('steady')]*2; self.factors=[0.,0.]
        self.started=now

    def update(self, options):
        self.options=validate(options)
        # Preserve elapsed time. New settings apply at the next round.

    def sample(self, now):
        o=self.options
        if now>=self.end:
            self.started=now
            if self.phase=='active':
                self.phase='rest';self.factors=[0.,0.]
                self.end=now+self.rng.uniform(10000,o['rest'])/1000
            else:
                self.phase='active';self.round+=1
                choices=[n for n in o['patterns'] if n!=self.last] or o['patterns']
                a=self.rng.choice(choices);self.last=a
                b=self.rng.choice([n for n in o['patterns'] if n!=a] or [a]) if o['bmode']==3 else a
                self.waves=[make_wave(a,o['feel'],self.rng),make_wave(b,o['feel'],self.rng)]
                if o['bmode']==1:self.waves[1]=self.waves[0]
                f=self.rng.uniform(o['low'],o['high'])/100
                self.factors=[f,0.]
                if o['bmode']==1:self.factors=[f,f]
                elif o['bmode']==2:self.factors=[f,0.] if self.round%2 else [0.,f]
                elif o['bmode']==3:self.factors=[f,self.rng.uniform(o['low'],o['high'])/100]
                self.end=now+self.rng.uniform(20000,o['active'])/1000
        return self.waves,self.factors,int(max(0,now-self.started)*10)
