"""Protocol-independent, validated pulse models. GPL-3.0-or-later."""
from dataclasses import dataclass
import json
import math

SILENT = bytes([10] * 4 + [0] * 4)

def bounded(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name}: ต้องเป็นจำนวนเต็ม {low}–{high}')
    return value

def validate_frame(frame):
    if isinstance(frame, str):
        if len(frame) != 16:
            raise ValueError('หนึ่งเฟรมต้องมีเลขฐานสิบหก 16 ตัว')
        frame = bytes.fromhex(frame)
    elif isinstance(frame, list):
        for x in frame:
            bounded(x, 0, 255, 'ข้อมูลเฟรม')
        frame = bytes(frame)
    if not isinstance(frame, bytes) or len(frame) != 8:
        raise ValueError('หนึ่งเฟรมต้องมี 8 ไบต์')
    for x in frame[:4]:
        bounded(x, 10, 240, 'รหัสคาบพัลส์')
    for x in frame[4:]:
        bounded(x, 0, 100, 'ระดับพัลส์')
    return frame

def frequency_code(period_ms):
    bounded(period_ms, 10, 1000, 'คาบพัลส์ (ms)')
    if period_ms <= 100:
        return period_ms
    if period_ms <= 600:
        return (period_ms - 100) // 5 + 100
    return (period_ms - 600) // 10 + 200

def b0(a, b, frame_a=SILENT, frame_b=SILENT, seq=0, change=False):
    bounded(a, 0, 200, 'ช่อง A'); bounded(b, 0, 200, 'ช่อง B')
    bounded(seq, 0, 15, 'ลำดับ')
    if change and not seq:
        raise ValueError('การเปลี่ยนระดับต้องรอการตอบรับด้วยลำดับที่ไม่ใช่ศูนย์')
    return bytes([0xB0, (seq << 4) | (15 if change else 0), a, b]) + validate_frame(frame_a) + validate_frame(frame_b)

def bf(limits, balance):
    if len(limits) != 2 or len(balance) != 4:
        raise ValueError('จำนวนพารามิเตอร์ไม่ถูกต้อง')
    return bytes([0xBF] + [bounded(x, 0, 200, 'ขีดจำกัด') for x in limits] + [bounded(x, 0, 255, 'สมดุล') for x in balance])

@dataclass(frozen=True)
class Wave:
    name: str
    frames: tuple[bytes, ...]
    android_source: str | None = None
    tags: tuple[str, ...] = ()

    def __post_init__(self):
        if not isinstance(self.name, str) or not 1 <= len(self.name.strip()) <= 80:
            raise ValueError('ชื่อคลื่นต้องยาว 1–80 ตัวอักษร')
        if not 1 <= len(self.frames) <= 36000:
            raise ValueError('คลื่นต้องมี 1–36000 เฟรม')
        for frame in self.frames:
            validate_frame(frame)
        if len(self.tags)>30 or any(not isinstance(tag,str) or not 1<=len(tag)<=80 for tag in self.tags):
            raise ValueError('แท็กคลื่นไม่ถูกต้อง')

    def sample(self, index):
        return self.frames[index % len(self.frames)]

    def document(self):
        result={'format': 'coyote-th-wave', 'version': 1, 'name': self.name,
                'frames': [f.hex().upper() for f in self.frames]}
        if self.android_source is not None:result['android_source']=self.android_source
        if self.tags:result['tags']=list(self.tags)
        return result

def parse_wave(text):
    if len(text) > 2_000_000:
        raise ValueError('ไฟล์ใหญ่เกิน 2 MB')
    doc = json.loads(text)
    if not isinstance(doc, dict) or doc.get('format') != 'coyote-th-wave' or doc.get('version') != 1:
        raise ValueError('รองรับไฟล์ coyote-th-wave เวอร์ชัน 1 เท่านั้น ยังไม่รองรับ .dg4')
    if not isinstance(doc.get('frames'), list):
        raise ValueError('ไม่พบรายการเฟรม')
    frames=tuple(validate_frame(f) for f in doc['frames'])
    tags=doc.get('tags',[])
    if not isinstance(tags,list):raise ValueError('แท็กต้องเป็นรายการ')
    if 'android_source' in doc:
        from android_wave import AndroidWave
        compiled=AndroidWave.parse(doc['android_source'],doc.get('name')).compile()
        if compiled.frames!=frames:raise ValueError('ข้อมูลตัวแก้ไขไม่ตรงกับเฟรมคลื่น')
        return Wave(compiled.name,frames,compiled.android_source,tuple(tags))
    return Wave(doc.get('name'),frames,tags=tuple(tags))

def generate_wave(name, shape, period, amplitude, seconds):
    freq = frequency_code(period)
    bounded(amplitude, 0, 100, 'ระดับพัลส์')
    bounded(seconds, 1, 60, 'ระยะเวลา')
    if shape not in ('steady', 'sine', 'ramp', 'beat'):
        raise ValueError('รูปแบบไม่ถูกต้อง')
    frames = []
    for i in range(seconds * 10):
        samples = []
        for j in range(4):
            phase = (i * 4 + j) / (seconds * 40)
            gain = {'steady': 1, 'sine': (1 - math.cos(2 * math.pi * phase)) / 2,
                    'ramp': phase, 'beat': float((i * 4 + j) % 40 < 12)}[shape]
            samples.append(round(amplitude * gain))
        frames.append(bytes([freq] * 4 + samples))
    return Wave(name, tuple(frames))

THAI_NAMES = ['บีบเป็นจังหวะ', 'ฟองอากาศ', 'จังหวะ', 'คลื่นอากาศ', 'ก้าวเต้น', 'ไต่ระดับ',
              'ร่มเงา', 'พัลส์', 'ลมหายใจ', 'น้ำขึ้นลง', 'สั่นเป็นจังหวะ', 'เสียดสีเร็ว',
              'เสียดสีไล่ระดับ', 'หัวใจเต้น', 'บีบอัด', 'จังหวะต่อเนื่อง', 'เม็ดละเอียด',
              'กระเด้ง', 'ระลอกน้ำ', 'ฝนตก', 'เคาะจังหวะ', 'สัญญาณ', 'คลื่นสลับ 1', 'คลื่นสลับ 2']

def presets():
    from dataclasses import replace
    from android_wave import android_presets
    from android_data import PRESET_RECORDS
    from preset_tags import TAGS
    return [replace(wave.compile(),tags=tuple(TAGS.get(record['id'],())))
            for wave,record in zip(android_presets(),PRESET_RECORDS)]
