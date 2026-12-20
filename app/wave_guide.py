"""Offline waveform editor guide for DG-LAB TH Community."""

from PySide6.QtWidgets import QFormLayout, QGroupBox, QLabel, QVBoxLayout, QWidget


GUIDE = (
    ('ช่วงและเวลาพัก', 'ในแท็บแบบ Android เริ่มจากหนึ่งช่วง เปิดช่วงเพิ่มตามต้องการ แล้วกำหนดเวลาพักท้ายรอบเป็นศูนย์หรือมากกว่า',
     'Sections and pause', 'In the Android editor, begin with one section, enable more as needed, and choose a pause of zero or longer at the end of each cycle.'),
    ('หน่วยพัลส์และการทำซ้ำ', 'ที่ความเร็ว 1× แต่ละจุดแทน 0.1 วินาที จุดหลายจุดประกอบเป็นหน่วยพัลส์ แอปจะทำซ้ำทั้งหน่วยจนถึงเวลาช่วง หากหารไม่ลงตัวให้ดูเวลาจริงในกราฟ ตัวอย่าง หน่วย 0.6 วินาทีจะซ้ำ 5 ครั้งในช่วง 3 วินาที',
     'Pulse unit and repeats', 'At 1× speed, each point represents 0.1 seconds. The points form a pulse unit, which repeats in full. Check the graph for the actual section time after rounding. A 0.6-second unit repeats five times in a 3-second section.'),
    ('วาดกราฟและกำหนดจุดยึด', 'ลากจุดในกราฟหรือกรอกระดับ 0–100 ในตาราง ติ๊กยึดจุดที่ต้องการเก็บไว้ แล้วกดไล่ค่าระหว่างจุดยึด',
     'Draw and anchor points', 'Drag points in the graph or enter levels from 0 to 100 in the table. Mark the points you want to keep as anchors and interpolate between them.'),
    ('ความถี่ 4 แบบ', '1 คงที่ตลอดช่วง · 2 ไล่จากต้นไปปลายตลอดช่วง · 3 ไล่จากต้นไปปลายในแต่ละหน่วยพัลส์ · 4 คงที่ภายในหน่วย แต่ค่อย ๆ เปลี่ยนระหว่างหน่วย ความถี่สูงสัมพันธ์กับคาบที่สั้นกว่า',
     'Four frequency modes', '1 Hold the frequency across the section. 2 Sweep across the section. 3 Sweep within each pulse unit. 4 Hold within each unit and change between units. A higher frequency corresponds to a shorter period.'),
    ('ตรวจและบันทึกคลื่น', 'ดูกราฟและเวลาจริงก่อนบันทึกลงคลัง กดส่งออกคลื่น Android เพื่อได้ไฟล์ .pulse เมื่อต้องการย้ายคลื่นไปใช้ต่อ',
     'Preview and save', 'Review the graph and actual duration before saving to the library. Use Export Android Wave to create a .pulse file for transfer.'),
)


class WaveGuide(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        box = QGroupBox('วิธีสร้างคลื่นและใช้งานตัวแก้ไขคลื่น')
        form = QFormLayout(box)
        for title, body, _, _ in GUIDE:
            label = QLabel(body)
            label.setWordWrap(True)
            form.addRow(title, label)
        layout.addWidget(box)
        layout.addStretch()
