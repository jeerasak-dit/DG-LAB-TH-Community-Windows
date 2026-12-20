"""Offline QR import. URLs are parsed as data and are never fetched."""
import base64,zlib
from android_wave import load_wave_text

LIMIT=200_000

def parse_qr(text,name='คลื่นจาก QR'):
    text=text.strip()
    if len(text)>LIMIT:raise ValueError('ข้อมูล QR ใหญ่เกินกำหนด')
    if '#DGLAB-PULSE#' in text:
        prefix,encoded=text.split('#DGLAB-PULSE#',1)
        if prefix not in ('https://dungeon-lab.cn','https://www.dungeon-lab.com/app-download.php'):raise ValueError('ลิงก์ QR ไม่ใช่รูปแบบที่รองรับ')
        try:packed=bytes.fromhex(encoded.removeprefix('0x'))
        except ValueError:raise ValueError('ข้อมูลบีบอัดใน QR ไม่ถูกต้อง')
        decoded=None
        for window in (47,-15):
            try:
                obj=zlib.decompressobj(window);payload=obj.decompress(packed,LIMIT+1)
                if len(payload)>LIMIT or obj.unconsumed_tail:raise ValueError('ข้อมูล QR หลังขยายใหญ่เกินกำหนด')
                if not obj.eof or obj.unused_data:continue
                decoded=base64.b64decode(payload,validate=True).decode('utf-8');break
            except (zlib.error,UnicodeError):continue
        if decoded is None:raise ValueError('ถอดข้อมูล QR แบบ Android ไม่สำเร็จ')
        text=decoded
    elif text.startswith('https://') or text.startswith('http://'):
        raise ValueError('QR นี้ไม่ใช่ข้อมูลคลื่นที่รองรับ (ไม่เปิดลิงก์หรือห้องรีโมต)')
    try:return load_wave_text(text,name)
    except Exception as e:raise ValueError('QR อ่านได้ แต่ข้อมูลไม่ใช่คลื่น COYOTE .pulse หรือ JSON ที่รองรับ: '+str(e)) from e

def read_image(filename):
    from PIL import Image
    import zxingcpp
    with Image.open(filename) as img:
        if img.width*img.height>20_000_000:raise ValueError('รูป QR ใหญ่เกิน 20 ล้านพิกเซล')
        results=zxingcpp.read_barcodes(img.convert('RGB'),formats=zxingcpp.BarcodeFormat.QRCode)
    if not results:raise ValueError('ไม่พบ QR ในภาพ ลองใช้ภาพที่ชัดและมีขอบสีขาวครบ')
    if len(results)!=1:raise ValueError('พบหลาย QR กรุณาตัดภาพให้เหลือ QR คลื่นเดียว')
    return parse_qr(results[0].text)
