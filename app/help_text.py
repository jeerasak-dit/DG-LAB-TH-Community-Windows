"""Contextual help for every navigation category and its main tabs."""

HELP = {
    (0,0): (
        'เชื่อมอุปกรณ์',
        'เลือก Bluetooth เพื่อค้นหา COYOTE โดยตรง หรือเลือกผ่านมือถือแล้วสแกน QR และเลือกอุปกรณ์ในรายการ ลองโหมดทดลองเพื่อดูผลโดยไม่ส่งออกอุปกรณ์ ปุ่มเชื่อมเครื่องล่าสุดจำเครื่องที่เชื่อมสำเร็จแล้ว หากเปลี่ยนอุปกรณ์ COYOTE แอปจะยุติเซสชันเดิม',
        'Connect a device',
        'Choose direct Bluetooth to scan for COYOTE, or connect through the mobile app by scanning the QR and selecting a device. Demo runs without hardware. Connect Last uses the last successful connection. Changing the COYOTE device ends the current session.',
    ),
    (0,1): (
        'Civet',
        'เชื่อม Civet แล้วเริ่มรายงานแรงดัน เลือก Civet จริงหรือทดลอง แล้วตั้งเส้นแดงสำหรับเข้าช่วงพักและเส้นน้ำเงินสำหรับกลับมาเล่น ตั้งค่าช่องและคลื่นตามช่วงได้ระหว่างเล่น ใช้ประหยัดพลังงานเพื่ออ่านและบันทึกค่าลงตัวเครื่อง',
        'Civet',
        'Connect Civet and start pressure streaming. Select live or simulated pressure. The red line starts cooldown and the blue line allows recovery. Edit channels and phase waveforms during playback. Use Power Saving to read or write device settings.',
    ),
    (0,2): (
        'ฮาร์ดแวร์ COYOTE',
        'เลือกการตอบสนองหรือข้อจำกัดล้อ แล้วกดส่งค่าเมื่อเชื่อม Bluetooth โดยตรง แอปจะลดระดับ A/B เป็นศูนย์ชั่วคราวก่อนส่งค่าและไต่กลับตามเวลาที่ตั้งไว้',
        'COYOTE hardware',
        'Select the response profile or wheel limit and apply it over direct Bluetooth. The app temporarily drops A/B to zero before writing the hardware settings and then ramps back up.',
    ),
    (0,3): (
        'ช่อง C · Love Spouse',
        'เลือกรหัสเครื่องแล้วลองโหมดจำลอง หรือเลือก Windows BLE และทดสอบสั่นกับ STOP หนึ่งเครื่องก่อนยืนยัน เลือกเล่น C เดี่ยว หรือเปิดเริ่มพร้อม A/B เพื่อใช้เวลาร่วมกัน เลือกรูปแบบมาตรฐาน 1–9 หรือแมปความแรงเอง คำสั่งใช้ตระกูลเดียวกันทั้งสามรหัส',
        'Channel C · Love Spouse',
        'Select a model and use simulation, or test vibration and STOP through Windows BLE with one powered unit before confirming. Play C alone or enable linked start with A/B. Select presets 1–9 or customize intensity mapping. All three codes share a broadcast family.',
    ),
    (0,4): (
        'สถานะช่อง C',
        'ดูสถานะเล่น หน่วงเวลา Mute คำสั่งล่าสุด และเวลาของเซสชัน อ่านสถานะวิทยุและความสามารถของอะแดปเตอร์ได้จาก Windows ผล STARTED หรือ OK มาจากตัวส่ง ส่วนการยืนยันว่าเครื่องสั่นและหยุดจริงมาจากผู้ใช้ แบตเตอรี่ RSSI เฟิร์มแวร์ และรหัสตัวเครื่องไม่มีในโหมดส่งทางเดียว',
        'Channel C Status',
        'See playback, start delay, mute, the last command, and session timing. Read radio state and adapter capabilities from Windows. STARTED or OK comes from the transmitter. Physical vibration and stop are verified by the user. Battery, RSSI, firmware, and device ID are unavailable in one-way broadcast mode.',
    ),
    (0,5): (
        'Opossum V1',
        'ค้นหาและเชื่อม Opossum ตั้งระดับและพัลส์ A/B แล้วเลือกปรับเอง ตาม COYOTE ตามแรงดัน Civet หรือตามเหตุการณ์ PawPrint สามารถเปิดกติกาพักเพิ่มเติมจากแท็บ PawPrint ได้',
        'Opossum V1',
        'Scan and connect to Opossum. Set A/B levels and pulse strengths, then choose manual control or follow COYOTE, Civet pressure, or PawPrint events. The PawPrint tab can add a pause rule.',
    ),
    (0,6): (
        'PawPrint V1.1',
        'เชื่อม PawPrint แล้วเลือกโหมดและส่งค่าทริกเกอร์ เปิดรายงาน D0 หากต้องการดูข้อมูลเซ็นเซอร์สด ตั้งไฟและตรวจมุมได้ในแท็บข้อมูล กติกา Windows ใช้พักหรือหยุด COYOTE และ Opossum โดยเพิ่มเงื่อนไขแรงดัน Civet ได้',
        'PawPrint V1.1',
        'Connect PawPrint, select a mode and apply its trigger settings. Enable D0 for live readings. The Readings tab can configure lights and detect angle ranges. Windows rules can pause or stop COYOTE and Opossum with an optional Civet pressure condition.',
    ),
    (1,0): (
        'เล่นและปรับระดับ',
        'ตั้งเป้าหมายและเพดานแยก A/B แล้วเลือกโหมด เล่นหรือเปลี่ยนโหมดจากดรอปดาวน์ได้ ขณะสลับโหมดแอปส่งระดับศูนย์แล้วไต่กลับ เวลาเซสชันยังเดินต่อ ตัวเลือก s/ms เปลี่ยนหน่วยแสดงผล เวลาเพิ่ม 1 ระดับ เช่น 0.5 s เท่ากับ 500 ms ปุ่ม Esc หยุดทั้งหมด',
        'Playback and intensity',
        'Set separate A/B targets and limits, then choose a mode. The dropdown can switch modes during playback. Output briefly drops to zero before ramping up, while the session clock continues. Select s or ms for timing. A ramp step of 0.5 s equals 500 ms. Press Esc to stop all output.',
    ),
    (1,1): (
        'จัดลำดับ',
        'เลือกช่องและคลื่น ตั้งเวลาช่วงและช่วงความแรง แล้วเพิ่มลงรายการ เลือกแถวเพื่อแก้ ย้าย หรือลบ เมื่อโหมดลำดับกำลังเล่น การแก้จะใช้กับตำแหน่งเวลาปัจจุบัน ส่งออก JSON เพื่อเปิดใน Windows หรือ ZIP เพื่อย้ายคลื่นไป Android',
        'Sequence',
        'Choose a channel and waveform, set the segment duration and level range, then add it. Select a row to edit, move, or remove it. Live edits use the current playback position. Export JSON for Windows or ZIP to transfer the waveforms to Android.',
    ),
    (1,2): (
        'โปรไฟล์ Auto',
        'เลือกโปรไฟล์จากแท็บนี้หรือดรอปดาวน์ ตั้งสัดส่วนต่ำสุดและสูงสุดเทียบกับเป้าหมาย A/B และปรับความเร็วโปรไฟล์ได้ เวลาเพิ่มระดับและเวลาหยุดอัตโนมัติปรับที่แท็บควบคุมได้แม้กำลังเล่น',
        'Auto profiles',
        'Pick a preset here or in the playback dropdown. Set its minimum and maximum percentages relative to the A/B targets, and adjust the pattern speed. Ramp step time and auto-stop remain editable in Controls during playback.',
    ),
    (2,0): (
        'คลังคลื่น',
        'เลือกคลื่นเพื่อดูกราฟและแท็ก ใช้ปุ่ม A/B เพื่อส่งคลื่นไปยังช่องที่ต้องการ นำเข้าคลื่นจากไฟล์หรือ QR และส่งออก JSON สำหรับ Windows หรือ .pulse สำหรับ Android',
        'Wave library',
        'Select a waveform to see its graph and tags. Use A/B to assign it to a channel. Import files or QR codes. Export JSON for Windows or .pulse for Android.',
    ),
    (2,1): (
        'สร้างและแก้คลื่น',
        'ตั้งรูปทรง คาบ และระดับพัลส์ หรือเปิดสำเนาแบบ Android เพื่อปรับช่วงและลากจุดบนกราฟ เปลี่ยนหน่วยคาบด้วย s/ms แล้วบันทึกเข้าคลัง เมื่อต้องการใช้คลื่นที่แก้ ให้เลือกคลื่นนั้นกับช่อง A/B',
        'Wave editor',
        'Set the shape, period, and pulse level, or edit an Android-format copy with sections and draggable graph points. Use s/ms to change the displayed time unit. Save to the library, then assign the edited waveform to A/B.',
    ),
    (3,0): (
        'Funscript',
        'เปิดไฟล์ Funscript แล้วเลือกใช้โหมดนี้ ตั้งตัวคูณความแรง การแยกช่อง ความถี่ ความเร็ว และการชดเชยเวลาได้ระหว่างเล่น การแก้ค่าจะใช้กับตำแหน่งปัจจุบัน ถ้าเปิดไฟล์ใหม่จะเริ่มจากตำแหน่งเริ่มที่กำหนด',
        'Funscript',
        'Open a Funscript and select the mode. Edit scale, A/B pan, frequency, speed, and timing during playback. Changes affect the current playback position. Opening a different file starts from its configured start point.',
    ),
    (4,0): (
        'เล่นตามเสียง',
        'เลือกไมโครโฟน ไฟล์ หรือ Windows Loopback ที่หน้านี้ แล้วกดใช้โหมดเสียงหรือเลือกเล่นตามเสียงในดรอปดาวน์ ปรับการแมป A/B ได้ระหว่างเล่น การเลือกแหล่งใหม่จะเริ่มแหล่งใหม่จากศูนย์',
        'Audio playback',
        'Select a microphone, file, or Windows Loopback, then choose Audio playback here or in the mode dropdown. A/B mappings can be edited live. Changing the audio source starts the new source at zero output.',
    ),
    (5,0): (
        'ตั้งค่า A/B',
        'เลือกช่องและหมวดย่อยเพื่อกำหนดเพดานในโปรไฟล์ การอุ่นพัลส์ การเพิ่มระดับอัตโนมัติ คลื่นแทน และเวลาเล่น/พัก ระบบนำค่าที่ตรวจสอบแล้วไปใช้ระหว่างเล่น เป้าหมายและขีดจำกัด Windows ในหน้าเล่นยังมีผล',
        'A/B processing',
        'Pick a channel and a settings tab to adjust profile limits, warm-up, automatic changes, replacement waves, and timers. Valid edits apply live. Playback targets and Windows channel limits still apply.',
    ),
    (6,0): (
        'บันทึกและวินิจฉัย',
        'ดูเหตุการณ์การเชื่อมต่อและข้อผิดพลาด เลือกแสดงเหตุการณ์ BLE เพื่อดูแพ็กเก็ตส่ง–รับของ COYOTE ที่เชื่อม Bluetooth โดยตรง ส่งออกบันทึกที่กำลังแสดงเป็นไฟล์ข้อความได้',
        'Logs and diagnostics',
        'Review connection events and errors. Select BLE events to see sent and received packets for a direct COYOTE Bluetooth connection. Export the current log view as text.',
    ),
}
