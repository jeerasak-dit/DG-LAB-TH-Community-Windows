"""Local rules and playback for PawPrint and Opossum."""

import asyncio
from dataclasses import dataclass
from time import monotonic

from accessory_ble import AccessoryLink, opp_levels, opp_pulse, paw_lights, paw_settings
from core import bounded


@dataclass(frozen=True)
class OpossumSettings:
    source: str
    level: tuple
    pulse: tuple
    duration: int
    low: float
    high: float
    paw_event: int
    waves: tuple = (None, None)


@dataclass(frozen=True)
class PawRoute:
    event: int
    coyote: tuple
    opossum: bool
    stop_all: bool
    civet: int
    threshold: float


class AccessoryControl:
    def __init__(self, engine):
        self.engine = engine
        self.opossum = AccessoryLink('opossum',self.event)
        self.paw = AccessoryLink('paw',self.event)
        self.task = None
        self.opossum_settings = None
        self.reported_levels = None
        self.stopping = False
        self.paw_route = None
        self.home_stops = False
        self.home_down = False
        self.events = set()
        self.paw_mode = 0
        self.paw_last_sample = 0.
        self.stop_task = None
        self.stop_rule_matched = False
        self.coyote = None

    def event(self, kind, value):
        if kind=='paw-link':
            if value is None and self.paw_route and any((*self.paw_route.coyote,self.paw_route.opossum,self.paw_route.stop_all)):
                self.request_stop()
            self.events.clear()
            self.stop_rule_matched = False
            self.paw_mode = 0
            self.paw_last_sample = 0.
        elif kind=='paw-trigger':
            header, event, _ = value
            if header==0x5a:
                self.paw_switch(event, True)
            elif header==0x5b:
                self.paw_switch(event, False)
        elif kind=='paw-sample':
            self.paw_last_sample = monotonic()
            self.paw_switch(0, value[0])
        elif kind=='opossum-buttons':
            home = 'HOME' in value[1]
            if home and not self.home_down and self.home_stops:
                self.request_stop()
            self.home_down = home
        elif kind=='opossum-link':
            self.home_down = False
            if value is None:
                self.stopping = True
                self.reported_levels = None
        elif kind=='opossum-levels':
            self.reported_levels = value
        self.engine.emit(kind,value)

    def pressure(self):
        if self.engine.pressure is not None and monotonic()-self.engine.pressure_time<=1:
            return self.engine.pressure
        return None

    def triggered(self, event):
        if self.paw_unavailable():
            return False
        return bool(self.events) if event==0 else event in self.events

    def paw_unavailable(self):
        return not self.paw.connected or (self.paw_mode==0xd0 and monotonic()-self.paw_last_sample>1)

    def paw_switch(self, event, active):
        if active:
            self.events.add(event)
        else:
            self.events.discard(event)
        self.update_stop_rule()

    def update_stop_rule(self):
        matches = bool(self.paw_route and self.paw_route.stop_all and self.paw_matched(allow_missing=False))
        if matches and not self.stop_rule_matched:
            self.request_stop()
        self.stop_rule_matched = matches

    def request_stop(self):
        if self.stop_task is None or self.stop_task.done():
            self.stop_task = asyncio.create_task(self.stop_all())

    async def stop_all(self):
        try:
            await self.engine.stop()
        except Exception as error:
            self.engine.emit('log',str(error))

    def paw_matched(self, *, allow_missing=True):
        route = self.paw_route
        if route is None or not self.triggered(route.event):
            return False
        pressure = self.pressure()
        if route.civet and pressure is None:
            return allow_missing  # A missing required sensor may mute output, never resume it.
        return route.civet==0 or (pressure<=route.threshold if route.civet==1 else pressure>=route.threshold)

    def coyote_gate(self):
        route = self.paw_route
        if route is not None and (self.paw_matched() or self.paw_unavailable()):
            return route.coyote
        return False,False

    async def action(self, kind, action, value):
        link = self.opossum if kind=='opossum' else self.paw
        if action=='scan':
            await link.scan()
        elif action=='latest':
            await link.scan(value)
        elif action=='connect':
            await link.connect(value)
        elif action=='disconnect':
            if kind=='opossum':
                await self.stop_opossum()
            await link.close()
        elif kind=='paw':
            await self.paw_action(action,value)
        elif action=='reports':
            await link.write(bytes((0x50,1,int(value))))
        elif action=='home':
            self.home_stops = bool(value)
        elif action=='play':
            self.start_opossum(value)
        elif action=='stop':
            await self.stop_opossum()
        else:
            raise ValueError('Unknown Opossum command')

    async def paw_action(self, action, value):
        if action=='route':
            if value and not self.paw.connected:
                raise RuntimeError('Connect PawPrint before arming a rule')
            if value:
                bounded(value.event,0,24,'PawPrint event')
                bounded(value.civet,0,2,'Civet condition')
            self.paw_route = value
            self.stop_rule_matched = False
            self.engine.emit('paw-route',bool(value))
            self.update_stop_rule()
        elif action=='config':
            color,mode,settings = value
            packet = paw_settings(color,mode,settings)
            if self.paw_route and self.events:
                raise RuntimeError('Disarm the active PawPrint rule before changing trigger mode')
            await self.paw.write(packet)
            self.events.clear()
            self.paw_mode = mode
            self.paw_last_sample = 0.
            self.update_stop_rule()
        elif action=='reset':
            await self.paw.write(bytes([0x5f]))
        elif action=='detect':
            if self.paw_route:
                raise RuntimeError('Disarm the PawPrint rule before detecting angles')
            await self.paw.write(bytes([0x60]))
            self.events.clear()
            self.paw_mode = 0
        elif action=='lights':
            await self.paw.write(paw_lights(*value))
        else:
            raise ValueError('Unknown PawPrint command')

    def start_opossum(self, settings):
        if not self.opossum.connected or (self.task and self.stopping):
            raise RuntimeError('Connect Opossum and wait for any pending stop')
        if settings.source not in ('manual','coyote','civet','paw') or settings.low>=settings.high:
            raise ValueError('Choose a valid source and ordered Civet thresholds')
        for n in settings.level:
            bounded(n,0,200,'Opossum intensity')
        for n in settings.pulse:
            bounded(n,0,100,'Opossum Pulse')
        bounded(settings.duration,100,3600000,'Opossum duration')
        bounded(settings.paw_event,0,24,'PawPrint event')
        if settings.source=='civet' and self.pressure() is None:
            raise RuntimeError('Start live Civet pressure before playing')
        if settings.source=='paw' and not self.paw.connected:
            raise RuntimeError('Connect PawPrint before playing')
        self.opossum_settings = settings
        if self.task:
            return
        self.stopping = False
        self.task = asyncio.create_task(self.play_opossum())
        self.engine.emit('opossum-playing',True)

    async def play_opossum(self):
        start = monotonic()
        last = None
        allowed = False
        source = None
        index = 0
        try:
            while not self.stopping and self.opossum.connected:
                now = monotonic()
                config = self.opossum_settings
                if config.source != source:
                    source,allowed = config.source,False
                remaining = config.duration/1000-(now-start)
                if remaining<=0 or now-self.engine.heartbeat>2:
                    break
                levels = config.level
                samples = [wave.sample(index)[4:] if wave else (100,)*4 for wave in config.waves]
                if config.source=='coyote':
                    fresh = self.coyote is not None and now-self.coyote[0]<1
                    if fresh:
                        _,commands,limits,frames = self.coyote
                        levels = tuple(cap*command//limit if limit else 0 for cap,command,limit in zip(levels,commands,limits))
                        samples = [frames[ch][0][4:] for ch in (0,1)]
                    else:
                        levels = (0,0)
                elif config.source=='civet':
                    pressure = self.pressure()
                    if pressure is None:
                        raise RuntimeError('Civet pressure data lost')
                    allowed = pressure<config.high if allowed else pressure<=config.low
                    if not allowed:
                        levels = (0,0)
                elif config.source=='paw':
                    if not self.paw.connected:
                        raise RuntimeError('PawPrint disconnected')
                    if not self.triggered(config.paw_event):
                        levels = (0,0)
                if self.paw_route and self.paw_route.opossum and (self.paw_matched() or self.paw_unavailable()):
                    levels = (0,0)
                exceeds = self.reported_levels and any(actual>limit for actual,limit in zip(self.reported_levels,levels))
                if levels!=last or exceeds:
                    await self.opossum.write(opp_levels(*levels))
                    last = levels
                samples = [tuple(n*config.pulse[ch]//100 for n in samples[ch]) if levels[ch] else (0,)*4 for ch in (0,1)]
                await self.opossum.write(opp_pulse(*samples))
                self.engine.emit('opossum-output',(levels,remaining))
                index += 1
                await asyncio.sleep(max(0,.1-(monotonic()-now)))
        except Exception as error:
            self.engine.emit('opossum-notice',str(error))
        finally:
            try:
                if self.opossum.connected:
                    await self.opossum.silence()
            except Exception as error:
                self.engine.emit('opossum-notice',f'STOP: {error}')
            self.task = None
            self.engine.emit('opossum-output',((0,0),0))
            self.engine.emit('opossum-playing',False)

    async def stop_opossum(self):
        self.stopping = True
        if self.task:
            await self.task

    async def close(self):
        self.paw_route = None
        await self.stop_opossum()
        try:
            await self.opossum.close()
        finally:
            await self.paw.close()
