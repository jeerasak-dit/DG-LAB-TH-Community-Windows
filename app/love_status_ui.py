from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFormLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from appearance import tr


class LoveStatusPanel(QWidget):
    read_radio = Signal()
    test_ble = Signal()
    phases = {
        'idle': 'ไม่ได้เล่น', 'starting': 'กำลังเริ่มช่อง C', 'delay': 'รอช่วงหน่วงเริ่ม',
        'playing': 'กำลังเล่น', 'zero': 'กำหนดไว้ที่ศูนย์', 'muted': 'พักการสั่นชั่วคราว (Mute)',
        'stopping': 'กำลังส่ง STOP ช่อง C',
    }
    radio_states = {
        'ON': 'เปิด', 'OFF': 'ปิด', 'DISABLED': 'ปิดใช้งาน',
        'UNKNOWN': 'ไม่ทราบ', 'NOT_FOUND': 'ไม่พบอะแดปเตอร์ Bluetooth',
        'READING': 'กำลังอ่าน', 'READ_FAILED': 'อ่านสถานะ Windows ไม่สำเร็จ',
        None: 'ยังไม่ได้ตรวจ',
    }

    def __init__(self, controls):
        super().__init__()
        self.controls = controls
        self.key = None
        self.phase = 'idle'
        self.elapsed = self.remaining = None
        self.output = None
        self.last_error = ''
        self.radio = (None, None, None)
        self.ble_test = ('', 'ยังไม่ได้ตรวจ')
        self.fields = {}

        layout = QVBoxLayout(self)
        title = QLabel('สถานะช่อง C')
        title.setObjectName('title')
        layout.addWidget(title)

        columns = QHBoxLayout()
        layout.addLayout(columns)
        session = self.group(columns, 'การเล่นและคำสั่ง')
        for key, caption in (
            ('model', 'โปรไฟล์ช่อง C'), ('route', 'ทางส่งช่อง C'),
            ('source', 'การซิงก์ที่ตั้งไว้'), ('strength', 'ระดับที่ตั้งไว้สำหรับแมป'),
            ('phase', 'สถานะการเล่นช่อง C'),
            ('time', 'เวลาเล่น / เวลาเหลือ'), ('command', 'คำสั่งช่อง C ล่าสุด'),
            ('result', 'ผลจากตัวส่ง'), ('timestamp', 'เวลาที่ได้ผลล่าสุด'),
            ('error', 'ข้อผิดพลาดล่าสุดของช่อง C'),
        ):
            self.add_field(session, key, caption)

        sender = self.group(columns, 'ข้อมูลที่อ่านจากตัวส่ง')
        for key, caption in (
            ('radio', 'วิทยุ Bluetooth ของ Windows'), ('ble', 'รองรับ Bluetooth LE'),
            ('peripheral', 'รองรับโหมด Peripheral'), ('usb', 'สถานะตัวส่ง USB'),
            ('probe', 'การยืนยันจากผู้ใช้'), ('test', 'ผลตรวจการส่ง Bluetooth'),
        ):
            self.add_field(sender, key, caption)
        actions = QVBoxLayout()
        self.read_button = QPushButton('อ่านสถานะ Bluetooth')
        self.read_button.clicked.connect(self.read_radio.emit)
        self.test_button = QPushButton('ตรวจการส่ง Bluetooth')
        self.test_button.clicked.connect(self.test_ble.emit)
        actions.addWidget(self.read_button)
        actions.addWidget(self.test_button)
        sender.addRow(actions)

        device = self.group(layout, 'ข้อมูลจากอุปกรณ์ Love Spouse')
        for caption in ('แบตเตอรี่ช่อง C', 'การสั่นจริงและการรับคำสั่ง',
                        'RSSI, เฟิร์มแวร์ และรหัสเครื่องจริง'):
            self.add_field(device, caption, caption)
            self.fields[caption].setText('อ่านไม่ได้ในโหมดส่งทางเดียว')
        layout.addStretch(1)

        controls.context_changed.connect(self.refresh)
        self.refresh()

    @staticmethod
    def group(layout, title):
        box = QGroupBox(title)
        layout.addWidget(box, 1 if isinstance(layout, QHBoxLayout) else 0)
        form = QFormLayout(box)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        return form

    def add_field(self, form, key, caption):
        value = QLabel('—')
        value.setTextFormat(Qt.TextFormat.PlainText)
        value.setWordWrap(True)
        value.setProperty('helpKey', caption)
        form.addRow(caption, value)
        self.fields[key] = value

    def set_text(self, key, text):
        self.fields[key].setText(tr(text))

    def refresh(self):
        panel = self.controls
        key = panel.selected_key()
        if self.key != key:
            self.key = key
            self.output = None
            self.last_error = ''
            self.elapsed = self.remaining = None
        self.set_text('model', key[0])
        self.set_text('route', panel.backend.currentText())
        self.set_text('source', panel.source.currentText())
        level = f'{panel.strength.value()}%' if panel.style.currentIndex() == 1 else 'ใช้รูปแบบมาตรฐาน'
        self.set_text('strength', level)
        self.set_text('usb', 'ตัวส่ง Android เชื่อมแล้ว' if panel.usb_linked else 'รอมือถือ USB')
        if panel.selected_backend():
            verified = 'ใช้การจำลอง'
        elif key in panel.verified:
            verified = 'ยืนยันแล้ว'
        elif panel.pending_probe == key:
            verified = 'รอผู้ใช้ยืนยัน'
        else:
            verified = 'ยังไม่ได้ยืนยัน'
        self.set_text('probe', verified)
        self.test_button.setEnabled(key[1] == 1 and not panel.busy and not panel.active)
        self.render_output()
        self.render_playback()
        self.show_radio(*self.radio)
        self.show_test(*self.ble_test)

    @staticmethod
    def format_time(value):
        if value is None:
            return '—'
        minutes, milliseconds = divmod(int(value * 1000), 60000)
        seconds, milliseconds = divmod(milliseconds, 1000)
        return f'{minutes:02}:{seconds:02}.{milliseconds:03}'

    def render_playback(self):
        self.set_text('phase', self.phases[self.phase])
        self.set_text('time', f'{self.format_time(self.elapsed)} / {self.format_time(self.remaining)}')

    def set_active(self, active):
        self.phase = 'starting' if active else 'idle'
        if active:
            self.elapsed = None
            self.last_error = ''
        self.remaining = None
        self.render_playback()
        self.render_output()

    def tick(self, elapsed, remaining, phase):
        self.phase = phase
        self.elapsed, self.remaining = elapsed, remaining
        self.render_playback()

    def set_stopping(self):
        self.phase = 'stopping'
        self.remaining = None
        self.render_playback()

    def show_output(self, command, state, detail):
        timestamp = '' if state == 'sending' else datetime.now().strftime('%H:%M:%S')
        self.output = command, state, timestamp
        if state == 'failed':
            self.last_error = detail
        self.render_output()

    def render_output(self):
        self.set_text('error', self.last_error or '—')
        if self.output is None:
            for field in ('command', 'result', 'timestamp'):
                self.set_text(field, '—')
            return
        command, state, timestamp = self.output
        self.set_text('command', f'{tr("รูปแบบ")} {command}' if command else 'STOP')
        result = {
            'sending': 'กำลังส่งคำสั่ง', 'failed': 'ส่งไม่สำเร็จ', 'simulated': 'จำลองในแอป',
            'sent': 'Android ตอบรับการส่ง (OK)' if self.controls.uses_phone() else 'Windows รายงานเริ่มส่ง (STARTED)',
        }[state]
        self.set_text('result', result)
        self.set_text('timestamp', timestamp or '—')

    def show_radio(self, state, ble, peripheral):
        self.radio = state, ble, peripheral
        self.read_button.setEnabled(state != 'READING')
        self.set_text('radio', self.radio_states.get(state, state))
        for field, supported in (('ble', ble), ('peripheral', peripheral)):
            self.set_text(field, '—' if supported is None else 'รองรับ' if supported else 'ไม่รองรับ')

    def show_test(self, detail, message):
        self.ble_test = detail, message
        self.set_text('test', f'{tr(message)} ({detail})' if detail else message)
