<div align="center">
  <p>
    <strong>🇹🇭 ภาษาไทย</strong> &nbsp;|&nbsp;
    <a href="README.en.md">🇺🇸 English</a>
  </p>

  <img src="app/app_logo.png" alt="DG-LAB TH Community Logo" width="120" />
  <h1>DG-LAB TH Community for Windows (v1.0)</h1>
  <p><strong>โปรแกรมเดสก์ท็อป Windows (Python 3.13 + PySide6) อิสระโดยชุมชนสำหรับควบคุม COYOTE 3.0 และอุปกรณ์เสริม</strong><br/>
  ทำงานออฟไลน์ 100% (ตัด Socket V4) • ธีมมืด OLED Black &amp; ทองไทย (20 ธีม) • สลับภาษา ไทย 🇹🇭 / English 🇺🇸 • WASAPI Loopback • หน้าต่างลอย • Portable EXE</p>

  <p>
    <a href="https://github.com/jeerasak-dit/DG-LAB-TH-Community-Windows/releases/latest">
      <img src="https://img.shields.io/badge/Download-Windows%20EXE%20v1.0-0d9488?style=for-the-badge&logo=windows&logoColor=white" alt="Download Windows EXE v1.0" />
    </a>
    <a href="https://github.com/jeerasak-dit/DG-LAB-TH-Community">
      <img src="https://img.shields.io/badge/Android-APK%20Version-15803d?style=for-the-badge&logo=android&logoColor=white" alt="Android Version" />
    </a>
    <a href="LICENSE">
      <img src="https://img.shields.io/badge/License-GPL%20v3.0-blue?style=for-the-badge" alt="GNU GPL v3.0" />
    </a>
    <img src="https://img.shields.io/badge/Windows-10%2F11%20x64-1e293b?style=for-the-badge&logo=windows&logoColor=2dd4bf" alt="Windows 10/11 x64" />
    <img src="https://img.shields.io/badge/Offline-100%25%20Direct%20BLE-15803d?style=for-the-badge" alt="100% Offline" />
  </p>

  <p>
    <a href="#-ฟีเจอร์หลักในเวอร์ชัน-10">ฟีเจอร์หลัก</a> •
    <a href="#-การดาวน์โหลดและใช้งาน-portable-exe">การติดตั้ง</a> •
    <a href="#-การรันและคอมไพล์จากซอร์สโค้ด">พัฒนาและทดสอบ</a> •
    <a href="DISCLAIMER.md">ข้อจำกัดความรับผิด</a> •
    <a href="PRIVACY.md">ความเป็นส่วนตัว</a> •
    <a href="CREDITS.md">เครดิต</a> •
    <a href="THIRD_PARTY_NOTICES.md">ไลบรารีภายนอก</a>
  </p>
</div>

> **ประกาศสถานะโครงการ (Unofficial Community Project):**  
> โปรแกรมนี้เป็นโครงการอิสระที่พัฒนาขึ้นสำหรับชุมชนผู้ใช้ COYOTE 3.0 บนระบบปฏิบัติการ Windows แจกจ่ายฟรีโดยไม่มีค่าใช้จ่าย ไม่มีการขายหรือเก็บค่าสมาชิก โครงการนี้ไม่มีความเกี่ยวข้องหรือได้รับการรับรองอย่างเป็นทางการจากผู้ผลิต DG-LAB หรือผู้ผลิตอุปกรณ์ใด ๆ  
> ชื่อผลิตภัณฑ์และเครื่องหมายการค้าของบุคคลที่สามทั้งหมดเป็นกรรมสิทธิ์ของเจ้าของสิทธิ์แต่ละราย — ดูรายละเอียดเพิ่มเติมใน [DISCLAIMER.md](DISCLAIMER.md)

---

## ✨ ฟีเจอร์หลักในเวอร์ชัน 1.0

- **ทำงานออฟไลน์ 100% (Direct Windows BLE):** ตัดระบบเซิร์ฟเวอร์ Socket V4 (`Bridge`) และไลบรารีเครือข่ายภายนอกออกทั้งหมด เชื่อมต่อตรงกับ COYOTE 3.0 ผ่าน WinRT Bluetooth (`bleak`) หรือใช้งานโหมดจำลอง (Demo)
- **ชุดพรีเซ็ต 24 คลื่นออกแบบใหม่ (Clean-room Community Presets):** ชุดคลื่นเริ่มต้นทั้ง 24 แบบตรงกับรุ่น Android v1.0 ออกแบบโครงสร้างและชื่อภาษาอังกฤษขึ้นใหม่ทั้งหมด พร้อมรองรับนำเข้าไฟล์ `.pulse`, `.json`, `.zip` และถอดรหัสภาพ QR คลื่นแบบออฟไลน์
- **20 ธีมสี & 2 ภาษา (ไทย 🇹🇭 / English 🇺🇸):** เพิ่มธีมใหม่ **มืดสนิท OLED / เขียวมิ้นต์ (`oled_teal`)**, **ทองไทย หมีโซ่ทอง (`thai_gold`)** และ **แดงชาด (`crimson_red`)** คู่กับธีมคลาสสิกและโหมดสว่างอีก 17 ชุด
- **ซิงก์เสียงระบบ Windows (WASAPI Loopback) & ไฟล์เสียง:** จับเสียงจากลำโพง/หูฟังผ่าน `PyAudioWPatch` หรือเล่นไฟล์เสียง (`WAV/FLAC/OGG`) แยกย่านเบส/กลาง/แหลม พร้อม Fail-Closed เมื่อเสียงเงียบหรือสะดุด
- **โหมดการเล่นครบถ้วน:** คลื่นพื้นฐาน, ลำดับเวลา (Sequence), **Funscript** (รองรับหลายแกน), โหมดเสียง, โหมดอัตโนมัติ (Auto-Play) และ **Axiom Offline** (8 แพตเทิร์นคณิตศาสตร์ในตัว)
- **รองรับอุปกรณ์เสริมครบชุด:** **Civet** (กราฟแรงดัน kPa เส้นแดง–น้ำเงิน + กฎอัตโนมัติ), **Love Spouse** (Windows GATT BLE + USB Phone Relay), **Opossum V1**, **PawPrint V1.1** และระบบ **กฎออฟไลน์**
- **หน้าต่างลอย (Floating Controls) & System Tray:** ปรับระดับ A/B, ดูเวลา, ปักหมุดบนสุด และกด **`■ หยุด · Esc`** ได้จากทุกหน้าต่าง
- **Portable EXE ไฟล์เดียว:** ไม่ต้องติดตั้ง Python หรือไลบรารีเพิ่มเติมบนเครื่องผู้ใช้

---

## 📥 การดาวน์โหลดและใช้งาน Portable EXE

1. ไปที่หน้า **[Releases ล่าสุด](https://github.com/jeerasak-dit/DG-LAB-TH-Community-Windows/releases/latest)** แล้วดาวน์โหลดไฟล์ **`DG-LAB-TH-Community-v1.0-Windows-Portable.exe`** *(รองรับ Windows 10 / 11 64-bit)*
2. ดับเบิลคลิกเพื่อเปิดใช้งานได้ทันที (หากขึ้นหน้าต่าง Windows SmartScreen สำหรับแอปที่ไม่ได้ซื้อใบรับรอง EV Code Signing ให้คลิก **More info → Run anyway**)
3. เปิด Bluetooth บน Windows แล้วเลือกโหมด **Bluetooth โดยตรงจาก Windows** เพื่อสแกนและเชื่อมต่ออุปกรณ์

---

## 🛠️ การรันและคอมไพล์จากซอร์สโค้ด

ใช้ **Windows 10/11 (x64)** และ **Python 3.13 (64-bit)**:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app\main.py
```

### รันชุดทดสอบ (Unit Tests) และสร้าง Portable EXE
```powershell
.venv\Scripts\python.exe -m pytest app -q
.venv\Scripts\python.exe -m PyInstaller --noconfirm DG-LAB-TH-Community-Windows.spec
```

ไฟล์ที่คอมไพล์แล้วจะอยู่ที่ `dist\DG-LAB-TH-Community-v1.0-Windows-Portable.exe`

---

## 🤖 การ Build และออก Release อัตโนมัติด้วย GitHub Actions

โปรเจกต์มาพร้อมเวิร์กโฟลว์ `.github/workflows/build-windows.yml` (`windows-latest` + Python 3.13 x64):
- **Push ปกติขึ้น `main`:** รัน `pytest app -q`, สร้างไฟล์ `.exe` ด้วย PyInstaller, ทดสอบ `--self-test` และอัปโหลดเป็น Artifact
- **สร้าง GitHub Release พร้อมแนบ `.exe` อัตโนมัติ:**
  1. ไปที่แท็บ **Actions → Build & Release DG-LAB TH Community Windows EXE → Run workflow** แล้วติ๊กถูก **`สร้าง GitHub Release พร้อมแนบไฟล์ EXE อัตโนมัติ`** หรือ
  2. ติด Tag เวอร์ชันแล้ว Push เช่น `git tag v1.0 && git push origin v1.0`

---

## 📚 เอกสารประกอบโครงการ (Project Documentation)

| เอกสาร | รายละเอียด |
| :--- | :--- |
| [LICENSE](LICENSE) | สัญญาอนุญาตซอร์สโค้ดหลัก (**GNU General Public License v3.0**) |
| [DISCLAIMER.md](DISCLAIMER.md) | สถานะโครงการอิสระ, เครื่องหมายการค้า, ความปลอดภัยด้านฮาร์ดแวร์ และข้อจำกัดความรับผิด |
| [PRIVACY.md](PRIVACY.md) | นโยบายความเป็นส่วนตัว, การทำงานแบบออฟไลน์ 100% และการเข้าถึงอุปกรณ์บน Windows |
| [CREDITS.md](CREDITS.md) | เครดิตผู้พัฒนาและแหล่งอ้างอิงเอกสารโปรโตคอล |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | รายชื่อไลบรารี Python/Qt ทั้งหมดพร้อมสัญญาอนุญาต |

---

## 📄 สัญญาอนุญาต (License)

ซอร์สโค้ดของโครงการนี้เผยแพร่ภายใต้สัญญาอนุญาต **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)**  
โปรแกรมนี้แจกจ่ายโดยหวังว่าจะเป็นประโยชน์ แต่ **ไม่มีการรับประกันใด ๆ (AS IS)** โปรดอ่าน [DISCLAIMER.md](DISCLAIMER.md) ก่อนใช้งานร่วมกับอุปกรณ์จริง
