from math import cos, pi
from random import Random

# Independent intensity envelopes based on the published descriptions.
PROFILES = (
    ('The Tease', 'ขึ้นแล้วถอยก่อนเริ่มรอบใหม่'),
    ('The Slow Burner', 'ค่อย ๆ ไต่ระดับและขึ้นสูงช่วงท้าย'),
    ('The Wildcard', 'สลับระดับและจังหวะแบบสุ่ม'),
    ('The Relentless', 'ไต่ระดับแล้วค้าง'),
    ('The Gentle One', 'จังหวะเบาพร้อมช่วงพัก'),
    ('The Drill Sergeant', 'สลับช่วงเล่นกับช่วงพักคงที่'),
    ('The Metronome', 'ขึ้น 5 วินาที ลง 5 วินาที'),
    ('The Tidal', 'ขึ้นลงเป็นคลื่นยาว'),
    ('The Staircase', 'ขึ้นทีละขั้นและค้างก่อนขึ้นต่อ'),
    ('The Jolt', 'สลับช่วงเงียบกับพัลส์สั้น'),
)


class AutoEnvelope:
    def __init__(self, index):
        self.index = index
        rng = Random()
        self.seed = rng.getrandbits(32)
        self.block = None
        self.draw = 0

    def at(self, seconds, available):
        if self.index == 0:
            phase = seconds % 24
            return .2 + .75 * (phase/20 if phase < 20 else (24-phase)/4)
        if self.index == 1:
            return .12 + .88 * min(1, seconds/max(1, available))**1.6
        if self.index in (2, 9):
            block = int(seconds // (4 if self.index == 2 else 8))
            if block != self.block:
                self.block = block
                self.draw = Random(self.seed + block).random()
            if self.index == 2:
                return .18 + .78*self.draw
            return .45+.55*self.draw if 5+self.draw <= seconds%8 < 6+self.draw else 0
        if self.index == 3:
            return min(1,seconds/25)
        if self.index == 4:
            phase = seconds % 18
            return .25+.2*(1+cos(2*pi*phase/3))/2 if phase < 13 else 0
        if self.index == 5:
            return .85 if seconds % 12 < 8 else 0
        if self.index == 6:
            return 1-abs((seconds % 10)/5-1)
        if self.index == 7:
            return (1-cos(2*pi*(seconds % 38)/38))/2
        return min(1, .15 + .1*int(seconds//9))
