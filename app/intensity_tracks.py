from core import bounded, parse_wave
import json
import math

def profile(low, high, rate=None, mode=None, *, step_ms=None):
    bounded(low, 0, 200, 'ต่ำสุด')
    bounded(high, low, 200, 'สูงสุด')
    if (rate is None)==(step_ms is None):
        raise ValueError('กำหนดความเร็วเพิ่มระดับหนึ่งแบบ')
    if step_ms is None:
        bounded(rate, 1, 50, 'ระดับต่อวินาที')
    else:
        bounded(step_ms, 1, 60000, 'เวลาเพิ่มหนึ่งระดับ (ms)')
    if mode not in ('hold', 'triangle', 'restart'):
        raise ValueError('รูปแบบช่วงความแรงไม่ถูกต้อง')
    timing={'rate':rate} if step_ms is None else {'step_ms':step_ms}
    return dict(low=low,high=high,mode=mode,**timing)

def step_milliseconds(p):
    return p['step_ms'] if 'step_ms' in p else round(1000/p['rate'])

def segment_seconds(value):
    if type(value) not in (int,float) or not math.isfinite(value) or not .001<=value<=3600:
        raise ValueError('เวลาช่วงต้องอยู่ในช่วง 1–3600000 ms')
    return round(value*1000)/1000

def level(p, elapsed):
    span = p['high'] - p['low']
    if not span:
        return p['low']
    distance = max(0,elapsed) * (p['rate'] if 'rate' in p else 1000/p['step_ms'])
    if p['mode'] == 'triangle':
        distance = span - abs(span - distance % (2 * span))
    elif p['mode'] == 'restart':
        distance %= span
        if distance == 0 and elapsed > 0:
            distance = span
    return p['low'] + min(span, distance)

def sample(track, elapsed):
    phase = elapsed % sum(row[1] for row in track)
    for wave, duration, ramp in track:
        if phase < duration:
            return wave, phase, ramp
        phase -= duration
    return track[-1][0], 0, track[-1][2]

def read_tracks(doc):
    if doc.get('format') != 'coyote-th-sequence':
        raise ValueError('รูปแบบลำดับไม่ถูกต้อง')
    if doc.get('version') == 1:
        tracks = [[dict(wave=row[ch], seconds=row['seconds']) for row in doc['segments']] for ch in ('a','b')]
    elif doc.get('version') == 2:
        tracks = [doc['tracks'][ch] for ch in ('a','b')]
    else:
        raise ValueError('ไม่รองรับเวอร์ชันลำดับ')
    result = []
    for track in tracks:
        if not isinstance(track, list) or len(track) > 100:
            raise ValueError('รองรับไม่เกิน 100 ช่วงต่อช่อง')
        result.append([(parse_wave(json.dumps(row['wave'])), segment_seconds(row['seconds']),
                        profile(**row['profile']) if row.get('profile') is not None else None) for row in track])
    return result
