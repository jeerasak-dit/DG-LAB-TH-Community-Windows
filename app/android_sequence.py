"""Export importable Android waves and a separate, ordered setup manifest."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
from android_wave import AndroidWave

def export_bundle(filename, tracks):
    if not any(tracks):
        raise ValueError('เพิ่มช่วงอย่างน้อยหนึ่งช่องก่อนส่งออก')
    destination=Path(filename)
    temporary=destination.with_suffix('.zip.tmp')
    manifest={'tracks':{'A':[],'B':[]}}
    lines=['นำเข้าไฟล์ .pulse ใน DG-LAB Android แล้วจัดรายการแต่ละช่องตามลำดับด้านล่าง',
           'ZIP ใช้ส่งคลื่นเข้าคลัง JSON ใช้อ้างอิงชื่อ เวลา และช่วงความแรง ตั้งค่าเหล่านี้ใน Android ตามตัวเลือกที่มี']
    skipped=0
    try:
        with ZipFile(temporary,'w',ZIP_DEFLATED) as archive:
            for channel, track in zip('AB',tracks):
                for index,(wave,seconds,profile) in enumerate(track,1):
                    entry=f'pulse-{index:03d}-{channel}.pulse'
                    if wave.android_source is not None:
                        verified=AndroidWave.parse(wave.android_source,wave.name)
                        if verified.compile().frames!=wave.frames:
                            raise ValueError('ข้อมูล .pulse ไม่ตรงกับคลื่น '+wave.name)
                        archive.writestr(entry,verified.serialize())
                    else:
                        entry=None
                        skipped+=1
                    manifest['tracks'][channel].append(dict(name=wave.name,file=entry,seconds=seconds,profile=profile))
                    lines.append(f'{channel} {index:03d}  {wave.name}  {seconds} วินาที  {entry or "ไม่มีไฟล์ .pulse"}  {profile or ""}')
            archive.writestr('playlist-reference.json',json.dumps(manifest,ensure_ascii=False,indent=2))
            archive.writestr('README-TH.txt','\n'.join(lines))
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return skipped
