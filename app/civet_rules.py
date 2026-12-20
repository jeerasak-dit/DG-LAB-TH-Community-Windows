from random import randint


class CivetRules:
    """Pressure state for a single session, shared by live and simulated input."""

    def __init__(self, config):
        self.config = config
        self.low, self.high = config['low'], config['high']
        self.gap = config.get('gap', .3)
        self.phase = 'กำลังเล่น'
        self.count = 0
        self.phase_since = 0
        self.crossed = None
        self.previous = None
        self.adjusted = 0
        self.compensated_at = 0
        self.final_count=self.choose_final_count(config)

    @staticmethod
    def choose_final_count(config):
        minimum=config.get('final_count',0)
        maximum=config.get('final_count_max',0)
        if maximum and not 1<=minimum<=maximum:
            raise ValueError('ช่วงสุ่มจำนวนรอบ Civet ไม่ถูกต้อง')
        return randint(minimum,maximum) if maximum else minimum

    def reconfigure(self, config, elapsed):
        if any(self.config.get(key)!=config.get(key) for key in ('low','high','gap')):
            self.low,self.high=config['low'],config['high']
            self.gap=config.get('gap',.3)
            self.crossed=None
            self.adjusted=elapsed
        if any(self.config.get(key)!=config.get(key) for key in ('final_count','final_count_max')):
            self.final_count=self.choose_final_count(config)
        if self.config.get('leak')!=config.get('leak'):
            self.compensated_at=elapsed
        self.config=config

    def finished(self, elapsed):
        duration = self.config.get('final_seconds', 0)
        return self.phase == 'ช่วงสุดท้าย' and duration > 0 and elapsed - self.phase_since >= duration

    def update(self, pressure, stamp, elapsed):
        if self.previous is not None and stamp <= self.previous[0]:
            return
        change = 0 if self.previous is None else pressure - self.previous[1]
        self.previous = stamp, pressure
        c = self.config
        leak = c.get('leak', 0)
        minutes = int((elapsed - self.compensated_at) // 60)
        if leak and minutes:
            correction = minutes * leak / 60
            self.low = max(0., self.low - correction)
            self.high = max(self.low + self.gap, self.high - correction)
            self.compensated_at += minutes * 60
        if self.phase == 'พัก':
            if elapsed - self.phase_since < c['cooldown']:
                return
            delay = c.get('blue_delay', 0)
            if delay and elapsed - self.phase_since >= c['cooldown'] + delay + 10 and elapsed - self.adjusted >= 10:
                increase = max(0., pressure-self.low)*c['blue_rate']/100
                self.low = min(self.high-self.gap, self.low+increase)
                self.adjusted = elapsed
            if self._held(pressure <= self.low, stamp, c.get('recovery', 0)):
                self._phase('กำลังเล่น', elapsed)
            return
        if self.phase == 'ช่วงสุดท้าย':
            return
        delay = c.get('red_delay', 0)
        if delay and elapsed - self.phase_since >= delay and elapsed - self.adjusted >= 10:
            self._lower(c['red_rate'])
            self.adjusted = elapsed
        rise = c.get('rise', 0)
        spike = rise > 0 and pressure >= self.low and change >= (self.high-self.low)*rise/100
        above = self._held(pressure >= self.high, stamp, c.get('red_hold', 0))
        if not (above or spike):
            return
        count = self.final_count
        seconds = c.get('final_after', 0)
        if (count and self.count >= count) or (seconds and elapsed >= seconds):
            self._phase('ช่วงสุดท้าย', elapsed)
        else:
            self.count += 1
            self._lower(c.get('red_after', 0))
            self._phase('พัก', elapsed)

    def _lower(self, percent):
        drop = min(self.high-self.gap, self.high * percent/100)
        self.high -= drop
        self.low = max(0., min(self.high-self.gap, self.low-drop*self.config.get('blue_follow', 0)/100))

    def _held(self, condition, stamp, seconds):
        if not condition:
            self.crossed = None
            return False
        if self.crossed is None:
            self.crossed = stamp
        return stamp - self.crossed >= seconds

    def _phase(self, phase, elapsed):
        self.phase = phase
        self.phase_since = self.adjusted = elapsed
        self.crossed = None
