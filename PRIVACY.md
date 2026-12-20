# Privacy Policy (นโยบายความเป็นส่วนตัวและการเข้าถึงระบบ Windows)

**อัปเดตล่าสุด:** เวอร์ชัน `1.0`  
**โปรแกรม:** `DG-LAB TH Community for Windows`

---

## 1. หลักการสำคัญ: ทำงานออฟไลน์ 100% (100% Offline-First)

- โปรแกรมเวอร์ชันสาธารณะนี้ได้ **ตัดระบบเชื่อมต่อเซิร์ฟเวอร์ Socket V4 (`Bridge`) และไลบรารี `websockets` ออกทั้งหมด**
- **ไม่มีการเชื่อมต่ออินเทอร์เน็ต** ไม่มีการเก็บข้อมูลส่วนบุคคล ไม่มีระบบบัญชีผู้ใช้ ไม่มีการส่งข้อมูล Telemetry / Analytics หรือรายงานข้อผิดพลาดไปยังเซิร์ฟเวอร์ภายนอก
- การถอดรหัสภาพ QR คลื่น (`app/wave_qr.py`) เป็นการอ่านสตริงข้อมูลคลื่นภายในเครื่องเท่านั้น โปรแกรม **ไม่เคยเปิดหรือดึงข้อมูลจาก URL ใด ๆ บนอินเทอร์เน็ต**

---

## 2. การเข้าถึงฮาร์ดแวร์และระบบปฏิบัติการ Windows

| ทรัพยากรระบบ | วัตถุประสงค์ในการใช้งาน | การจัดเก็บ / ส่งต่อข้อมูล |
| :--- | :--- | :--- |
| **Bluetooth Low Energy (WinRT BLE)** | สแกน เชื่อมต่อ และส่งคำสั่งควบคุม COYOTE 3.0, Civet, Love Spouse, Opossum และ PawPrint โดยตรงจาก Windows | เก็บเฉพาะ MAC Address ล่าสุดในเครื่องเพื่อปุ่มเชื่อมเครื่องล่าสุด |
| **เสียงระบบ (WASAPI Loopback) / อินพุตเสียง** | วิเคราะห์ความดังและย่านความถี่เสียงแบบเรียลไทม์สำหรับโหมดเสียง | ประมวลผลในหน่วยความจำชั่วคราว (RAM) เท่านั้น **ไม่บันทึกไฟล์เสียงและไม่ส่งออกนอกเครื่อง** |
| **Localhost / USB Phone Relay (เฉพาะเมื่อผู้ใช้กดเปิด)** | รองรับการส่งคำสั่ง Love Spouse ผ่านสาย USB ADB Loopback (`127.0.0.1`) ไปยังมือถือของผู้ใช้เอง | สื่อสารเฉพาะภายในเครื่อง (`127.0.0.1`) เท่านั้น |

---

## 3. ข้อมูลที่บันทึกไว้ในเครื่อง (Local Storage)

โปรแกรมบันทึกเฉพาะค่าตั้งค่าของผู้ใช้ไว้ภายในโฟลเดอร์เครื่องของผู้ใช้เอง ได้แก่:
- **คลังคลื่นที่สร้างเองและแท็ก:** บันทึกใน `%LOCALAPPDATA%\CommunityTools\DGLABTHCommunity\`
- **ค่าธีม ภาษา ตำแหน่งหน้าต่างลอย และ MAC ล่าสุด:** บันทึกผ่าน Qt `QSettings` ของเครื่องผู้ใช้

ผู้ใช้สามารถลบข้อมูลทั้งหมดได้ทุกเมื่อโดยลบโฟลเดอร์ข้างต้นและค่า Registry ภายใต้ `HKCU\Software\CommunityTools` / `HKCU\Software\LocalTools\CoyoteThaiAppearance`

---

### English Summary
**DG-LAB TH Community for Windows** operates **100% offline**. All Socket V4 / external relay code has been removed. No personal data, analytics, or audio recordings are collected or transmitted. Bluetooth and WASAPI Loopback audio are processed strictly on-device.
