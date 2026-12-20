from collections import deque
from dataclasses import dataclass
from core import SILENT, Wave

HISTORY_FRAMES = 1200

def period_ms(code):
    if code <= 100:
        return code
    if code <= 200:
        return 100 + (code - 100) * 5
    return 600 + (code - 200) * 10

@dataclass(frozen=True)
class ClipSnapshot:
    first: int
    frames: tuple

    @property
    def end(self):
        return self.first + len(self.frames)

    def make_waves(self, name, channels, start, end):
        if not self.first <= start < end <= self.end:
            raise ValueError('เลือกช่วงเริ่มและจบที่อยู่ในบันทึก')
        selected=self.frames[start-self.first:end-self.first]
        return [Wave(name+' '+('AB'[ch]),tuple(frame[ch] for frame in selected))
                for ch in channels]

class PlaybackHistory:
    def __init__(self):
        self.reset()

    def reset(self):
        self.frames=deque(maxlen=HISTORY_FRAMES)
        self.count=0

    def feed(self, frames, commands):
        rows=tuple(tuple(frame if commands[ch] else SILENT for ch,frame in enumerate(pair))
                   for pair in zip(*frames))
        self.frames.extend(rows)
        self.count+=len(rows)
        return rows

    def snapshot(self):
        return ClipSnapshot(self.count-len(self.frames),tuple(self.frames))
