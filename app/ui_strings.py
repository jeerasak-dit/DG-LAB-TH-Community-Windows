"""English UI strings. Wave names and diagnostic payloads retain their source text."""
import re

_ROWS = """
ทั้งหมด|All
ใช้ช่อง B|Use channel B
พื้นฐาน|Basic
เลือกแล้ว|Selected
Stimulation ต่ำสุด|Stimulation min
สูงสุด|max
เฉพาะ A|A only
A+B เหมือนกัน|A+B same
A/B สลับรอบ|A/B alternate
A+B ต่างคลื่น|A+B different
กำหนดเอง|Custom
เล่นไม่เกิน|Active max
พักไม่เกิน|Rest max
เลือกทั้งหมด|Select all
ล้างการเลือก|Clear all
ใช้โหมด Axiom|Use Axiom
ตั้งเป้าหมาย A/B → ใช้โหมด Axiom → เริ่มเล่น|Set A/B targets → Use Axiom → Start
การเปลี่ยนคลื่นมีผลรอบถัดไป • STOP / Mute / ขีดจำกัด Windows ยังทำงาน|Changes apply next round · STOP / Mute / Windows limits remain active

ดูคำอธิบายรายจุด|Inspect Help
เปิดแล้วคลิกชื่อปุ่มหรือแท็บเพื่ออ่านคำอธิบาย|Turn on, then click any button or tab name for help
คลิกชื่อเพื่อดูคำอธิบาย|Click the name for help
เล่นตามเสียง|Audio Playback
ใช้โหมดเสียง|Use Audio Playback
เวลาเพิ่ม 1 ระดับ|Time per Level
ต่อระดับ|Per Level
ตั้งค่าโปรไฟล์ Auto|Auto Profile Settings
โปรไฟล์ Auto|Auto Profiles
สัดส่วนต่ำสุด|Minimum Target Share
สัดส่วนสูงสุด|Maximum Target Share
ความเร็วโปรไฟล์|Profile Speed
คืนค่าโปรไฟล์นี้|Reset This Profile
คาบเมื่อเสียงเบา|Quiet Audio Period
คาบเมื่อเสียงดัง|Loud Audio Period
เวลาลดระดับ|Release Time
หน้าต่างเฉลี่ย|Averaging Window
ชดเชยเวลา|Timing Offset
เริ่มที่|Start Position
เชื่อม Civet เครื่องล่าสุด|Connect Last Civet
คืนค่าเริ่มต้น Civet|Restore Civet Defaults
คลื่นตามช่วง|Phase Waveforms
ประหยัดพลังงาน|Power Saving
ความสว่างหน้าจอ|Display Brightness
รอก่อนหรี่หน้าจอ (วินาที) · 255 = ปิด|Standby Delay (s) · 255 = Off
ปิดเครื่องอัตโนมัติ (นาที) · 255 = ปิด|Auto Power Off (min) · 255 = Off
ความสว่างเมื่อพักหน้าจอ|Standby Brightness
อ่านค่าจาก Civet|Read from Civet
บันทึกลง Civet|Save to Civet
ยืนยันค่าประหยัดพลังงานจาก Civet แล้ว|Power saving settings read back from Civet
ใช้คลื่นจากหน้าเล่น|Use Playback Waveform
ขอบบนสุ่มจำนวนรอบ · 0 = คงที่|Random Count Upper Bound · 0 = Fixed
ชดเชยแรงดันรั่ว · 0 = ปิด|Leak Compensation · 0 = Off
ช่วงสุดท้าย|Final Phase
ตามระบบ|System
มืด|Dark
สว่าง|Light
ถ่านดำ / ชมพู|Charcoal / Pink
น้ำเงินทะเล / ครีม|Deep Sea / Cream
ม่วง / เขียวชา|Vine Purple / Tea Green
ขาวนวล / คามีเลีย|Off-white / Camellia
น้ำเงินเข้ม / ฟ้าใส|Dark Blue / Clear Blue
น้ำเงินไคลน์ / เหลือง|Klein Blue / Yellow
เขียวมาร์ส / กุหลาบ|Mars Green / Rose
ส้ม / กรมท่า|Orange / Navy
ฟ้าทิฟฟานี / ครีมชีส|Tiffany Blue / Cheese
แดงจีน / เหลือง|Chinese Red / Yellow
น้ำตาลแวนไดก์ / กากี|Vandyke Brown / Khaki
น้ำเงินปรัสเซีย / เทาหมอก|Prussian Blue / Fog
น้ำเงินเที่ยงคืน|Midnight Blue
เขียวป่า|Forest Green
คลาสสิก|Classic
แผงลอย|Floating Controls
แผงควบคุมลอย|Floating Controls
ปักหมุด|Pin
■ หยุด · Esc|■ Stop · Esc
แสดงแผงลอยเหนือหน้าต่างอื่น|Keep the floating controls above other windows
แสดงหน้าต่างหลัก|Show Main Window
ออกจากโปรแกรม|Quit
โปรแกรมยังอยู่ใน System Tray ใช้เมนูที่ไอคอนเพื่อเปิด หยุด หรือออก|DG-LAB is still in the system tray. Use its menu to reopen, stop playback, or quit.
อุปกรณ์|Devices
เล่น|Playback
คลื่น|Wave
ลำดับ|Sequence
เสียง|Audio
ตั้งค่า A/B|A/B Settings
บันทึก|Logs
ฮาร์ดแวร์|Hardware
คลังคลื่น|Wave Library
สร้าง / แก้คลื่น|Wave Editor
COYOTE / ควบคุมในแบบคุณ|COYOTE Control
ยังไม่ได้เชื่อมต่อ|Disconnected
แบตเตอรี่ —|Battery —
เลือกวิธีเชื่อมต่อ หรือทดลองโดยไม่ใช้อุปกรณ์|Choose a connection or try Demo mode
■  หยุดทั้งหมด   Esc|■  Stop All   Esc
▶  เริ่มเล่นจากศูนย์|▶  Start from Zero
อุปกรณ์เสริม Bluetooth|Bluetooth Accessories
ยังไม่ได้เชื่อม Civet|Civet disconnected
แรงดัน — kPa|Pressure — kPa
หยุด|Stopped
กำลังเล่น|Playing
พัก|Paused
เริ่มต้นที่การเชื่อมต่อ|Connect a Device
วิธีเชื่อมต่อ|Connection method
โหมด|Mode
ค้นหา COYOTE 3.0|Find COYOTE 3.0
เซิร์ฟเวอร์ V4|V4 Server
เชื่อมต่อ|Connect
ตัดการเชื่อมต่อ|Disconnect
จับคู่ผ่านมือถือ|Pair with Android
QR จะแสดงเมื่อเชื่อมต่อเซิร์ฟเวอร์แล้ว|QR appears after connecting to the server
ยังไม่ได้เชื่อมต่อเซิร์ฟเวอร์|Server disconnected
ใช้อุปกรณ์นี้|Use This Device
ตัวเลือกฮาร์ดแวร์ COYOTE 3.0|COYOTE 3.0 Hardware
ค่าที่ต้องการเปลี่ยน|Settings to Apply
การตอบสนอง|Response profile
การหมุนล้อ (เวอร์ชัน ≥ 10)|Wheel limit (version ≥ 10)
ค่าข้อจำกัดตาม Android|Wheel limit value
ส่งค่าที่เลือกไปยังเครื่อง|Apply to Device
แผงควบคุม|Control Panel
เวลาและการเพิ่มระดับ|Timer and Ramp
หยุดอัตโนมัติหลัง|Auto-stop after
ความเร็วเพิ่มระดับ|Ramp rate
การเล่น|Playback mode
กราฟการเล่น|Playback Graph
เวลาและช่วง A/B|Timer and A/B Ranges
สมดุลพัลส์ • ใช้ได้เฉพาะ Bluetooth โดยตรง|Pulse Balance • Direct Bluetooth
สมดุลความถี่ A|Frequency balance A
สมดุลความถี่ B|Frequency balance B
สมดุลความกว้างพัลส์ A|Pulse-width balance A
สมดุลความกว้างพัลส์ B|Pulse-width balance B
สร้างและแก้ไขคลื่น|Create and Edit Waves
แบบ Android / แก้ไขสำเร็จรูป|Android Editor
สร้างพื้นฐาน|Basic Generator
พารามิเตอร์|Parameters
ลำดับการเล่นแยก A/B|Independent A/B Sequences
แก้ลำดับของ|Edit channel
คลื่นของช่วง|Segment wave
เวลาช่วง|Segment duration
ช่วงนี้|this segment
ตั้งค่าช่องแบบ Android|Android-style Channel Settings
สถานะและขอบเขตรุ่นนี้|Session Log
ทุกแท็ก|All Tags
ไม่มีแท็ก|Untagged
นำเข้าคลื่น|Import Wave
โหลดลำดับ|Load Sequence
ตรวจสอบการทำงาน|Check Status
บันทึกสถานะ|Status Log
ปิด|Off
Civet จริง|Live Civet
ทดลองแรงดันจำลอง|Simulated Pressure
กฎ Civet|Civet rule
เส้นพัก|Pause threshold
เส้นกลับมาเล่น|Resume threshold
พักอย่างน้อย|Minimum pause
แรงดันจำลอง|Simulated pressure
สถานะกฎ|Rule state
ค้นหา Civet|Find Civet
เริ่มรายงานแรงดัน|Start Pressure Feed
หยุดรายงาน|Stop Pressure Feed
ตั้งแรงดันเป็นศูนย์|Zero Pressure
จอปกติ|Normal Display
กลับจอ|Flip Display
รูปคลื่น|Waveform
สเปกตรัม|Spectrum
ทดลองหน้าจอ — ไม่เชื่อมต่ออุปกรณ์|Demo — no device
Bluetooth โดยตรงจาก Windows|Direct Windows Bluetooth
ผ่านแอป DG-LAB บน Android (V4)|DG-LAB Android Bridge (V4)
คัดลอกลิงก์จับคู่|Copy Pairing Link
ไม่เปลี่ยนโปรไฟล์|Keep Current Profile
มาตรฐาน|Standard
นุ่มนวล|Soft
ไม่เปลี่ยนข้อจำกัดล้อ|Keep Current Wheel Limit
เปิดข้อจำกัดล้อ|Enable Wheel Limit
ปิดข้อจำกัดล้อ|Disable Wheel Limit
ค่าที่อุปกรณ์ยืนยัน: —|Device confirmed: —
เล่นคลื่นที่เลือก วนจนหมดเวลา|Loop selected waves
เล่นตามลำดับ วนจนหมดเวลา|Loop A/B sequences
แสดง / ซ่อนสมดุลพัลส์ขั้นสูง|Show / Hide Pulse Balance
จัดแท็กคลื่นที่เลือก|Edit Tags
ใช้กับ A|Assign to A
ใช้กับ B|Assign to B
นำเข้า .pulse / ZIP / JSON|Import .pulse / ZIP / JSON
ส่งออก JSON|Export JSON
นำเข้า QR จากภาพ|Import QR Image
นำเข้า QR จากข้อความที่คัดลอก|Import QR from Clipboard
แก้ไขเป็นสำเนาแบบ Android|Edit a Copy
ส่งออก .pulse|Export .pulse
คงที่|Constant
ขึ้นลงนุ่มนวล|Smooth Rise and Fall
ไล่ระดับ|Ramp
จังหวะสั้น|Short Beat
ชื่อ|Name
รูปแบบ|Pattern
คาบพัลส์|Pulse period
ระดับพัลส์|Pulse level
ระยะเวลาหนึ่งรอบ|Loop duration
ดูตัวอย่าง|Preview
บันทึกลงคลัง|Save to Library
ค้างสูงสุด|Hold at Maximum
ค่อย ๆ ลงแล้ววน|Ramp Down and Repeat
กลับต่ำสุดทันทีแล้ววน|Reset to Minimum and Repeat
เปิด|Enable
ต่ำ|Min
สูง|Max
ต่อวินาที|per sec
เมื่อถึงสูงสุด|At maximum
ช่อง A|Channel A
ช่อง B|Channel B
วินาที|Seconds
ช่วงความแรง|Intensity range
เพิ่มช่วง|Add Segment
แทนที่ช่วง|Replace Segment
ลบช่วง|Remove Segment
ขึ้น|Up
ลง|Down
ชุด Android|Android Bundle
นำเข้า JSON|Import JSON
ส่งออกบันทึกข้อความ|Export Log
ไม่มีคลื่นตรงตัวกรอง|No waves match this filter
ตามเป้าหมาย|Follow Target
ระดับเป้าหมาย|Target level
ขีดจำกัด Windows|Windows limit
คลื่นที่ใช้|Selected wave
จอการเล่น|Output Display
พร้อมตั้งค่า|Ready
โหลดชุดตั้งค่า|Load Session
บันทึกชุดตั้งค่า|Save Session
ตั้งคำสั่งลัด|Keyboard Shortcuts
การเชื่อมต่อมีปัญหา|Connection Problem
โหมดทดลอง • ไม่มีอุปกรณ์|Demo • No device
ผ่านมือถือ • V4|Android Bridge • V4
หยุดแล้ว|Stopped
ค่าฮาร์ดแวร์: ตรวจบน Android|See Android for device level
ขีดจำกัดและการสะสม|Limits and Accumulation
อุ่นและลดระดับพัลส์|Warm-up and Cooldown
เพิ่มระดับและคืนค่า|Increase and Restore
เปลี่ยนระดับชั่วคราว|Temporary Variation
เวลาของช่องนี้|Channel Timing
ชื่อคลื่น|Wave name
เปิดใช้ช่วงนี้|Enable this segment
รูปแบบคาบ|Period mode
เวลาช่วงที่ขอ|Requested duration
จุดคลื่น|Wave Points
ตัวอย่าง|Preview
บันทึกสำเนาลงคลัง|Save Copy to Library
ไม่ใช้คลื่นแทน|No override wave
บันทึกโปรไฟล์|Export Profile
โหลดโปรไฟล์|Import Profile
โหลดสำเร็จรูปเพื่อแก้ไข|Load Preset
คลื่นใหม่|New Wave
ความเร็ว|Speed
พักท้ายคลื่น|End pause
+ ช่วง|+ Segment
ไล่ตลอดช่วง|Sweep Across Segment
ไล่ภายในรอบจุด|Sweep Within Pattern
ไล่ระหว่างรอบจุด|Sweep Between Patterns
ถึง|to
ระดับพัลส์ 0–100|Pulse level 0–100
จุดยึด|Anchor
+ จุด|+ Point
ลบจุดที่เลือก|Remove Point
ไล่ค่าระหว่างจุดยึด|Interpolate Anchors
ยึดค่าจุดนี้|Anchor this point
ระดับสบาย|Comfort level
สูงสุดของโปรไฟล์|Profile maximum
สะสมเต็มใน|Time to full accumulation
ลดสะสมหมดใน|Time to clear accumulation
รอก่อนลดสะสม|Delay before clearing
จำกัดที่ระดับสบายต่ออีก|Hold comfort limit for
ปรับขีดจำกัดอัตโนมัติ|Adaptive limit
เพิ่มขีดจำกัดได้รวม|Max limit increase
ปรับส่วนใด|Adjust scope
เพิ่ม 1 หลังมีเอาต์พุต|Add 1 after output for
คืน 1 หลังไม่มีเอาต์พุต|Restore 1 after silence for
อุ่นพัลส์แบบ Android|Android-style warm-up
อุ่นเต็มที่ระดับช่องต่ำ|Warm-up at low level
อุ่นเต็มที่ระดับช่อง 200|Warm-up at level 200
ลดสเกลเมื่อไม่มีเอาต์พุต|Cool down when silent
รอก่อนลดสเกล|Cooldown delay
ลดหมดที่ระดับช่อง 200|Cooldown at level 200
ลดหมดที่ระดับช่องต่ำ|Cooldown at low level
เพิ่มระดับอัตโนมัติ|Auto-increase
เพิ่มได้รวมไม่เกิน|Max total increase
ช่วงเวลาต่ำสุด|Minimum interval
ช่วงเวลาสูงสุด|Maximum interval
สุ่มช่วงเวลา|Random interval
คืนส่วนที่เพิ่มเมื่อเงียบ|Restore when silent
คืน 1 ทุก|Restore 1 every
เปิดเปลี่ยนระดับชั่วคราว|Enable temporary variation
เพิ่มอย่างน้อย|Minimum increase
เพิ่มมากสุด|Maximum increase
รออย่างน้อย|Minimum wait
รอมากสุด|Maximum wait
สุ่มเวลารอ|Random wait
นานอย่างน้อย|Minimum duration
นานมากสุด|Maximum duration
สุ่มระยะเวลา|Random duration
เส้นจังหวะ 0–100 คั่นด้วย ,|Rhythm curve 0–100, comma-separated
หน่วงเริ่ม|Start delay
หน่วงนาน|Delay duration
หยุดช่องตามเวลา|Timed channel stop
หยุดหลังเริ่มจริง|Stop after active playback
เล่นสลับพัก|Intermittent playback
เล่นอย่างน้อย|Minimum active time
เล่นมากสุด|Maximum active time
สุ่มเวลาเล่น|Random active time
พักมากสุด|Maximum rest
สุ่มเวลาพัก|Random rest
คืนค่าเริ่มต้น Android A/B|Reset Android Defaults
คลื่นแทน|Override Wave
แบบง่าย|Simple
แบบละเอียด|Advanced
สูงสุด|Maximum
เสียงสด / ไฟล์เสียง → คลื่น A/B|Live / File Audio → A/B Waves
แหล่งเสียง|Audio source
อุปกรณ์รับเสียง|Input device
ค้นหาไมโครโฟน / Line-in|Find Microphones / Line-in
เลือก WAV / FLAC / OGG / MP3|Choose WAV / FLAC / OGG / MP3
ไฟล์เสียง|Audio file
ยังไม่ได้เลือกไฟล์|No file selected
เปิดเสียงไฟล์ออกลำโพงขณะเล่น|Play file through speakers
ช่องเสียง|Audio channel
ช่วงเสียง|Frequency band
ปรับตามเสียง|Map audio to
ความไว|Sensitivity
ตัดเสียงต่ำกว่า (0–1)|Noise gate (0–1)
เวลาลดระดับ (วินาที)|Release (seconds)
คาบเมื่อเสียงเบา (ms)|Quiet period (ms)
คาบเมื่อเสียงดัง (ms)|Loud period (ms)
ระดับเสียงที่แมป|Mapped audio level
รวมพลังงาน L/R|Combined L/R energy
ซ้าย|Left
ขวา|Right
ทุกย่าน|All frequencies
ระดับพัลส์ + คาบ|Pulse level + period
คาบ (เงียบตัดพัลส์)|Period (silence gates pulses)
อุปกรณ์รับเสียงเริ่มต้น|Default input device
ปิด — เล่นคลื่นตามปกติ|Off — play waves normally
เสียงสดจากอุปกรณ์รับเสียง|Live input
เพิ่ม|Add
ยกเลิก|Cancel
จัดแท็กคลื่น|Edit Wave Tags
ติ๊กเลือกได้หลายแท็ก หรือพิมพ์แท็กใหม่|Select multiple tags or type a new one
"""

EN = dict(row.split('|',1) for row in _ROWS.strip().splitlines() if row.strip())
EN.update({
    'ควบคุม':'Controls','เปิดช่อง':'Enable channel','ใช้ลำดับนี้':'Use This Sequence',
    'ยกเลิก Mute A+B':'Unmute A+B',
    'เปิด Funscript…':'Open Funscript…','ยังไม่ได้เลือก Funscript':'No Funscript selected',
    'ใช้โหมด Funscript':'Use Funscript Mode','เล่น Funscript':'Play Funscript',
    'การเคลื่อนไหวและระดับ':'Motion and level','ความถี่และเวลา':'Frequency and timing',
    'ตัวคูณความแรง':'Intensity scaling','ความโค้งการเคลื่อนไหว':'Motion profile',
    'แยก A/B ตามตำแหน่ง':'A/B positional effect','หน้าต่างเฉลี่ย (วินาที)':'Smoothing window (s)',
    'ขยายช่วงของแกน':'Normalize axes','ความถี่ต่ำ (Hz)':'Minimum frequency (Hz)',
    'ความถี่สูง (Hz)':'Maximum frequency (Hz)','สัดส่วนความเร็วต่อความถี่':'Frequency energy proportion',
    'ผลของทิศทางต่อความถี่':'Directional frequency shift','กลับทิศผลความถี่':'Flip directional shift',
    'ความเร็วเล่น (×)':'Playback speed (×)','ชดเชยเวลา (วินาที)':'Timing offset (s)',
    'เริ่มที่ (วินาที)':'Start at (s)',
    'รองรับไฟล์แกนเดียวและหลายแกนในไฟล์เดียว • ตั้งระดับเป้าหมาย A/B ที่แท็บควบคุม':'Supports single-axis and combined multi-axis files. Set A/B targets in Controls.',
    'กรุณาเลือกไฟล์ใหม่':'Choose the file again',
})
EN.update({
    'เสียงจาก Windows (Loopback)':'Windows playback (Loopback)',
    'ค้นหาอุปกรณ์เสียง':'Refresh Audio Devices',
    'อุปกรณ์เล่นเสียงเริ่มต้น':'Default playback device',
    'Loopback รับเสียงที่กำลังเล่นออกลำโพงหรือหูฟังที่เลือก • หากเงียบจะส่งระดับพัลส์เป็นศูนย์':'Loopback captures the selected speaker or headset. Silence gates pulse output.',
})
EN.update({
    'เชื่อมเครื่องล่าสุด':'Connect Last Device','ยกเลิก Mute':'Unmute',
    'รูปคลื่น A/B':'A/B Waveform','คาบพัลส์ A/B':'A/B Pulse Period',
    'ความถี่พัลส์ A/B':'A/B Pulse Frequency','เวลา':'Time',
    'บันทึกคลื่นย้อนหลัง':'Save Recent Playback','เริ่มช่วง':'Clip start',
    'จบช่วง':'Clip end','ช่องที่บันทึก':'Channels','คลื่นย้อนหลัง':'Recent clip',
    'บันทึกรูปคลื่นและช่วงเงียบ ไม่เก็บระดับเป้าหมายของเครื่อง':'Saves waveform and silent sections without the device target level.',
})
EN.update({
    'ช่วงและคาบ':'Segments and Period',
    'กรองแท็ก':'Filter by tag','เลือกคลื่น':'Select wave',
    'สมดุลพัลส์':'Pulse Balance',
    'ทั้งสอง':'Both','สุ่มค่าคงที่':'Random Fixed Value','ตามเส้นจังหวะ':'Follow Rhythm Curve',
    'เลือกคลื่น .pulse แทนช่วงชั่วคราว':'Choose .pulse Override',
    'ยกเลิกคลื่นแทน':'Clear Override','เลือกไฟล์เสียง':'Choose Audio File',
    'โหลดชุดตั้งค่าการเล่น':'Load Playback Session','โหลดชุดตั้งค่าแล้ว':'Session loaded',
    'คำสั่งลัด • Esc หยุดเสมอ':'Keyboard Shortcuts • Esc stops playback',
    'หยุดทั้งหมด':'Stop All','เพิ่มเป้าหมาย A':'Increase A Target','ลดเป้าหมาย A':'Decrease A Target',
    'เพิ่มเป้าหมาย B':'Increase B Target','ลดเป้าหมาย B':'Decrease B Target','เปิดหน้าเล่น':'Open Playback',
    'แท็กใหม่ คั่นด้วยจุลภาคได้':'New tags, separated by commas',
    'สำเร็จรูป COYOTE จาก Android 24 แบบ • ตรวจเฟรมตรง SDK ทุกแบบ • แก้ไขเป็นสำเนาได้':'24 Android presets. Select a wave to preview, tag, or edit a copy.',
    'ตั้งค่าเป็นช่วงแบบ Android หรือใช้ตัวสร้างพื้นฐาน • การแก้ไขไม่ส่งเอาต์พุตทันที':'Use the Android segment editor or the basic generator.',
    'ค่าเริ่มต้นและปรับเอง แยก A/B • เปลี่ยนได้เมื่อหยุดเล่น':'Edit A/B independently while playback is stopped.',
    'ใช้ค่าช่อง A/B จากหน้า “ตั้งค่าแบบ Android” • ขีดจำกัด Windows ยังคุมสูงสุด':'A/B settings apply within the Windows limit.',
    'Bluetooth โดยตรงเท่านั้น • หยุดเล่นก่อนเปลี่ยนค่า':'Direct Bluetooth only. Stop playback before applying changes.',
    'Civet Edging Sensor • หากค้นหาไม่พบ กดปุ่มเปิดเครื่องห้าครั้งให้ไอคอน Bluetooth เป็นสีเหลือง':'Civet Edging Sensor. Press the power button five times to make the Bluetooth icon yellow if discovery fails.',
    'ระดับพัลส์ 0–100 • แต่ละตัวอย่าง 25 ms':'Pulse level 0–100 • 25 ms per sample',
    'ลากจุดขึ้นลง • ระดับพัลส์ 0–100':'Drag points vertically • Pulse level 0–100',
    '0–20 Hz • สเปกตรัมซองพัลส์':'0–20 Hz • Pulse envelope spectrum',
    'ระดับพัลส์ 0–100 • ล่าสุดสูงสุด 6 วินาที':'Pulse level 0–100 • Last six seconds',
    'บันทึกเหตุการณ์ของเซสชัน':'Session events',
})
EN.update({' วินาที':' s',' นาที':' min',' ระดับ/วินาที':' levels/s',
           'เล่นแล้ว 00:00':'Played 00:00',
           'เลือกรูป QR คลื่น':'Choose Wave QR Image','บันทึกไฟล์':'Save File',
           'ชุดคลื่น Android':'Android Wave Bundle',
           'เริ่มทุกครั้งจากศูนย์ แล้วค่อย ๆ เพิ่มไปยังระดับเป้าหมาย • Esc หยุดได้ขณะหน้าต่างนี้ทำงาน':'Starts at zero and ramps toward the target. Press Esc to stop.',
           'เลือกได้ทั้งเชื่อมตรงและใช้มือถือเป็นตัวกลาง • เปิดเพียงโหมดเดียวในแต่ละครั้ง':'Connect directly or use the Android bridge. Select one mode.',
           'แต่ละช่องวนตามเวลารวมของตนเอง • เลือกแถวเพื่อโหลดค่ามาแก้ แล้วกดแทนที่ช่วง':'Channels loop independently. Select a row to edit, then choose Replace Segment.'})

def translated(text):
    if text in EN:return EN[text]
    for source,target in (
        ('แบตเตอรี่ ','Battery '),('ค่าที่อุปกรณ์ยืนยัน: ','Device confirmed: '),
        ('ค่าจำลอง: ','Demo level: '),('พบ Civet ','Civet devices: '),
        ('ช่อง ','Channel '),('ใช้ช่วง ','Use range '),('แมปช่อง ','Map Channel '),
        ('ช่วง ','Segment '),('ทุ้ม ','Bass '),('กลาง ','Mid '),('แหลม ','Treble ')):
        if text.startswith(source):return target+text[len(source):]
    return re.sub(r'(?<=\d) วินาที\b',' s',text).replace('\nเล่น ','\nPlayed ').replace('  |  เหลือ ','  |  Left ')

EN.update({
    'ช่อง C · Love Spouse':'Channel C · Love Spouse',
    'สถานะช่อง C':'Channel C Status',
    'การเล่นและคำสั่ง':'Playback and Commands',
    'ข้อมูลที่อ่านจากตัวส่ง':'Transmitter Status',
    'ข้อมูลจากอุปกรณ์ Love Spouse':'Love Spouse Device Readings',
    'โปรไฟล์ช่อง C':'Channel C Profile',
    'การซิงก์ที่ตั้งไว้':'Configured Sync Mode',
    'ระดับที่ตั้งไว้สำหรับแมป':'Configured Mapping Level',
    'ใช้รูปแบบมาตรฐาน':'Standard Pattern',
    'สถานะการเล่นช่อง C':'Channel C Playback',
    'เวลาเล่น / เวลาเหลือ':'Elapsed / Remaining',
    'คำสั่งช่อง C ล่าสุด':'Last Channel C Command',
    'ผลจากตัวส่ง':'Transmitter Result',
    'เวลาที่ได้ผลล่าสุด':'Last Result Time',
    'ข้อผิดพลาดล่าสุดของช่อง C':'Last Channel C Error',
    'วิทยุ Bluetooth ของ Windows':'Windows Bluetooth Radio',
    'รองรับ Bluetooth LE':'Bluetooth LE Support',
    'รองรับโหมด Peripheral':'Peripheral Role Support',
    'สถานะตัวส่ง USB':'USB Relay Status',
    'การยืนยันจากผู้ใช้':'Manual Confirmation',
    'ผลตรวจการส่ง Bluetooth':'Bluetooth Transmission Check',
    'อ่านสถานะ Bluetooth':'Read Bluetooth Status',
    'แบตเตอรี่ช่อง C':'Channel C Battery',
    'การสั่นจริงและการรับคำสั่ง':'Physical Vibration and Device Acknowledgment',
    'RSSI, เฟิร์มแวร์ และรหัสเครื่องจริง':'RSSI, Firmware, and Device ID',
    'อ่านไม่ได้ในโหมดส่งทางเดียว':'Unavailable in one-way broadcast mode',
    'ไม่ได้เล่น':'Idle',
    'กำลังเริ่มช่อง C':'Starting Channel C',
    'รอช่วงหน่วงเริ่ม':'Waiting for Start Delay',
    'กำลังเล่น':'Playing',
    'กำหนดไว้ที่ศูนย์':'Output Set to Zero',
    'พักการสั่นชั่วคราว (Mute)':'Muted',
    'กำลังส่ง STOP ช่อง C':'Sending Channel C STOP',
    'เปิด':'On',
    'ปิด':'Off',
    'ปิดใช้งาน':'Disabled',
    'ไม่ทราบ':'Unknown',
    'ไม่พบอะแดปเตอร์ Bluetooth':'Bluetooth Adapter Not Found',
    'กำลังอ่าน':'Reading',
    'อ่านสถานะ Windows ไม่สำเร็จ':'Could Not Read Windows Status',
    'ยังไม่ได้ตรวจ':'Not Checked',
    'ใช้การจำลอง':'Simulation',
    'ยืนยันแล้ว':'Confirmed',
    'รอผู้ใช้ยืนยัน':'Waiting for Manual Confirmation',
    'ยังไม่ได้ยืนยัน':'Unconfirmed',
    'กำลังส่งคำสั่ง':'Sending Command',
    'ส่งไม่สำเร็จ':'Send Failed',
    'จำลองในแอป':'Simulated in the App',
    'Android ตอบรับการส่ง (OK)':'Android Relay Accepted (OK)',
    'Windows รายงานเริ่มส่ง (STARTED)':'Windows Advertising Started (STARTED)',
    'รองรับ':'Supported',
    'ไม่รองรับ':'Unsupported',
    'ออฟไลน์ · ทั้ง 3 รหัสใช้ตระกูล BLE เดียวกัน ให้เปิดเฉพาะเครื่องที่ต้องการใช้':'Offline · All three codes share a BLE family. Power on only the unit you want to use.',
    'โหมดช่อง C':'Channel C Mode',
    'แมปความแรงช่อง C':'Channel C Intensity Mapping',
    'รหัส Love Spouse':'Love Spouse Model',
    'ทางส่งช่อง C':'Channel C Output',
    'ซิงก์ช่อง C':'Channel C Sync',
    'เล่น C เดี่ยว':'Play C Alone',
    'เล่น C พร้อม A/B แบบแยก':'Play C Alongside A/B',
    'ให้ C ตาม A':'Follow A',
    'ให้ C ตาม B':'Follow B',
    'ให้ C ตามช่องที่แรงกว่า':'Follow the Stronger Channel',
    'เริ่ม C พร้อมปุ่มเล่น A/B':'Start C With A/B',
    'รูปแบบการควบคุม C':'Channel C Control',
    'รูปแบบมาตรฐาน':'Standard Pattern',
    'กำหนดความแรง':'Custom Intensity',
    'รูปแบบสั่นมาตรฐาน':'Classic Vibration Pattern',
    'หน่วงเริ่ม C':'C Start Delay',
    'เวลาทำงาน C':'C Duration',
    'ความแรง C':'C Intensity',
    'เริ่มระดับกลาง C':'C Medium Threshold',
    'เริ่มระดับสูง C':'C High Threshold',
    'รูปแบบเมื่อแรงต่ำ':'Low Pattern',
    'รูปแบบเมื่อแรงกลาง':'Medium Pattern',
    'รูปแบบเมื่อแรงสูง':'High Pattern',
    'ลำดับสั่นกำหนดเอง':'Custom Vibration Sequence',
    'ทดสอบสั่น C 1 วินาที':'Test C for 1 s',
    'ยืนยันว่าเครื่อง C หยุดแล้ว':'Confirm C Stopped',
    'เริ่ม C เดี่ยว':'Start C Alone',
    'หยุด C':'Stop C',
    'ทดลองบนหน้าจอ':'Simulation',
    'Windows BLE โดยตรง (GATT)':'Direct Windows BLE (GATT)',
    'ตรวจการส่ง Bluetooth':'Check Bluetooth transmission',
    'ตั้งค่า Bluetooth ของ Windows':'Open Windows Bluetooth settings',
    'กำลังตรวจการส่ง Bluetooth ของ Windows…':'Checking Windows Bluetooth transmission…',
    'Windows ส่งแพ็กเก็ตวินิจฉัยครบ 4 รอบ':'Windows broadcast all four diagnostic packets',
    'คิวส่ง BLE ของ Windows ยังไม่พร้อม ดูรายละเอียดในบันทึก BLE':'Windows BLE advertising is busy. See the BLE log for details.',
    'Windows ปฏิเสธสิทธิ์การส่ง BLE ให้เปิดโปรแกรมจาก Windows โดยตรงและตรวจสิทธิ์ Bluetooth':'Windows denied BLE advertising. Open the app directly from Windows and check Bluetooth permissions.',
    'นโยบาย Windows ปิดการส่ง BLE':'Windows policy disabled BLE advertising',
    'Windows ไม่พบวิทยุ Bluetooth ที่เปิดอยู่':'Windows did not find an active Bluetooth radio',
    'อะแดปเตอร์ Windows ไม่รองรับการส่ง BLE แบบนี้':'The Windows adapter does not support this kind of BLE advertising',
    'Windows เริ่มส่งแพ็กเก็ตทดสอบไม่สำเร็จ':'Windows could not start broadcasting the test packet',
    'ช่อง C พร้อมทดลองบนหน้าจอ':'Channel C is ready for simulation',
    'กำลังทดสอบช่อง C':'Testing channel C',
    'ยืนยันการทดสอบช่อง C แล้ว':'Channel C test confirmed',
    'ถ้าเครื่องสั่นแล้วหยุดจริง ให้กดยืนยัน':'Confirm if the unit vibrated and then physically stopped.',
    'จำลองช่อง C':'C simulation',
    'ส่ง STOP ช่อง C แล้ว · อุปกรณ์ไม่มีข้อความยืนยัน':'C STOP sent · device does not acknowledge receipt',
    **{f'รูปแบบ {i}':f'Pattern {i}' for i in range(1,10)},
})

EN.update({
    'มือถือ Android ผ่าน USB':'Android phone over USB',
    'ตัวส่ง Android ผ่าน USB':'Android USB relay',
    'เปิดรับ USB':'Start USB Listener',
    'ตั้งทาง USB (adb.exe)':'Set Up USB (adb.exe)',
    'เลือก adb.exe จาก Platform-Tools':'Select adb.exe from Platform-Tools',
    'รหัสตัวส่ง USB':'USB Relay Code',
    'กดเปิดรับ USB เพื่อสร้างรหัส':'Start the USB listener to generate a code',
    'คัดลอกรหัส USB':'Copy USB Code',
    'รอมือถือ USB':'Waiting for USB relay',
    'ตัวส่ง Android เชื่อมแล้ว':'Android relay connected',
    'ตั้งทาง USB แล้ว · เปิดแอปตัวส่งบนมือถือและใส่รหัส':'USB configured. Open the Android relay and enter the code.',
})

EN.update({
    'ตั้งค่าและเล่น':'Setup and Playback',
    'โปรไฟล์สำหรับอุปกรณ์ตระกูล wbMSE · เปิดเฉพาะเครื่องที่ต้องการทดสอบและผูกก่อนใช้งาน':'For wbMSE devices. Power on only the chosen unit, then verify and bind the profile.',
    'เพิ่มรหัส':'Add Code', 'แก้รหัส':'Edit Code', 'ลบรหัส':'Delete Code',
    'รหัสรุ่นตระกูล wbMSE':'wbMSE Model Code',
    'ใช้รหัสไม่ซ้ำ มีเฉพาะ A–Z, 0–9 หรือขีดกลาง สูงสุด 32 ตัว':'Enter a unique code of up to 32 letters A–Z, digits, or dashes.',
    'ลบโปรไฟล์และการตั้งค่าของรหัสนี้หรือไม่':'Delete this profile and its settings?',
    'ยืนยันและผูกโปรไฟล์':'Confirm and Bind Profile', 'ยกเลิกการผูก':'Unbind Profile',
    'ผูกโปรไฟล์กับทางส่งนี้แล้ว':'Profile bound to this transmitter.',
    'เชื่อมเครื่องที่เลือก':'Connect Selected', 'เชื่อมต่อแล้ว':'Connected', 'ตัดการเชื่อมต่อ':'Disconnect',
    'พบ PawPrint V1.0 โปรโตคอลหน้านี้ใช้กับ V1.1':'Found PawPrint V1.0. This tab uses the V1.1 protocol.',
    'ไม่พบอุปกรณ์รุ่นที่รองรับ':'No compatible devices found.',
    'Opossum V1 · เปิดอุปกรณ์ แล้วกดปุ่มเปิดเครื่อง 5 ครั้งหากค้นหาไม่พบ':'Opossum V1 · If the unit does not appear, press the power button five times.',
    'เล่นและทำงานร่วมกัน':'Playback and Integration', 'ตัวสั่น A/B':'Vibrators A/B',
    'แหล่งควบคุมและเวลา':'Source and Duration',
    'ระดับตัวสั่น A':'Vibrator A Intensity', 'ระดับตัวสั่น B':'Vibrator B Intensity',
    'สเกลพัลส์ A (%)':'Pulse A Scale (%)', 'สเกลพัลส์ B (%)':'Pulse B Scale (%)',
    'คลื่นตัวสั่น A':'Vibrator A Waveform', 'คลื่นตัวสั่น B':'Vibrator B Waveform',
    'แหล่งควบคุม Opossum':'Opossum Control Source', 'ปรับเอง':'Manual',
    'ตามเอาต์พุต COYOTE':'Follow COYOTE Output', 'ใช้แรงดัน Civet':'Civet Pressure',
    'ตามเหตุการณ์ PawPrint':'PawPrint Event', 'เวลาทำงาน Opossum':'Opossum Duration',
    'Civet กลับมาเล่นที่หรือต่ำกว่า':'Civet Resume At or Below', 'Civet พักที่หรือสูงกว่า':'Civet Cooldown At or Above',
    'หมายเลขเหตุการณ์ (0 = ทุกเหตุการณ์)':'Event ID (0 = Any)', 'เอาต์พุต Opossum ล่าสุด':'Latest Opossum Output',
    'เริ่ม / ใช้ค่า Opossum':'Start / Apply Opossum Settings', 'หยุด Opossum':'Stop Opossum',
    'สถานะและปุ่ม':'Status and Buttons', 'ข้อมูลจาก Opossum':'Opossum Readings',
    'ระดับที่เครื่องรายงาน A/B':'Reported A/B Intensity', 'ปุ่มที่กดและลำดับรายงาน':'Buttons and Report Sequence',
    'รายงานปุ่มกด/ปล่อย':'Report Button Press / Release', 'ส่งการตั้งค่ารายงานปุ่ม':'Apply Button Reporting',
    'ให้ HOME หยุดทุกอุปกรณ์':'HOME Stops All Devices',
    'PawPrint V1.1 · เปิดเครื่องแล้วกดปุ่มค้างจนไฟไหล่สลับขาวและน้ำเงิน':'PawPrint V1.1 · Hold the button until the shoulder lights alternate white and blue.',
    'ข้อมูลและไฟ':'Readings and Lights', 'ข้อมูลสด PawPrint':'Live PawPrint Readings',
    'สีไฟหลักที่เครื่องรายงาน':'Reported Indicator Color',
    'ปุ่ม ความเร่ง มุม และแรงดัน':'Button, Acceleration, Angles, and Voltage',
    'เหตุการณ์และพารามิเตอร์ล่าสุด':'Last Event and Parameter', 'ผลตรวจมุมอัตโนมัติ':'Detected Angle Ranges',
    'รีเซ็ตพารามิเตอร์ PawPrint':'Reset PawPrint Parameters', 'ตรวจมุม XYZ อัตโนมัติ':'Auto-detect XYZ Angles',
    'ไฟไหล่ PawPrint':'PawPrint Shoulder Lights', 'สีไฟที่หนึ่ง':'First Light Color', 'สีไฟที่สอง':'Second Light Color',
    'การกะพริบ':'Flashing', 'ติดค้าง':'Steady', 'ช้า':'Slow', 'เร็ว':'Fast', 'หยุดกะพริบ':'Stop Flashing',
    'ส่งค่าไฟไหล่':'Apply Shoulder Lights', 'ตั้งค่าทริกเกอร์':'Trigger Settings', 'สีไฟหลัก PawPrint':'PawPrint Indicator Color',
    'โหมด PawPrint':'PawPrint Mode', 'ไม่ใช้ทริกเกอร์':'No Trigger', 'สุ่มทดสอบการตอบสนอง':'Random Reaction',
    'สุ่มตามความน่าจะเป็น':'Probability Trigger', 'ตรวจแรงดันภายนอก':'External Voltage',
    'กด/ปล่อย และความเร่ง/มุม':'Press / Release and Motion / Angle', 'รายงานเซ็นเซอร์สด D0':'Live Sensor Reports (D0)',
    'ส่งค่าทริกเกอร์ PawPrint':'Apply PawPrint Trigger', 'การทำงานร่วมกัน':'Integration',
    'กติกา PawPrint ใน Windows':'Windows PawPrint Rules',
    'ทริกเกอร์พักหรือหยุดการเล่นที่เริ่มไว้แล้ว กำหนดให้ใช้แรงดัน Civet เป็นเงื่อนไขเพิ่มได้':'Triggers pause or stop an existing session. A Civet pressure condition can be added.',
    'เงื่อนไขจาก Civet':'Civet Condition', 'ไม่ใช้เงื่อนไข':'No Condition', 'แรงดันไม่เกินเกณฑ์':'Pressure At or Below',
    'แรงดันถึงหรือเกินเกณฑ์':'Pressure At or Above', 'เกณฑ์แรงดัน Civet':'Civet Pressure Threshold',
    'พัก COYOTE ช่อง A':'Pause COYOTE A', 'พัก COYOTE ช่อง B':'Pause COYOTE B', 'พัก Opossum':'Pause Opossum',
    'หยุดทุกอุปกรณ์เมื่อเริ่มเหตุการณ์':'Stop All Devices On Activation', 'สถานะกติกา':'Rule Status',
    'ยังไม่ได้เปิดกติกา':'Rule Disarmed', 'เปิดกติกาแล้ว':'Rule Armed', 'เปิด / ใช้กติกา PawPrint':'Arm / Apply PawPrint Rule',
    'ปิดกติกา PawPrint':'Disarm PawPrint Rule',
    'เวลาที่พารามิเตอร์เพิ่ม (รหัส)':'Parameter Rise Time Code', 'ลดเมื่อยกเลิก':'Subtract on Clear',
    'เวลาที่พารามิเตอร์ลด (รหัส)':'Parameter Fall Time Code', 'เพิ่มเมื่อเริ่ม':'Add on Activation',
    'เชื่อมต่อโดยยังไม่เปิดทริกเกอร์':'Connect with triggering disabled.',
    'รายงานปุ่ม ความเร่ง มุม XYZ และแรงดันทุก 100 ms ใช้เลขเหตุการณ์ 0 ในกติกาเพื่อให้กดปุ่มได้':'Report button, acceleration, XYZ angles, and voltage every 100 ms. Use event 0 to match the raw button.',
    'หมายเลขเหตุการณ์':'Event ID', 'หน่วงไฟเขียวต่ำสุด (s)':'Minimum Green Light Delay (s)',
    'หน่วงไฟเขียวสูงสุด (s)':'Maximum Green Light Delay (s)', 'เวลาตอบสนอง (s)':'Reaction Time (s)',
    'พารามิเตอร์ PawPrint':'PawPrint Parameter', 'รายการ':'Slot', 'ความน่าจะเป็น (%)':'Probability (%)',
    'พักระหว่างการกด (s)':'Press Cooldown (s)', 'ตัวต้านทาน Pull-up':'Pull-up Resistor',
    'เปิด Pull-up':'Enable Pull-up', 'อิมพีแดนซ์สูง':'High Impedance',
    'ขอบแรงดันต่ำ (รหัส 0–255)':'Low Voltage Code (0–255)', 'ขอบแรงดันสูง (รหัส 0–255)':'High Voltage Code (0–255)',
    'ช่วงแมปแรงดัน (รหัส 0–255)':'Voltage Mapping Code (0–255)',
    'ช่วงอ่าน 0–2.10 V · ห้ามเกิน 3.0 V · ห้ามชาร์จขณะใช้โหมดนี้ และต่อให้ถูกขั้ว':'Measurement range 0–2.10 V, maximum 3.0 V. Do not charge in this mode. Observe polarity.',
    'กด/ปล่อย':'Press / Release', 'หมายเลขเหตุการณ์ (0 = ปิด)':'Event ID (0 = Off)', 'ให้ทริกเกอร์เมื่อ':'Trigger On',
    'กด':'Pressed', 'ปล่อย':'Released', 'ความเร่งหรือมุม':'Acceleration or Angle', 'ชนิดการวัด':'Measurement Kind',
    'ความเร่ง':'Acceleration', 'มุม XYZ':'XYZ Angles', 'หน่วงเปิด (หน่วย 100 ms)':'Activation Delay (100 ms)',
    'หน่วงปิด (หน่วย 100 ms)':'Clear Delay (100 ms)', 'ช่วงแมปพารามิเตอร์':'Parameter Mapping Range',
    'เปรียบเทียบกับเกณฑ์':'Threshold Comparison', 'ต่ำกว่า':'Below', 'สูงกว่า':'Above',
    'เกณฑ์ความเร่ง':'Acceleration Threshold', 'ขอบเขตมุม XYZ':'XYZ Angle Range',
    'ปิดไฟ':'Off', 'สีเหลือง':'Yellow', 'สีแดง':'Red', 'สีม่วง':'Purple', 'สีน้ำเงิน':'Blue',
    'สีฟ้า':'Cyan', 'สีเขียว':'Green', 'สีขาว':'White',
    'คู่มือสร้างคลื่น':'Wave Guide', 'วิธีสร้างคลื่นและใช้งานตัวแก้ไขคลื่น':'Create and Edit Custom Waveforms',
})

from wave_guide import GUIDE
for thai_title, thai_body, english_title, english_body in GUIDE:
    EN[thai_title] = english_title
    EN[thai_body] = english_body



# Community v1.0 themes, offline notice & 24 original wave English names
EN.update({
    "มืดสนิท OLED / เขียวมิ้นต์": "OLED Black / Mint Teal",
    "ทองไทย (หมีโซ่ทอง)": "Thai Gold (Golden Bear)",
    "แดงชาด (Crimson)": "Crimson Red",
    "ทำงานออฟไลน์ 100% ผ่าน Bluetooth โดยตรงจาก Windows หรือโหมดทดลอง": "100% offline via direct Windows Bluetooth or demo mode",
    "DG-LAB TH Community v1.0 (ออฟไลน์ 100%)": "DG-LAB TH Community v1.0 (100% Offline)",
    "แอปอิสระโดยชุมชนสำหรับแจกฟรี ไม่เกี่ยวข้องอย่างเป็นทางการกับผู้ผลิต • ทำงานออฟไลน์ผ่าน Bluetooth โดยตรง ไม่เชื่อมต่อเซิร์ฟเวอร์ภายนอก": "Unofficial free community app — Not affiliated with the manufacturer • 100% offline direct Bluetooth, no external servers.",
    "Bluetooth: ปิดการเชื่อมต่อของมือถือก่อนค้นหาจาก Windows หากตั้งโหมดผูกกับมือถือไว้ ให้ปลดจากแอปเดิมก่อน": "Bluetooth: Disconnect your phone before scanning on Windows. Unbind mobile lock if previously enabled.",
    "บีบเป็นจังหวะ": "Clench Cadence",
    "ฟองอากาศ": "Sparkle Fizz",
    "จังหวะ": "Tempo Sway",
    "คลื่นอากาศ": "Breeze Drift",
    "ก้าวเต้น": "Stair Tap",
    "ไต่ระดับ": "Ascent Surge",
    "ร่มเงา": "Velvet Hum",
    "พัลส์": "Throb Cascade",
    "ลมหายใจ": "Inhale Flow",
    "น้ำขึ้นลง": "Ebb & Swell",
    "สั่นเป็นจังหวะ": "Flutter Thrum",
    "เสียดสีเร็ว": "Brisk Glide",
    "เสียดสีไล่ระดับ": "Silk Escalation",
    "หัวใจเต้น": "Cardio Thump",
    "บีบอัด": "Tight Grip",
    "จังหวะต่อเนื่อง": "Steady March",
    "เม็ดละเอียด": "Micro Pebble",
    "กระเด้ง": "Spring Hop",
    "ระลอกน้ำ": "Pond Rings",
    "ฝนตก": "Monsoon Drops",
    "เคาะจังหวะ": "Woodblock Knock",
    "สัญญาณ": "Beacon Ping",
    "คลื่นสลับ 1": "Dual Shift I",
    "คลื่นสลับ 2": "Dual Shift II"
})
