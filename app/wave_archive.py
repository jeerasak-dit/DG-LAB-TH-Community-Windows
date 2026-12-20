import zipfile
from pathlib import Path,PurePosixPath
from android_wave import load_wave_text

def read_wave_archive(filename):
    if Path(filename).stat().st_size>10_000_000:raise ValueError('ZIP ใหญ่เกิน 10 MB')
    result=[]
    with zipfile.ZipFile(filename) as archive:
        entries=[e for e in archive.infolist() if not e.is_dir() and e.filename.lower().endswith('.pulse')]
        if not 1<=len(entries)<=200:raise ValueError('ZIP ต้องมี 1–200 ไฟล์ .pulse')
        if sum(e.file_size for e in entries)>10_000_000:raise ValueError('ข้อมูลคลื่นหลังคลาย ZIP ใหญ่เกิน 10 MB')
        for entry in entries:
            if entry.file_size>200_000:raise ValueError('คลื่นใน ZIP ใหญ่เกินกำหนด')
            # Read members in memory; paths can never write outside the application.
            with archive.open(entry) as stream:
                data=stream.read(200_001)
                if len(data)>200_000:raise ValueError('คลื่นใน ZIP ใหญ่เกินกำหนด')
            name=PurePosixPath(entry.filename.replace('\\','/')).stem[:80]
            result.append(load_wave_text(data.decode('utf-8-sig'),name))
    return result
