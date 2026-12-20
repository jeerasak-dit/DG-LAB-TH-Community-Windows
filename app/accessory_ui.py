"""Compact device tabs for the documented DG-LAB accessories."""

from PySide6.QtCore import QSettings, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
    QLabel, QPushButton, QSpinBox, QStackedWidget, QTabWidget, QVBoxLayout, QWidget,
)

from accessory_control import OpossumSettings, PawRoute
from appearance import tr
from time_field import TimeField


COLORS = ('ปิดไฟ','สีเหลือง','สีแดง','สีม่วง','สีน้ำเงิน','สีฟ้า','สีเขียว','สีขาว')


def spin(low, high, default=0):
    control = QSpinBox()
    control.setRange(low,high)
    control.setValue(default)
    control.setKeyboardTracking(False)
    return control


def pressure(default):
    control = QDoubleSpinBox()
    control.setRange(-50,100)
    control.setDecimals(1)
    control.setValue(default)
    control.setSuffix(' kPa')
    control.setKeyboardTracking(False)
    return control


def combo(items):
    control = QComboBox()
    control.addItems(items)
    return control


def field(form, title, widget):
    widget.setProperty('helpKey', title)
    form.addRow(title,widget)
    return widget


def text(value):
    control = QLabel(value)
    control.setTextFormat(Qt.TextFormat.PlainText)
    control.setWordWrap(True)
    return control


def panel(parent, title):
    box = QGroupBox(title)
    parent.addWidget(box,1)
    form = QFormLayout(box)
    form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
    return form


class AccessoryPanel(QWidget):
    action = Signal(str,str,object)

    def __init__(self, kind, name, intro):
        super().__init__()
        self.kind = kind
        self.connected = False
        self.busy = False
        self.preferences = QSettings('LocalTools',f'DGLAB-{kind}')
        self.root = QVBoxLayout(self)
        header = QLabel(name)
        header.setObjectName('title')
        self.root.addWidget(header)
        self.root.addWidget(text(intro))
        row = QHBoxLayout()
        self.root.addLayout(row)
        self.devices = combo(())
        row.addWidget(self.devices,1)
        self.scan = self.button('ค้นหา Bluetooth',lambda:self.do('scan'),row)
        self.connect = self.button('เชื่อมเครื่องที่เลือก',lambda:self.do('connect',self.devices.currentIndex()),row)
        self.reconnect = self.button('เชื่อมเครื่องล่าสุด',lambda:self.do('latest',self.preferences.value('last','',type=str)),row)
        self.disconnect = self.button('ตัดการเชื่อมต่อ',lambda:self.do('disconnect'),row)
        self.devices.currentIndexChanged.connect(self.refresh)
        self.link = text('ยังไม่ได้เชื่อมต่อ')
        self.notice = text('')
        self.notice.hide()
        self.root.addWidget(self.link)
        self.root.addWidget(self.notice)
        self.tabs = QTabWidget()
        self.root.addWidget(self.tabs,1)

    def do(self, action, value=None):
        self.notice.clear()
        self.notice.hide()
        self.action.emit(self.kind,action,value)

    @staticmethod
    def button(title, callback, container):
        control = QPushButton(title)
        control.clicked.connect(callback)
        if isinstance(container,QFormLayout):
            container.addRow(control)
        else:
            container.addWidget(control)
        return control

    def add_tab(self, title):
        page = QWidget()
        self.tabs.addTab(page,title)
        return QVBoxLayout(page)

    def remember(self, fields):
        for name,control in fields.items():
            if isinstance(control,QComboBox):
                control.setCurrentIndex(min(control.count()-1,max(0,self.preferences.value(name,control.currentIndex(),type=int))))
                control.currentIndexChanged.connect(lambda value,key=name:self.preferences.setValue(key,value))
            elif isinstance(control,(QSpinBox,QDoubleSpinBox,TimeField)):
                target = int if isinstance(control,(QSpinBox,TimeField)) else float
                control.setValue(self.preferences.value(name,control.value(),type=target))
                control.valueChanged.connect(lambda value,key=name:self.preferences.setValue(key,value))
            elif isinstance(control,QCheckBox):
                control.setChecked(self.preferences.value(name,control.isChecked(),type=bool))
                control.toggled.connect(lambda value,key=name:self.preferences.setValue(key,value))

    def refresh(self,*_):
        self.scan.setEnabled(not self.busy)
        self.connect.setEnabled(not self.busy and self.devices.currentIndex()>=0)
        self.reconnect.setEnabled(not self.busy and bool(self.preferences.value('last','')))
        self.disconnect.setEnabled(not self.busy and self.connected)

    def receive(self, kind, data):
        if kind=='devices':
            addresses,old = data
            self.devices.clear()
            self.devices.addItems(addresses)
            if old:
                self.notice.setText(tr('พบ PawPrint V1.0 โปรโตคอลหน้านี้ใช้กับ V1.1'))
            elif not addresses:
                self.notice.setText(tr('ไม่พบอุปกรณ์รุ่นที่รองรับ'))
        elif kind=='link':
            self.connected = data is not None
            if data:
                self.preferences.setValue('last',data)
            self.link.setText(f'{tr("เชื่อมต่อแล้ว")} · {data}' if data else tr('ยังไม่ได้เชื่อมต่อ'))
        elif kind=='notice':
            self.notice.setText(str(data))
        if kind in ('devices','link','notice'):
            self.notice.setVisible(bool(self.notice.text()))
            self.refresh()


class OpossumPanel(AccessoryPanel):
    def __init__(self):
        super().__init__('opossum','Opossum','Opossum V1 · เปิดอุปกรณ์ แล้วกดปุ่มเปิดเครื่อง 5 ครั้งหากค้นหาไม่พบ')
        self.playing = False
        self.library = []
        configure = self.add_tab('เล่นและทำงานร่วมกัน')
        columns = QHBoxLayout()
        configure.addLayout(columns)
        channels = panel(columns,'ตัวสั่น A/B')
        sync = panel(columns,'แหล่งควบคุมและเวลา')
        self.levels = [field(channels,f'ระดับตัวสั่น {ch}',spin(0,200,10)) for ch in 'AB']
        self.pulses = [field(channels,f'สเกลพัลส์ {ch} (%)',spin(0,100,40)) for ch in 'AB']
        self.waves = [field(channels,f'คลื่นตัวสั่น {ch}',combo(('คงที่',))) for ch in 'AB']
        for selector in self.waves:
            selector.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            selector.setMinimumContentsLength(12)
        self.source = field(sync,'แหล่งควบคุม Opossum',combo(('ปรับเอง','ตามเอาต์พุต COYOTE','ใช้แรงดัน Civet','ตามเหตุการณ์ PawPrint')))
        self.duration = field(sync,'เวลาทำงาน Opossum',TimeField(100,3600000,60000,step=1000))
        self.low = field(sync,'Civet กลับมาเล่นที่หรือต่ำกว่า',pressure(15))
        self.high = field(sync,'Civet พักที่หรือสูงกว่า',pressure(17))
        self.event_id = field(sync,'หมายเลขเหตุการณ์ (0 = ทุกเหตุการณ์)',spin(0,24))
        self.sent = field(sync,'เอาต์พุต Opossum ล่าสุด',text('—'))
        action_row = QHBoxLayout()
        configure.addLayout(action_row)
        self.play = self.button('เริ่ม / ใช้ค่า Opossum',self.play_action,action_row)
        self.stop = self.button('หยุด Opossum',lambda:self.do('stop'),action_row)
        configure.addStretch()

        state = self.add_tab('สถานะและปุ่ม')
        metrics = panel(state,'ข้อมูลจาก Opossum')
        self.battery = field(metrics,'แบตเตอรี่',text('—'))
        self.actual = field(metrics,'ระดับที่เครื่องรายงาน A/B',text('—'))
        self.buttons = field(metrics,'ปุ่มที่กดและลำดับรายงาน',text('—'))
        self.reports = field(metrics,'รายงานปุ่มกด/ปล่อย',QCheckBox())
        self.reports.setChecked(True)
        self.report_apply = self.button('ส่งการตั้งค่ารายงานปุ่ม',lambda:self.do('reports',self.reports.isChecked()),metrics)
        self.home = field(metrics,'ให้ HOME หยุดทุกอุปกรณ์',QCheckBox())
        self.home.toggled.connect(lambda value:self.do('home',value))
        state.addStretch()
        self.remember({'levelA':self.levels[0],'levelB':self.levels[1],'pulseA':self.pulses[0],
                       'pulseB':self.pulses[1],'source':self.source,'duration':self.duration,
                       'low':self.low,'high':self.high,'event':self.event_id})
        self.source.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def set_waves(self,waves):
        self.library = list(waves)
        for selector in self.waves:
            previous = selector.currentData()
            selector.clear()
            selector.addItem(tr('คงที่'))
            for wave in self.library:
                selector.addItem(wave.name,wave.name)
            selector.setCurrentIndex(max(0,selector.findData(previous)))

    def play_action(self):
        names = [selector.currentData() for selector in self.waves]
        waves = tuple(next((wave for wave in self.library if wave.name==name), None) for name in names)
        self.do('play',OpossumSettings(('manual','coyote','civet','paw')[self.source.currentIndex()],
                tuple(control.value() for control in self.levels),
                tuple(control.value() for control in self.pulses),
                self.duration.value(),self.low.value(),self.high.value(),self.event_id.value(),waves))

    def refresh(self,*args):
        super().refresh(*args)
        self.play.setEnabled(self.connected and not self.busy)
        self.stop.setEnabled(self.playing)
        self.report_apply.setEnabled(self.connected and not self.busy)
        self.home.setEnabled(self.connected and not self.busy)
        source = self.source.currentIndex()
        self.low.setEnabled(source==2)
        self.high.setEnabled(source==2)
        self.event_id.setEnabled(source==3)
        for selector in self.waves:
            selector.setEnabled(source!=1)

    def receive(self, kind, data):
        if kind=='battery':
            self.battery.setText(f'{data}%')
        elif kind=='levels':
            self.actual.setText(f'A {data[0]}   B {data[1]}')
        elif kind=='buttons':
            number, names = data
            self.buttons.setText(f'#{number} · {", ".join(names) or "—"}')
        elif kind=='playing':
            self.playing = data
            self.refresh()
        elif kind=='output':
            (a,b),remaining = data
            self.sent.setText(f'A {a}   B {b}  ·  {remaining:.1f} s')
        elif kind=='link' and data is None:
            for label in (self.battery,self.actual,self.buttons,self.sent):
                label.setText('—')
        super().receive(kind,data)


class PawPanel(AccessoryPanel):
    def __init__(self):
        super().__init__('paw','PawPrint','PawPrint V1.1 · เปิดเครื่องแล้วกดปุ่มค้างจนไฟไหล่สลับขาวและน้ำเงิน')
        self.fields = {}
        self.armed = False
        live = self.add_tab('ข้อมูลและไฟ')
        columns = QHBoxLayout()
        live.addLayout(columns)
        reading = panel(columns,'ข้อมูลสด PawPrint')
        self.battery = field(reading,'แบตเตอรี่',text('—'))
        self.indicator = field(reading,'สีไฟหลักที่เครื่องรายงาน',text('—'))
        self.sample = field(reading,'ปุ่ม ความเร่ง มุม และแรงดัน',text('—'))
        self.event_value = field(reading,'เหตุการณ์และพารามิเตอร์ล่าสุด',text('—'))
        self.detected = field(reading,'ผลตรวจมุมอัตโนมัติ',text('—'))
        self.reset = self.button('รีเซ็ตพารามิเตอร์ PawPrint',lambda:self.do('reset'),reading)
        self.detect = self.button('ตรวจมุม XYZ อัตโนมัติ',lambda:self.do('detect'),reading)
        lights = panel(columns,'ไฟไหล่ PawPrint')
        self.light_a = self.add(lights,'lightA','สีไฟที่หนึ่ง',combo(COLORS))
        self.light_b = self.add(lights,'lightB','สีไฟที่สอง',combo(COLORS))
        self.light_mode = self.add(lights,'lightMode','การกะพริบ',combo(('ติดค้าง','ช้า','เร็ว','หยุดกะพริบ')))
        self.send_lights = self.button('ส่งค่าไฟไหล่',self.apply_lights,lights)
        live.addStretch()

        trigger = self.add_tab('ตั้งค่าทริกเกอร์')
        choices = QFormLayout()
        trigger.addLayout(choices)
        self.color = self.add(choices,'color','สีไฟหลัก PawPrint',combo(COLORS[1:7]))
        self.mode = self.add(choices,'mode','โหมด PawPrint',combo(('ไม่ใช้ทริกเกอร์','สุ่มทดสอบการตอบสนอง','สุ่มตามความน่าจะเป็น',
                            'ตรวจแรงดันภายนอก','กด/ปล่อย และความเร่ง/มุม','รายงานเซ็นเซอร์สด D0')))
        self.mode_stack = QStackedWidget()
        trigger.addWidget(self.mode_stack,1)
        for make in (self.no_trigger,self.random_settings,self.probability,self.voltage,self.press_motion,self.raw):
            item = QWidget()
            self.mode_stack.addWidget(item)
            make(QVBoxLayout(item))
        self.mode.currentIndexChanged.connect(self.mode_stack.setCurrentIndex)
        self.apply_trigger = self.button('ส่งค่าทริกเกอร์ PawPrint',self.apply_config,trigger)

        route_page = self.add_tab('การทำงานร่วมกัน')
        route_form = panel(route_page,'กติกา PawPrint ใน Windows')
        route_page.addWidget(text('ทริกเกอร์พักหรือหยุดการเล่นที่เริ่มไว้แล้ว กำหนดให้ใช้แรงดัน Civet เป็นเงื่อนไขเพิ่มได้'))
        self.rule_event = self.add(route_form,'ruleEvent','หมายเลขเหตุการณ์ (0 = ทุกเหตุการณ์)',spin(0,24))
        self.rule_gate = self.add(route_form,'ruleGate','เงื่อนไขจาก Civet',combo(('ไม่ใช้เงื่อนไข','แรงดันไม่เกินเกณฑ์','แรงดันถึงหรือเกินเกณฑ์')))
        self.rule_threshold = self.add(route_form,'ruleThreshold','เกณฑ์แรงดัน Civet',pressure(17))
        self.gate_a = self.add(route_form,'gateA','พัก COYOTE ช่อง A',QCheckBox())
        self.gate_b = self.add(route_form,'gateB','พัก COYOTE ช่อง B',QCheckBox())
        self.gate_opp = self.add(route_form,'gateOpp','พัก Opossum',QCheckBox())
        self.stop_all = self.add(route_form,'stopAll','หยุดทุกอุปกรณ์เมื่อเริ่มเหตุการณ์',QCheckBox())
        self.rule_status = field(route_form,'สถานะกติกา',text('ยังไม่ได้เปิดกติกา'))
        actions = QHBoxLayout()
        route_page.addLayout(actions)
        self.arm = self.button('เปิด / ใช้กติกา PawPrint',self.apply_rule,actions)
        self.disarm = self.button('ปิดกติกา PawPrint',lambda:self.do('route',None),actions)
        route_page.addStretch()
        self.remember(self.fields)
        self.mode_stack.setCurrentIndex(self.mode.currentIndex())
        self.refresh()

    def add(self,form,key,title,control):
        self.fields[key] = field(form,title,control)
        return control

    def range_fields(self,form,prefix):
        for suffix,title in (('rise','เวลาที่พารามิเตอร์เพิ่ม (รหัส)'),('minus','ลดเมื่อยกเลิก'),
                             ('fall','เวลาที่พารามิเตอร์ลด (รหัส)'),('plus','เพิ่มเมื่อเริ่ม')):
            self.add(form,prefix+suffix,title,spin(0,120 if suffix in ('rise','fall') else 255))

    @staticmethod
    def no_trigger(page):
        page.addWidget(text('เชื่อมต่อโดยยังไม่เปิดทริกเกอร์'))
        page.addStretch()

    @staticmethod
    def raw(page):
        page.addWidget(text('รายงานปุ่ม ความเร่ง มุม XYZ และแรงดันทุก 100 ms ใช้เลขเหตุการณ์ 0 ในกติกาเพื่อให้กดปุ่มได้'))
        page.addStretch()

    def random_settings(self,page):
        row = QHBoxLayout()
        page.addLayout(row)
        timing = panel(row,'สุ่มทดสอบการตอบสนอง')
        self.add(timing,'randomEvent','หมายเลขเหตุการณ์',spin(1,24,7))
        self.add(timing,'randomLow','หน่วงไฟเขียวต่ำสุด (s)',spin(1,65535,30))
        self.add(timing,'randomHigh','หน่วงไฟเขียวสูงสุด (s)',spin(1,65535,50))
        self.add(timing,'randomReaction','เวลาตอบสนอง (s)',spin(1,65535,10))
        self.range_fields(panel(row,'พารามิเตอร์ PawPrint'),'random')
        page.addStretch()

    def probability(self,page):
        grid = QGridLayout()
        page.addLayout(grid)
        headings = ('รายการ','หมายเลขเหตุการณ์','ความน่าจะเป็น (%)')
        for block in range(2):
            for column,title in enumerate(headings):
                grid.addWidget(text(title),0,block*3+column)
        for index in range(6):
            event = self.fields[f'pEvent{index}'] = spin(0,24)
            probability = QDoubleSpinBox()
            probability.setRange(0,100)
            probability.setDecimals(1)
            probability.setSingleStep(.5)
            probability.setKeyboardTracking(False)
            self.fields[f'pChance{index}'] = probability
            row,offset = index%3+1,index//3*3
            grid.addWidget(QLabel(str(index+1)),row,offset)
            for column,control,key in ((1,event,'หมายเลขเหตุการณ์'),(2,probability,'ความน่าจะเป็น (%)')):
                control.setProperty('helpKey',key)
                grid.addWidget(control,row,offset+column)
        form = QFormLayout()
        page.addLayout(form)
        self.add(form,'cool','พักระหว่างการกด (s)',spin(0,65535))
        page.addStretch()

    def voltage(self,page):
        form = panel(page,'ตรวจแรงดันภายนอก')
        self.add(form,'voltEvent','หมายเลขเหตุการณ์',spin(1,24,7))
        self.add(form,'voltPull','ตัวต้านทาน Pull-up',combo(('เปิด Pull-up','อิมพีแดนซ์สูง')))
        for key,title,value in (('voltLow','ขอบแรงดันต่ำ (รหัส 0–255)',152),
                                ('voltHigh','ขอบแรงดันสูง (รหัส 0–255)',208),
                                ('voltRange','ช่วงแมปแรงดัน (รหัส 0–255)',88)):
            self.add(form,key,title,spin(0,255,value))
        page.addWidget(text('ช่วงอ่าน 0–2.10 V · ห้ามเกิน 3.0 V · ห้ามชาร์จขณะใช้โหมดนี้ และต่อให้ถูกขั้ว'))
        page.addStretch()

    def press_motion(self,page):
        row = QHBoxLayout()
        page.addLayout(row)
        press = panel(row,'กด/ปล่อย')
        self.add(press,'pEvent','หมายเลขเหตุการณ์ (0 = ปิด)',spin(0,24))
        self.add(press,'pRelease','ให้ทริกเกอร์เมื่อ',combo(('กด','ปล่อย')))
        self.range_fields(press,'press')
        motion = panel(row,'ความเร่งหรือมุม')
        self.add(motion,'mEvent','หมายเลขเหตุการณ์ (0 = ปิด)',spin(0,24))
        mode = self.add(motion,'mMode','ชนิดการวัด',combo(('ความเร่ง','มุม XYZ')))
        self.add(motion,'mActive','หน่วงเปิด (หน่วย 100 ms)',spin(0,7))
        self.add(motion,'mInactive','หน่วงปิด (หน่วย 100 ms)',spin(0,7))
        self.add(motion,'mScale','ช่วงแมปพารามิเตอร์',spin(0,255,100))
        stack = QStackedWidget()
        motion.addRow(stack)
        acceleration = QWidget()
        form = QFormLayout(acceleration)
        self.add(form,'mAbove','เปรียบเทียบกับเกณฑ์',combo(('ต่ำกว่า','สูงกว่า')))
        self.add(form,'mLevel','เกณฑ์ความเร่ง',spin(0,400,100))
        stack.addWidget(acceleration)
        angles = QWidget()
        form = QFormLayout(angles)
        for axis in 'XYZ':
            limits = QHBoxLayout()
            a = self.fields[axis+'Low'] = spin(-128,127,-128)
            b = self.fields[axis+'High'] = spin(-128,127,127)
            a.setProperty('helpKey','ขอบเขตมุม XYZ')
            b.setProperty('helpKey','ขอบเขตมุม XYZ')
            limits.addWidget(a)
            limits.addWidget(b)
            form.addRow(axis,limits)
        stack.addWidget(angles)
        mode.currentIndexChanged.connect(stack.setCurrentIndex)
        page.addStretch()

    def values(self, *keys):
        slots = [self.fields[key] for key in keys]
        return tuple(control.currentIndex() if isinstance(control,QComboBox) else control.value() for control in slots)

    def apply_lights(self):
        first, second, mode = self.values('lightA','lightB','lightMode')
        self.do('lights',(first,second if mode else None,mode))

    def apply_config(self):
        mode = (0,3,4,15,5,0xd0)[self.mode.currentIndex()]
        settings = ()
        if mode==3:
            settings = self.values('randomEvent','randomLow','randomHigh','randomReaction','randomrise','randomminus','randomfall','randomplus')
        elif mode==4:
            slots = [(self.fields[f'pEvent{i}'].value(),round(self.fields[f'pChance{i}'].value()*2)) for i in range(6)]
            settings = slots,self.fields['cool'].value()
        elif mode==15:
            settings = self.values('voltEvent','voltPull','voltLow','voltHigh','voltRange')
        elif mode==5:
            options = self.values('pEvent','pRelease','mMode','mActive','mInactive','pressrise','pressminus','pressfall','pressplus','mEvent')
            threshold = self.values(*(axis+bound for axis in 'XYZ' for bound in ('Low','High'))) if options[2] else self.values('mAbove','mLevel')
            settings = (*options,threshold,self.fields['mScale'].value())
        self.do('config',(self.color.currentIndex()+1,mode,settings))

    def apply_rule(self):
        yes = lambda key:self.fields[key].isChecked()
        self.do('route',PawRoute(self.rule_event.value(),(yes('gateA'),yes('gateB')),
                                yes('gateOpp'),yes('stopAll'),self.rule_gate.currentIndex(),self.rule_threshold.value()))

    def refresh(self,*args):
        super().refresh(*args)
        for control in (self.reset,self.detect,self.send_lights,self.apply_trigger,self.arm):
            control.setEnabled(self.connected and not self.busy)
        self.disarm.setEnabled(self.armed and not self.busy)

    def receive(self, kind, data):
        if kind=='battery':
            self.battery.setText(f'{data}%')
        elif kind=='indicator':
            self.indicator.setText(tr(COLORS[data]) if 0<=data<len(COLORS) else str(data))
        elif kind=='sample':
            down,a,x,y,z,voltage,seq = data
            state = tr('กด' if down else 'ปล่อย')
            self.sample.setText(f'#{seq} · {state} · {a} · XYZ {x}, {y}, {z} · {voltage:.2f} V')
        elif kind=='trigger':
            header,event,parameter = data
            self.event_value.setText(f'{header:02X} · #{event} · {parameter if parameter is not None else "—"}')
        elif kind=='angles':
            self.detected.setText(' / '.join(f'{axis} {data[i*2]}…{data[i*2+1]}' for i,axis in enumerate('XYZ')))
            for axis in 'XYZ':
                i = 'XYZ'.index(axis)*2
                self.fields[axis+'Low'].setValue(data[i])
                self.fields[axis+'High'].setValue(data[i+1])
        elif kind=='route':
            self.armed = data
            self.rule_status.setText(tr('เปิดกติกาแล้ว' if data else 'ยังไม่ได้เปิดกติกา'))
            self.refresh()
        elif kind=='link' and data is None:
            for label in (self.battery,self.indicator,self.sample,self.event_value,self.detected):
                label.setText('—')
        super().receive(kind,data)
