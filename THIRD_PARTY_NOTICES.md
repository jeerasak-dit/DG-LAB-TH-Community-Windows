# Third-Party Notices & Open-Source Licenses

เอกสารนี้ระบุรายชื่อไลบรารีโอเพนซอร์ส เครื่องมือพัฒนา และเอกสารโปรโตคอลภายนอกที่นำมาใช้หรืออ้างอิงในโปรแกรม **DG-LAB TH Community for Windows (v1.0)**

---

## 1. Python & Desktop Libraries (`requirements.txt`)

โครงการเวอร์ชันสาธารณะนี้ได้ถอด `dglab-kit-python` และ `websockets` ออกทั้งหมดเพื่อให้ทำงานแบบออฟไลน์ 100% ไลบรารีที่ใช้งานจริงมีดังนี้:

| ไลบรารี | เวอร์ชัน | หน้าที่ในโปรแกรม | สัญญาอนุญาต |
| :--- | :--- | :--- | :--- |
| **PySide6 (Qt for Python)** | `6.12.0` | ส่วนติดต่อผู้ใช้ GUI, กราฟสด, หน้าต่างลอย และ System Tray | LGPL-3.0 / GPL-3.0 |
| **bleak** | `3.1.0` | สแกนและเชื่อมต่อ Bluetooth Low Energy (WinRT BLE) | MIT License |
| **PyAudioWPatch** | `0.2.12.9` | จับเสียงระบบ Windows (WASAPI Loopback) | MIT License |
| **NumPy** | `2.5.5` | วิเคราะห์ย่านความถี่และซองสัญญาณเสียง | BSD 3-Clause |
| **Pillow** | `13.0.0` | โหลดภาพไอคอนและภาพ QR คลื่นแบบออฟไลน์ | MIT-CMU / HPND |
| **qrcode** | `8.2` | สร้างภาพ QR สำหรับชุดทดสอบออฟไลน์ | BSD 3-Clause |
| **sounddevice** | `0.5.6` | รับเสียงอินพุตและสตรีมไฟล์เสียงผ่าน PortAudio | MIT License |
| **soundfile** | `0.14.0` | ถอดรหัสไฟล์เสียง (`WAV / FLAC / OGG`) ผ่าน libsndfile | BSD 3-Clause |
| **zxing-cpp** | `3.2.0` | อ่านและถอดรหัสภาพ QR คลื่น `.pulse` แบบออฟไลน์ | Apache License 2.0 |
| **PyInstaller** | `6.22.3` | แพ็กโปรแกรมเป็นไฟล์ Windows Portable `.exe` | GPL-2.0 with Bootloader Exception |
| **pytest** | `9.2.0` | ชุดทดสอบอัตโนมัติ (Unit Testing) | MIT License |

---

## 2. Protocol Specifications & Community Format References

- **DG-LAB Official Bluetooth Protocol:** อ้างอิงข้อกำหนด BLE GATT (`180C`, `150A`, `150B`, `1500`) และคำสั่งแพ็กเก็ต (`0xB0`, `0xBF`, `0xB1`) จาก [dungeonlab-open/dglab-bluetooth-protocol](https://github.com/dungeonlab-open/dglab-bluetooth-protocol) เพื่อความเข้ากันได้กับฮาร์ดแวร์สำหรับการใช้งานส่วนตัวและชุมชนแบบไม่แสวงหาผลกำไร
- **Funscript Standard (`.funscript` / T-Code):** รองรับการอ่านไฟล์ JSON มาตรฐานเปิดของชุมชน (`actions`, `L0–L2`, `R0–R2`) โดยเขียนโค้ดประมวลผลใน `app/funscript.py` ขึ้นเอง
- **Love Spouse BLE Protocol (MuSe-Protocol / Buttplug Community):** อ้างอิงเอกสารแพ็กเก็ต `wbMSE` และเทคนิค BLE Channel-37 Whitening สำหรับ Windows GATT จากเอกสารสาธารณะของชุมชนโอเพนซอร์ส (`buttplugio/docs.buttplug.io#2`, `MuSe-Protocol`)

---

## 3. Built-in Clean-Room Waveforms & Assets (v1.0)

- **ชุดพรีเซ็ต 24 คลื่นเริ่มต้น (`app/android_data.py`):** ออกแบบค่าพารามิเตอร์ โครงสร้างจุด และชื่อภาษาอังกฤษขึ้นใหม่ทั้งหมดสำหรับชุมชน (ตรงกับรุ่น Android v1.0) ไม่ได้นำชุดข้อมูลคลื่นจาก APK ทางการมาบรรจุไว้
- **โหมด Axiom (`app/axiom.py` & `app/axiom_data.py`):** ถอดชุดข้อมูลภายนอกออกทั้งหมด คงเหลือเฉพาะแพตเทิร์นคณิตศาสตร์พื้นฐาน 8 แบบที่คำนวณขึ้นเองในโค้ด
- **โลโก้และไอคอน (`app/app_logo.ico`, `app/app_logo.png`):** โลโก้หมีโซ่ทองลายไทยที่จัดทำขึ้นเฉพาะสำหรับโครงการ **DG-LAB TH Community**

---

## 4. License Compatibility Notice

ซอร์สโค้ดหลักของโครงการเผยแพร่ภายใต้ **GNU General Public License v3.0 (GPL-3.0)** ซึ่งเข้ากันได้กับไลบรารีทั้งหมดในตารางข้างต้น หากเจ้าของสิทธิ์รายใดพบเนื้อหาที่ต้องการให้เพิ่มเครดิต แก้ไข หรือถอดถอน โปรดแจ้งผ่าน [GitHub Issues](https://github.com/jeerasak-dit/DG-LAB-TH-Community-Windows/issues)
