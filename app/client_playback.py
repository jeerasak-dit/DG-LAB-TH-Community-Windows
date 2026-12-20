"""Apply DG-LAB-Client wave and level commands through the existing Windows engine."""

import asyncio
import time

from core import SILENT, Wave, validate_frame


class ClientPlayback:
    def __init__(self, engine):
        self.engine = engine
        self.lock = asyncio.Lock()
        self.silent = Wave('—', (SILENT,))
        self.armed = False
        self.waves = [self.silent, self.silent]
        self.levels = [0, 0]
        self.limits = [0, 0]
        self.soft_caps = [0, 0]
        self.client_limits = [0, 0]
        self.balance = [0] * 4
        self.duration = 0
        self.ramp = 0

    async def arm(self, limits, balance, duration, ramp):
        async with self.lock:
            if not self.engine.ready or self.engine.task is not None:
                raise RuntimeError('The Windows transport must be connected and idle')
            self.waves[:] = [self.silent, self.silent]
            self.levels[:] = [0, 0]
            self.limits[:] = limits
            self.soft_caps[:] = limits
            self.client_limits[:] = limits
            self.balance = balance
            self.duration = duration
            self.ramp = ramp
            self.armed = True

    async def disarm(self):
        async with self.lock:
            if self.armed:
                self.armed = False
                await self.engine.stop()

    async def update_local_limits(self, caps):
        async with self.lock:
            self.soft_caps = caps
            self.restrict_levels()

    def restrict_levels(self):
        self.limits = [min(a, b) for a, b in zip(self.client_limits, self.soft_caps)]
        self.levels = [min(value, limit) for value, limit in zip(self.levels, self.limits)]
        if self.engine.task is not None:
            self.engine.set_live_limits(self.limits, self.levels)

    async def apply(self, message):
        async with self.lock:
            if not self.armed or not self.engine.ready or self.engine.stop_requested and self.engine.task:
                return
            command = message['command']
            if command == 'native-limits':
                incoming = message['limits']
                if len(incoming) != 2 or any(type(n) is not int or not 0 <= n <= 200 for n in incoming):
                    raise ValueError('Invalid channel limits')
                self.client_limits = incoming
            else:
                channel = message['channel'] - 1
                if channel not in (0, 1):
                    raise ValueError('Unknown output channel')
                if command == 'native-wave':
                    frames = message['frames']
                    if not isinstance(frames, list) or not 1 <= len(frames) <= 36000:
                        raise ValueError('Invalid waveform')
                    self.waves[channel] = Wave('Client ' + 'AB'[channel], tuple(map(validate_frame, frames)))
                    self.engine.change_manual_wave(channel, self.waves[channel])
                elif command == 'native-clear':
                    self.levels[channel] = 0
                    self.waves[channel] = self.silent
                    self.engine.change_manual_wave(channel, self.silent)
                elif command == 'native-strength':
                    value, mode = message['value'], message['mode']
                    if type(value) is not int or not 0 <= value <= 200 or mode not in (0, 1, 2):
                        raise ValueError('Invalid channel strength')
                    desired = value if mode == 2 else self.levels[channel] + (-value if mode == 0 else value)
                    if self.waves[channel] is self.silent:
                        desired = 0
                    self.levels[channel] = min(self.limits[channel], max(0, desired))
            self.restrict_levels()
            if self.engine.task is None and command == 'native-strength' and any(self.levels):
                self.engine.heartbeat = time.monotonic()
                await self.engine.start(dict(
                    segments=[(*self.waves, 1)], live_manual=True,
                    limits=self.limits, targets=self.levels, balance=self.balance,
                    duration_ms=self.duration, ramp_ms=self.ramp))
