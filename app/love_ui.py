import json
from dataclasses import asdict

from PySide6.QtCore import QSettings, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QLabel, QInputDialog, QLineEdit, QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from appearance import tr
from love_spouse import FAMILY, MODELS, MODES, LoveSettings, valid_model_code
from time_field import TimeField

SOURCES = ('solo','parallel','a','b','max')


class LovePanel(QWidget):
    start = Signal(object, bool, bool, bool)
    listen_usb = Signal()
    setup_usb = Signal(str)
    test_ble = Signal()
    stop = Signal()
    settings_changed = Signal(object)
    context_changed = Signal()

    def __init__(self):
        super().__init__()
        self.preferences = QSettings('LocalTools','DGLABLoveSpouse')
        codes = self.read_preference('profiles/codes', list(MODELS))
        if not isinstance(codes, list):
            codes = list(MODELS)
        codes = list(dict.fromkeys(code for code in codes if valid_model_code(code)))
        bindings = self.read_preference('profiles/bindings', [])
        self.verified = {(item[0], item[1]) for item in bindings
                         if isinstance(item, list) and len(item) == 2 and isinstance(item[0], str)
                         and item[0] in codes and type(item[1]) is int and item[1] in (1, 2)} if isinstance(bindings, list) else set()
        self.pending_probe = None
        self.usb_linked = False
        self.active = False
        self.loading = False
        self.busy = False
        self.both_modes = ('standard','custom')
        layout = QVBoxLayout(self)
        title = QLabel('ช่อง C · Love Spouse')
        title.setObjectName('title')
        layout.addWidget(title)
        note = QLabel('โปรไฟล์สำหรับอุปกรณ์ตระกูล wbMSE · เปิดเฉพาะเครื่องที่ต้องการทดสอบและผูกก่อนใช้งาน')
        note.setWordWrap(True)
        layout.addWidget(note)
        sections = QHBoxLayout()
        layout.addLayout(sections)
        left = QGroupBox('โหมดช่อง C')
        settings = QFormLayout(left)
        settings.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        sections.addWidget(left,1)
        right = QGroupBox('แมปความแรงช่อง C')
        mapping = QFormLayout(right)
        mapping.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        sections.addWidget(right,1)

        self.model = self.combo(codes)
        settings.addRow('รหัส Love Spouse', self.model)
        profile_row = QHBoxLayout()
        self.add_model = self.button('เพิ่มรหัส', lambda: self.edit_model(False))
        self.rename_model = self.button('แก้รหัส', lambda: self.edit_model(True))
        self.remove_model = self.button('ลบรหัส', self.delete_model)
        for action in (self.add_model, self.rename_model, self.remove_model):
            profile_row.addWidget(action)
        settings.addRow(profile_row)
        self.backend = self.combo(('ทดลองบนหน้าจอ','Windows BLE โดยตรง (GATT)','มือถือ Android ผ่าน USB'))
        self.source = self.combo(('เล่น C เดี่ยว','เล่น C พร้อม A/B แบบแยก','ให้ C ตาม A','ให้ C ตาม B','ให้ C ตามช่องที่แรงกว่า'))
        self.link_enabled = QCheckBox('เริ่ม C พร้อมปุ่มเล่น A/B')
        self.style = self.combo(('รูปแบบมาตรฐาน','กำหนดความแรง'))
        self.mode = self.combo(tuple(f'รูปแบบ {n}' for n in MODES))
        self.delay = TimeField(0,3600000,0,step=100)
        self.duration = TimeField(1,3600000,300000,step=1000)
        for caption,control in (
                ('ทางส่งช่อง C',self.backend),('ซิงก์ช่อง C',self.source),
                ('รูปแบบการควบคุม C',self.style),('รูปแบบสั่นมาตรฐาน',self.mode),
                ('หน่วงเริ่ม C',self.delay),('เวลาทำงาน C',self.duration)):
            settings.addRow(caption,control)
        settings.addRow(self.link_enabled)

        self.strength = self.spin(0,100,35,'%')
        self.middle = self.spin(1,98,34,'%')
        self.high = self.spin(2,100,67,'%')
        self.modes = tuple(self.combo(tuple(f'รูปแบบ {n}' for n in MODES)) for _ in range(3))
        self.sequence = QLineEdit()
        self.sequence.setMaxLength(600)
        self.sequence.setPlaceholderText('40@2000, 70@1000, 0@1500')
        for caption,control in (
                ('ความแรง C',self.strength),('เริ่มระดับกลาง C',self.middle),('เริ่มระดับสูง C',self.high),
                ('รูปแบบเมื่อแรงต่ำ',self.modes[0]),('รูปแบบเมื่อแรงกลาง',self.modes[1]),
                ('รูปแบบเมื่อแรงสูง',self.modes[2]),('ลำดับสั่นกำหนดเอง',self.sequence)):
            mapping.addRow(caption,control)

        actions = QHBoxLayout()
        layout.addLayout(actions)
        play_actions = QHBoxLayout()
        layout.addLayout(play_actions)
        self.probe = self.button('ทดสอบสั่น C 1 วินาที',self.run_probe)
        self.confirm = self.button('ยืนยันและผูกโปรไฟล์',self.confirm_probe)
        self.unbind = self.button('ยกเลิกการผูก', self.unbind_model)
        self.play = self.button('เริ่ม C เดี่ยว',self.start_solo)
        self.stop_button = self.button('หยุด C',self.stop.emit)
        for button in (self.probe,self.confirm,self.unbind):
            actions.addWidget(button)
        for button in (self.play,self.stop_button):
            play_actions.addWidget(button)
        self.ble_tools = QWidget()
        ble_row = QHBoxLayout(self.ble_tools)
        ble_row.setContentsMargins(0,0,0,0)
        self.ble_test_button = self.button('ตรวจการส่ง Bluetooth',self.test_ble.emit)
        self.ble_settings_button = self.button('ตั้งค่า Bluetooth ของ Windows',self.open_bluetooth_settings)
        ble_row.addWidget(self.ble_test_button)
        ble_row.addWidget(self.ble_settings_button)
        ble_row.addStretch(1)
        layout.addWidget(self.ble_tools)
        self.usb_box=QGroupBox('ตัวส่ง Android ผ่าน USB')
        usb_form=QFormLayout(self.usb_box)
        self.usb_code=QLineEdit()
        self.usb_code.setReadOnly(True)
        self.usb_code.setPlaceholderText('กดเปิดรับ USB เพื่อสร้างรหัส')
        code_row=QHBoxLayout()
        code_row.addWidget(self.usb_code,1)
        self.copy_usb_button=self.button('คัดลอกรหัส USB',lambda:QApplication.clipboard().setText(self.usb_code.text()))
        code_row.addWidget(self.copy_usb_button)
        self.usb_code.setProperty('helpKey','รหัสตัวส่ง USB')
        usb_form.addRow('รหัสตัวส่ง USB',code_row)
        commands=QHBoxLayout()
        self.listen_button=self.button('เปิดรับ USB',self.listen_usb.emit)
        self.adb_button=self.button('ตั้งทาง USB (adb.exe)',self.pick_adb)
        commands.addWidget(self.listen_button);commands.addWidget(self.adb_button)
        usb_form.addRow(commands)
        self.usb_status=QLabel('รอมือถือ USB')
        self.usb_status.setProperty('helpKey','ตัวส่ง Android ผ่าน USB')
        usb_form.addRow(self.usb_status)
        layout.addWidget(self.usb_box)
        self.status = QLabel('ช่อง C พร้อมทดลองบนหน้าจอ')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.clock = QLabel('C 00:00 / —')
        self.clock.setProperty('helpKey','เวลาเล่น / เวลาเหลือ')
        layout.addWidget(self.clock)
        layout.addStretch()

        self.model.currentIndexChanged.connect(self.load_model)
        self.backend.currentIndexChanged.connect(self.backend_changed)
        self.source.currentIndexChanged.connect(self.source_changed)
        self.style.currentIndexChanged.connect(self.changed)
        for widget in (self.mode,*self.modes):
            widget.currentIndexChanged.connect(self.changed)
        for widget in (self.strength,self.middle,self.high,self.delay,self.duration):
            widget.valueChanged.connect(self.changed)
        self.sequence.editingFinished.connect(self.changed)
        self.load_model()

    def read_preference(self, key, default):
        try:
            return json.loads(self.preferences.value(key, json.dumps(default), type=str))
        except (TypeError, ValueError):
            return default

    def save_profiles(self):
        self.preferences.setValue('profiles/codes', json.dumps([self.model.itemText(i) for i in range(self.model.count())]))
        self.preferences.setValue('profiles/bindings', json.dumps(sorted(self.verified)))
        self.preferences.sync()

    def edit_model(self, rename):
        old = self.model.currentText() if rename else ''
        code, accepted = QInputDialog.getText(self, tr('แก้รหัส' if rename else 'เพิ่มรหัส'),
                                             tr('รหัสรุ่นตระกูล wbMSE'), text=old)
        code = code.strip().upper()
        if not accepted or (rename and code == old):
            return
        if not valid_model_code(code) or self.model.findText(code) >= 0:
            QMessageBox.warning(self, tr('รหัส Love Spouse'), tr('ใช้รหัสไม่ซ้ำ มีเฉพาะ A–Z, 0–9 หรือขีดกลาง สูงสุด 32 ตัว'))
            return
        if rename:
            settings = self.preferences.value(old, '{}', type=str)
            self.preferences.setValue(code, settings)
            self.preferences.remove(old)
            self.verified = {key for key in self.verified if key[0] != old}
            self.model.setItemText(self.model.currentIndex(), code)
        else:
            self.model.addItem(code)
            self.model.setCurrentIndex(self.model.count()-1)
        self.save_profiles()
        self.load_model()

    def delete_model(self):
        code = self.model.currentText()
        if not code or QMessageBox.question(self, tr('ลบรหัส'),
                f'{tr("ลบโปรไฟล์และการตั้งค่าของรหัสนี้หรือไม่")}\n{code}') != QMessageBox.StandardButton.Yes:
            return
        self.preferences.remove(code)
        self.verified = {key for key in self.verified if key[0] != code}
        self.model.removeItem(self.model.currentIndex())
        self.save_profiles()
        self.load_model()

    def unbind_model(self):
        self.verified.discard(self.selected_key())
        self.pending_probe = None
        self.save_profiles()
        self.refresh()

    @staticmethod
    def combo(values):
        combo=QComboBox()
        combo.addItems(values)
        return combo

    @staticmethod
    def spin(low, high, default, unit):
        spin=QSpinBox()
        spin.setRange(low,high)
        spin.setValue(default)
        spin.setSuffix(' '+unit)
        spin.setKeyboardTracking(False)
        return spin

    @staticmethod
    def button(name, callback):
        button=QPushButton(name)
        button.clicked.connect(callback)
        return button

    def settings(self):
        raw=self.sequence.text().strip()
        steps=[]
        if raw:
            try:
                for piece in raw.split(','):
                    level,duration=piece.split('@')
                    steps.append((int(level),int(duration)))
            except ValueError as error:
                raise ValueError('ลำดับ C ใช้รูปแบบ 40@2000, 70@1000, 0@1500') from error
        return LoveSettings(self.model.currentText(),FAMILY,SOURCES[self.source.currentIndex()],
                            self.both_modes[self.style.currentIndex()],self.mode.currentIndex()+1,
                            self.strength.value(),(self.middle.value(),self.high.value()),
                            tuple(combo.currentIndex()+1 for combo in self.modes),
                            self.delay.value(),self.duration.value(),tuple(steps)).validate()

    def load_model(self,*_):
        self.pending_probe=None
        model=self.model.currentText()
        if not model:
            self.refresh()
            return
        try:
            data=json.loads(self.preferences.value(model,'{}',type=str))
            config=LoveSettings(model,FAMILY,**data).validate()
        except (TypeError, ValueError):
            config=LoveSettings(model,FAMILY)
        self.loading=True
        try:
            self.source.setCurrentIndex(SOURCES.index(config.source))
            self.style.setCurrentIndex(self.both_modes.index(config.style))
            self.mode.setCurrentIndex(config.mode-1)
            self.strength.setValue(config.strength)
            self.middle.setValue(config.thresholds[0]);self.high.setValue(config.thresholds[1])
            for combo,mode in zip(self.modes,config.mapped_modes):
                combo.setCurrentIndex(mode-1)
            self.delay.setValue(config.delay_ms);self.duration.setValue(config.duration_ms)
            self.sequence.setText(', '.join(f'{level}@{duration}' for level,duration in config.sequence))
        finally:
            self.loading=False
        self.refresh()

    def source_changed(self,*_):
        if self.loading:return
        if self.source.currentIndex()>=2:
            self.style.setCurrentIndex(1)
        self.changed()

    def changed(self,*_):
        if self.loading:return
        self.refresh()
        if not self.model.currentText():return
        try:
            config=self.settings()
        except ValueError as error:
            self.status.setText(str(error))
            return
        data=asdict(config)
        del data['model'],data['family']
        self.preferences.setValue(config.model,json.dumps(data))
        self.settings_changed.emit(config)

    def selected_backend(self):
        return self.backend.currentIndex()==0

    def uses_phone(self):
        return self.backend.currentIndex()==2

    def backend_changed(self,*_):
        self.pending_probe=None
        self.refresh()

    def open_bluetooth_settings(self):
        QDesktopServices.openUrl(QUrl('ms-settings:bluetooth'))

    def show_ble_result(self, detail, message):
        text = tr(message)
        self.status.setText(f'{text} ({detail})' if detail else text)

    def pick_adb(self):
        if self.busy or self.active:return
        from shutil import which
        path=which('adb.exe')
        if not path:
            path,_=QFileDialog.getOpenFileName(self,tr('เลือก adb.exe จาก Platform-Tools'),'','adb (adb.exe)',
                                                options=QFileDialog.Option.DontUseNativeDialog)
        if path:
            self.setup_usb.emit(path)

    def set_usb_code(self, code):
        self.usb_code.setText(code)
        self.refresh()

    def set_usb_link(self, connected):
        self.usb_linked=connected
        self.usb_status.setText(tr('ตัวส่ง Android เชื่อมแล้ว' if connected else 'รอมือถือ USB'))
        if not connected:
            if self.pending_probe and self.pending_probe[1]==2:
                self.pending_probe=None
        self.refresh()

    def selected_key(self):
        return self.model.currentText(),self.backend.currentIndex()

    def ready_config(self):
        config=self.settings()
        simulated=self.selected_backend()
        if self.uses_phone() and not self.usb_linked:
            raise ValueError('รอแอปตัวส่ง Android เชื่อมผ่าน USB ก่อน')
        if not simulated and self.selected_key() not in self.verified:
            raise ValueError('ทดสอบสั่นและยืนยันว่าเครื่อง C หยุดจริงก่อนเล่น')
        return config,simulated,self.uses_phone()

    def linked_config(self):
        if self.link_enabled.isChecked() and self.source.currentIndex()!=0:
            return self.ready_config()
        return None

    def run_probe(self):
        config=LoveSettings(self.model.currentText(),FAMILY,duration_ms=1000)
        self.pending_probe=None
        self.status.setText(tr('กำลังทดสอบช่อง C'))
        self.start.emit(config,False,True,self.uses_phone())

    def confirm_probe(self):
        if self.pending_probe==self.selected_key():
            self.verified.add(self.pending_probe)
            self.pending_probe=None
            self.save_profiles()
            self.status.setText(tr('ผูกโปรไฟล์กับทางส่งนี้แล้ว'))
            self.refresh()

    def mark_probe(self, model, family):
        if family==FAMILY:
            self.pending_probe=(model,self.backend.currentIndex())
            self.status.setText(tr('ถ้าเครื่องสั่นแล้วหยุดจริง ให้กดยืนยัน'))
            self.refresh()

    def start_solo(self):
        try:
            config,simulated,via_phone=self.ready_config()
        except ValueError as error:
            self.status.setText(str(error))
            return
        self.start.emit(config,simulated,False,via_phone)

    def set_active(self, active):
        self.active=active
        if not active:
            self.clock.setText('C 00:00 / —')
        self.refresh()

    def tick(self, command, elapsed, remaining, simulated):
        elapsed=int(elapsed)
        remaining=int(remaining)
        self.clock.setText(f'C {elapsed//60:02}:{elapsed%60:02} / {remaining//60:02}:{remaining%60:02}')
        output=tr('หยุด') if not command else tr('รูปแบบ')+f' {command}'
        self.status.setText(f'C · {tr("จำลองช่อง C") if simulated else "BLE TX"} · {output}')

    def refresh(self,*_):
        active=self.active
        busy=self.busy
        solo=self.source.currentIndex()==0
        simulated=self.selected_backend()
        phone_ready=not self.uses_phone() or self.usb_linked
        self.usb_box.setVisible(self.uses_phone())
        self.ble_tools.setVisible(not simulated and not self.uses_phone())
        self.ble_test_button.setEnabled(not busy and not active)
        self.ble_settings_button.setEnabled(not busy and not active)
        self.listen_button.setEnabled(not busy and not active)
        self.adb_button.setEnabled(not busy and not active)
        self.copy_usb_button.setEnabled(bool(self.usb_code.text()))
        verified=simulated or self.selected_key() in self.verified
        has_code=bool(self.model.currentText())
        self.add_model.setEnabled(not active and not busy)
        self.rename_model.setEnabled(has_code and not active and not busy)
        self.remove_model.setEnabled(has_code and not active and not busy)
        for locked in (self.model,self.backend,self.source):
            locked.setEnabled(not active and not busy)
        self.link_enabled.setEnabled(not solo and not active and not busy)
        self.style.setEnabled(self.source.currentIndex()<2 and not busy)
        self.probe.setEnabled(has_code and not simulated and phone_ready and not active and not busy)
        self.confirm.setEnabled(not simulated and self.pending_probe==self.selected_key() and phone_ready and not active and not busy)
        self.unbind.setEnabled(self.selected_key() in self.verified and not active and not busy)
        self.play.setEnabled(has_code and solo and verified and phone_ready and not active and not busy)
        self.stop_button.setEnabled(active)
        self.context_changed.emit()
