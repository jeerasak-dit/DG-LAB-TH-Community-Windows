from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QGroupBox,QLabel,QPushButton,QCheckBox,QComboBox,QSpinBox
from axiom import NAMES,DEFAULT,validate,make_wave
from time_field import TimeField
from name_help import set_help
from help_details import DETAILS

HELP = {
 'Patterns':('เลือกคลื่นที่อนุญาตให้สุ่ม คลื่นใหม่และการตั้งค่ามีผลรอบถัดไป ไม่มีการดาวน์โหลดระหว่างเล่น','Choose the random pool. Changes apply next round. All patterns are offline.'),
 'Stimulation':('สุ่มเปอร์เซ็นต์ของระดับเป้าหมาย A/B เดิม ยังคงผ่านขีดจำกัด Windows Max A/B ใช้ค่าเดียวกับแผงล่าง','Random percentage of the existing A/B targets, bounded by Windows caps. Max A/B share the main targets.'),
 'Pulse feel':('เปลี่ยนคาบทุกจุดเป็นค่าคงที่ ไม่เปลี่ยนเวลารอบคลื่น Pattern’s own ใช้คาบต้นฉบับ','Override pulse period without changing pattern duration. Pattern’s own preserves the original periods.'),
 'Ramp':('เลือกเวลาเพิ่มหนึ่งระดับร่วมกับหน้าเล่น Gentle 50 ms, Medium 20 ms, Fast 10 ms ต่อระดับ หรือใช้ค่าที่ตั้งเอง ช่วงพักลดลงทันที','Shared rise time per level: Gentle 50 ms, Medium 20 ms, Fast 10 ms, or custom. Rest drops immediately.'),
 'Timing':('เริ่มเงียบ 5 s เล่นสุ่มตั้งแต่ 20 s ถึงเพดาน และพักตั้งแต่ 10 s ถึงเพดาน เวลารวมใช้หยุดอัตโนมัติในหน้าเล่น','5 s lead-in; random active 20 s to maximum, rest 10 s to maximum. Uses the main auto-stop duration.'),
 'A/B':('A เท่านั้น / เหมือนกัน / สลับช่องแต่ละรอบ / ต่างคลื่นพร้อมกัน เวลารอบร่วมกัน','A only / same / alternating rounds / different simultaneous patterns, sharing round timing.')}
for k,v in HELP.items():DETAILS['Axiom '+k]=v
for name in NAMES:
    w=make_wave(name)
    DETAILS['Axiom pattern '+name]=(f'{name}: วนคลื่น {len(w.frames)/10:g} s ต่อรอบ เลือกเพื่อรวมในกลุ่มสุ่ม Pulse feel เปลี่ยนคาบโดยคงลำดับระดับเดิม การเปลี่ยนมีผลรอบถัดไป',
        f'{name}: {len(w.frames)/10:g} s data loop. Include in the random pool; Pulse feel overrides periods, preserving the level envelope. Changes apply next round.')


from PySide6.QtWidgets import QLineEdit,QFrame
from PySide6.QtGui import QPainter,QPen,QPolygonF
from PySide6.QtCore import QPointF

class Spark(QWidget):
    def __init__(self,name):
        super().__init__()
        self.values=[a for f in make_wave(name).frames for a in f[4:]]
        self.setMinimumHeight(30)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(self.palette().link().color(),1.6))
        vals=self.values
        painter.drawPolyline(QPolygonF([QPointF(i*(self.width()-1)/(len(vals)-1),2+(100-a)*(self.height()-4)/100) for i,a in enumerate(vals)]))

class AxiomPanel(QWidget):
    def __init__(self, window, mode):
        super().__init__();self.window=window
        root=QVBoxLayout(self)
        from PySide6.QtWidgets import QSlider
        from PySide6.QtCore import Qt
        row=QHBoxLayout();root.addLayout(row)
        row.addWidget(QLabel(f'Axiom  ·  Offline    /    {len(NAMES)} built-in patterns'))
        row.addStretch()
        def section(title):
            box=QGroupBox(title);root.addWidget(box)
            layout=QHBoxLayout(box)
            return layout
        def field(layout,text,widget,key,slider=None):
            line=QHBoxLayout()
            caption=QLabel(text);line.addWidget(caption)
            if slider is not None:
                line.addWidget(slider,1);set_help(slider,key)
            line.addWidget(widget)
            for item in (widget,caption):
                set_help(item,key)
                if key in DETAILS:item.setToolTip('\n'.join(DETAILS[key]))
            layout.addLayout(line,1)
        def slide(w):
            bar=QSlider(Qt.Horizontal);bar.setRange(w.minimum(),w.maximum());bar.setValue(w.value())
            bar.valueChanged.connect(w.setValue);w.valueChanged.connect(bar.setValue)
            return bar
        def mirror(w,source):
            source.valueChanged.connect(w.setValue)
            w.valueChanged.connect(source.setValue)
            return w
        device=section('Device')
        self.maxima=[];self.bars=[]
        for ch,target in enumerate(window.targets):
            w=QSpinBox();w.setRange(0,target.maximum());w.setValue(target.value());w.setKeyboardTracking(False)
            bar=slide(w);mirror(w,target)
            window.limits[ch].valueChanged.connect(w.setMaximum)
            window.limits[ch].valueChanged.connect(bar.setMaximum)
            self.maxima.append(w);self.bars.append(bar)
            field(device,'Max '+'AB'[ch],w,'ระดับเป้าหมาย',bar)
        self.ramp=QComboBox();self.ramp.addItems(['กำหนดเอง','Gentle','Medium','Fast'])
        self.ramp.currentIndexChanged.connect(lambda i:window.ramp.setValue((window.ramp.value(),50,20,10)[i]))
        window.ramp.valueChanged.connect(self.ramp_changed)
        self.ramp_changed()
        field(device,'Ramp',self.ramp,'Axiom Ramp')
        self.ramp_time=mirror(TimeField(1,60000,window.ramp.value()),window.ramp)
        device.addWidget(set_help(self.ramp_time,'เวลาเพิ่ม 1 ระดับ'))
        stim=section('Stimulation')
        self.low=QSpinBox();self.high=QSpinBox()
        for w,v in ((self.low,30),(self.high,70)):w.setRange(5,100);w.setValue(v);w.setSuffix(' %')
        self.feel=QComboBox();self.feel.addItems(["Pattern’s own",'Buzz · 10 ms','Smooth · 20 ms','Deep · 30 ms','Deeper · 45 ms'])
        self.bmode=QComboBox();self.bmode.addItems(['เฉพาะ A','A+B เหมือนกัน','A/B สลับรอบ','A+B ต่างคลื่น'])
        self.low.valueChanged.connect(lambda v:self.high.setValue(max(v,self.high.value())))
        self.high.valueChanged.connect(lambda v:self.low.setValue(min(v,self.low.value())))
        for text,w in [('ต่ำ',self.low),('สูง',self.high)]:
            field(stim,text,w,'Axiom Stimulation',slide(w))
        field(stim,'Pulse feel',self.feel,'Axiom Pulse feel')
        self.use_b=QCheckBox('ใช้ช่อง B');set_help(self.use_b,'Axiom A/B')
        self.last_b=1
        def sync_b(index):
            if index:self.last_b=index
            self.use_b.setChecked(bool(index))
        self.bmode.currentIndexChanged.connect(sync_b)
        self.use_b.toggled.connect(lambda checked:self.bmode.setCurrentIndex(self.last_b if checked else 0))
        stim.addWidget(self.use_b);stim.addWidget(set_help(self.bmode,'Axiom A/B'))
        timing=section('Timing')
        self.length=QComboBox()
        for minutes in (5,10,15,20,30,45,60):
            self.length.addItem(f'{minutes} min',minutes*60000)
        self.length.addItem('กำหนดเอง',None)
        self.session=mirror(TimeField(1,3600000,window.duration.value(),step=1000),window.duration)
        self.session.units.setCurrentIndex(0)
        def length_changed(value):
            index=self.length.findData(value)
            self.length.setCurrentIndex(index if index>=0 else self.length.count()-1)
        self.session.valueChanged.connect(length_changed);length_changed(self.session.value())
        self.length.activated.connect(lambda i:self.session.setValue(self.length.itemData(i) or self.session.value()))
        timing.addWidget(set_help(self.length,'หยุดอัตโนมัติหลัง'))
        field(timing,'หยุดอัตโนมัติหลัง',self.session,'หยุดอัตโนมัติหลัง')
        self.active=TimeField(20000,300000,180000);self.rest=TimeField(10000,300000,120000)
        for text,w in [('เล่นไม่เกิน',self.active),('พักไม่เกิน',self.rest)]:
            w.units.setCurrentIndex(0)
            bar=slide(w);bar.setSingleStep(1000);bar.setPageStep(10000)
            field(timing,text,w,'Axiom Timing',bar)
        group=QGroupBox('Patterns');set_help(group,'Axiom Patterns');root.addWidget(group,1)
        left=QVBoxLayout(group)
        filters=QHBoxLayout();left.addLayout(filters)
        self.search=QLineEdit();self.search.setPlaceholderText('ค้นหา / Search');self.search.setClearButtonEnabled(True)
        self.category=QComboBox();self.category.addItems(['ทั้งหมด','พื้นฐาน','เลือกแล้ว'])
        filters.addWidget(self.search,1);filters.addWidget(self.category)
        self.grid=QGridLayout();left.addLayout(self.grid,1)
        self.patterns={};self.tiles={};self.page=0
        for name in NAMES:
            tile=QFrame();tile.setFrameShape(QFrame.StyledPanel);box=QVBoxLayout(tile)
            cb=QCheckBox(name);cb.setChecked(True);set_help(cb,'Axiom pattern '+name);cb.setToolTip(DETAILS['Axiom pattern '+name][0])
            self.patterns[name]=cb;self.tiles[name]=tile;box.addWidget(cb);box.addWidget(Spark(name),1)
            cb.toggled.connect(self.selection_changed)
        actions=QHBoxLayout();left.addLayout(actions)
        self.prev=QPushButton('‹');self.next=QPushButton('›');self.counter=QLabel()
        actions.addWidget(self.prev);actions.addWidget(self.counter,1);actions.addWidget(self.next)
        self.prev.clicked.connect(lambda:self.show_page(self.page-1))
        self.next.clicked.connect(lambda:self.show_page(self.page+1))
        self.category.currentIndexChanged.connect(lambda:self.show_page(0))
        self.search.textChanged.connect(lambda:self.show_page(0))
        self.show_page(0)
        for text,value in [('เลือกทั้งหมด',True),('ล้างการเลือก',False)]:
            b=QPushButton(text);b.clicked.connect(lambda _,v=value:[c.setChecked(v) for c in self.patterns.values()]);actions.addWidget(b)
        actions=QHBoxLayout();row.addLayout(actions)
        use=QPushButton('ใช้โหมด Axiom');use.clicked.connect(lambda:window.play_mode.setCurrentIndex(mode));actions.addWidget(use)
        helpbutton=QPushButton('Help · Axiom');actions.addWidget(helpbutton)
        from PySide6.QtWidgets import QMessageBox
        helpbutton.clicked.connect(lambda:QMessageBox.information(self,'Axiom','\n\n'.join(k+'\n'+v[0]+'\n'+v[1] for k,v in HELP.items())))
        self.status=QLabel('ตั้งเป้าหมาย A/B → ใช้โหมด Axiom → เริ่มเล่น');root.addWidget(self.status)
        root.addWidget(QLabel('การเปลี่ยนคลื่นมีผลรอบถัดไป • STOP / Mute / ขีดจำกัด Windows ยังทำงาน'))
        self.live=QLabel();row.insertWidget(1,self.live)
        from PySide6.QtCore import QTimer
        self.clock=QTimer(self);self.clock.timeout.connect(self.live_status);self.clock.start(250)

    def live_status(self):
        if self.isVisible():
            self.live.setText('     '.join(f'{ch}   {w.text()}' for ch,w in zip('AB',self.window.command_labels))+'      '+self.window.footer_time.text())

    def selection_changed(self,*_):
        if self.category.currentIndex()==2:self.show_page(self.page)
        else:self.update_counter()

    def update_counter(self):
        self.counter.setText(f'{self.page+1} / {self.pages}     ·     ✓ {sum(c.isChecked() for c in self.patterns.values())} / {len(NAMES)}')

    def show_page(self,page):
        mode=self.category.currentIndex();query=self.search.text().strip().casefold()
        names=[n for i,n in enumerate(NAMES) if query in n.casefold() and (mode==0 or mode==1 and i<8 or mode==2 and self.patterns[n].isChecked())]
        self.pages=max(1,(len(names)+7)//8);self.page=max(0,min(page,self.pages-1))
        for tile in self.tiles.values():self.grid.removeWidget(tile);tile.hide()
        for i,name in enumerate(names[self.page*8:self.page*8+8]):
            tile=self.tiles[name];self.grid.addWidget(tile,i//4,i%4);tile.show()
        self.prev.setEnabled(self.page>0);self.next.setEnabled(self.page+1<self.pages);self.update_counter()

    def ramp_changed(self,*_):
        self.ramp.blockSignals(True)
        self.ramp.setCurrentIndex({50:1,20:2,10:3}.get(self.window.ramp.value(),0))
        self.ramp.blockSignals(False)

    def options(self):
        return validate(dict(patterns=[n for n,c in self.patterns.items() if c.isChecked()],low=self.low.value(),high=self.high.value(),
                    feel=(0,10,20,30,45)[self.feel.currentIndex()],bmode=self.bmode.currentIndex(),active=self.active.value(),rest=self.rest.value()))

    def restore(self,o):
        o=validate(o)
        for n,c in self.patterns.items():c.setChecked(n in o['patterns'])
        self.low.setValue(o['low']);self.high.setValue(o['high']);self.feel.setCurrentIndex((0,10,20,30,45).index(o['feel']))
        self.bmode.setCurrentIndex(o['bmode']);self.active.setValue(o['active']);self.rest.setValue(o['rest'])

