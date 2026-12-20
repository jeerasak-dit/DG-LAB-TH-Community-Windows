from PySide6.QtWidgets import QWidget,QVBoxLayout,QFormLayout,QComboBox,QDoubleSpinBox,QSpinBox,QPushButton,QFileDialog,QLabel,QCheckBox,QGroupBox,QHBoxLayout,QProgressBar
from time_field import TimeField
from audio_control import AudioSource,Mapping

class AudioPanel(QWidget):
    def __init__(self):
        super().__init__();layout=QVBoxLayout(self)
        title=QLabel('เสียงสด / ไฟล์เสียง → คลื่น A/B');title.setObjectName('title');layout.addWidget(title)
        help=QLabel('เลือกแหล่งเสียง แล้วใช้โหมดเสียงที่หน้าเล่น • เสียงปรับระดับพัลส์ภายในคลื่นที่เลือก ไม่เพิ่มระดับกำลังช่องเกินเป้าหมาย\nเสียงเงียบตัดพัลส์เป็นศูนย์ • ไฟล์จบหรือข้อมูลเสียงขาดจะหยุด • ไมโครโฟนเปิดเฉพาะตอนเริ่มเล่น');help.setWordWrap(True);layout.addWidget(help)
        form=QFormLayout();layout.addLayout(form)
        self.use_button=QPushButton('ใช้โหมดเสียง');form.addRow(self.use_button)
        self.mode=QComboBox();self.mode.addItems(['ปิด — เล่นคลื่นตามปกติ','เสียงสดจากอุปกรณ์รับเสียง','ไฟล์เสียง','เสียงจาก Windows (Loopback)']);form.addRow('แหล่งเสียง',self.mode)
        self.device=QComboBox();form.addRow('อุปกรณ์รับเสียง',self.device)
        refresh=QPushButton('ค้นหาอุปกรณ์เสียง');refresh.clicked.connect(self.refresh_devices);form.addRow(refresh)
        self.filename=None;self.filelabel=QLabel('ยังไม่ได้เลือกไฟล์');self.filelabel.setWordWrap(True)
        choose=QPushButton('เลือก WAV / FLAC / OGG / MP3');choose.clicked.connect(self.choose_file);form.addRow(choose,self.filelabel)
        self.monitor=QCheckBox('เปิดเสียงไฟล์ออกลำโพงขณะเล่น');form.addRow(self.monitor)
        self.meters=[];self.fields=[];row=QHBoxLayout();layout.addLayout(row)
        for ch in 'AB':
            box=QGroupBox('แมปช่อง '+ch);f=QFormLayout(box);row.addWidget(box);fields={}
            for key,label,choices in [('route','ช่องเสียง',['รวมพลังงาน L/R','ซ้าย','ขวา']),('band','ช่วงเสียง',['ทุกย่าน','ทุ้ม 20–250 Hz','กลาง 250–2000 Hz','แหลม 2000–16000 Hz']),('mode','ปรับตามเสียง',['ระดับพัลส์','คาบ (เงียบตัดพัลส์)','ระดับพัลส์ + คาบ'])]:
                w=QComboBox();w.addItems(choices);f.addRow(label,w);fields[key]=w
            for key,label,lo,hi,val in [('gain','ความไว',.1,50,4),('gate','ตัดเสียงต่ำกว่า (0–1)',0,.99,.02),('release','เวลาลดระดับ',.01,2,.15)]:
                if key=='release':
                    w=TimeField(lo,hi,val,seconds=True,step=10)
                else:
                    w=QDoubleSpinBox();w.setRange(lo,hi);w.setDecimals(2);w.setValue(val)
                f.addRow(label,w);fields[key]=w
            for key,label,val in [('quiet_ms','คาบเมื่อเสียงเบา',200),('loud_ms','คาบเมื่อเสียงดัง',30)]:
                w=TimeField(10,1000,val);f.addRow(label,w);fields[key]=w
            meter=QProgressBar();meter.setRange(0,100);meter.setValue(0);f.addRow('ระดับเสียงที่แมป',meter);self.meters.append(meter);self.fields.append(fields)
        self.note=QLabel('Loopback รับเสียงที่กำลังเล่นออกลำโพงหรือหูฟังที่เลือก • หากเงียบจะส่งระดับพัลส์เป็นศูนย์');self.note.setWordWrap(True);layout.addWidget(self.note);layout.addStretch()
        self.device.addItem('อุปกรณ์รับเสียงเริ่มต้น',None)
        self._loopback_selected=False
        self.mode.currentIndexChanged.connect(self.mode_changed)

    def mode_changed(self,index):
        loopback=index==3
        if loopback!=self._loopback_selected:
            self._loopback_selected=loopback
            self.refresh_devices(keep_selection=False)

    def refresh_devices(self,*,keep_selection=True):
        previous=self.device.currentData() if keep_selection else None
        self.device.clear()
        if self.mode.currentIndex()==3:
            self.device.addItem('อุปกรณ์เล่นเสียงเริ่มต้น',None)
            try:
                from loopback_audio import devices
                items=list(dict.fromkeys(devices()))
                for name in items:self.device.addItem(name,name)
            except Exception as e:
                self.note.setText('ตรวจอุปกรณ์เสียงไม่สำเร็จ: '+str(e))
                return
        else:
            self.device.addItem('อุปกรณ์รับเสียงเริ่มต้น',None)
            try:
                import sounddevice as sd
                for i,device in enumerate(sd.query_devices()):
                    if device['max_input_channels']>0:self.device.addItem(device['name'],i)
            except Exception as e:
                self.note.setText('ตรวจอุปกรณ์เสียงไม่สำเร็จ: '+str(e))
                return
        self.device.setCurrentIndex(max(0,self.device.findData(previous)))
        self.note.setText(f'พบอุปกรณ์เสียง {self.device.count()-1} รายการ')

    def choose_file(self):
        path,_=QFileDialog.getOpenFileName(self,'เลือกไฟล์เสียง','','Audio (*.wav *.flac *.ogg *.mp3)',options=QFileDialog.Option.DontUseNativeDialog)
        if path:self.filename=path;self.filelabel.setText(path);self.mode.setCurrentIndex(2)

    def options(self):
        index=self.mode.currentIndex()
        if index==0:return None
        if index==2 and not self.filename:raise ValueError('เลือกไฟล์เสียงก่อนเริ่ม')
        groups=[]
        for f in self.fields:
            groups.append({**{key:f[key].value() for key in ('gain','gate','release','quiet_ms','loud_ms')},
                           'route':('mix','left','right')[f['route'].currentIndex()],
                           'band':('all','bass','mid','treble')[f['band'].currentIndex()],
                           'mode':('amplitude','period','both')[f['mode'].currentIndex()]})
        return (('off','live','file','loopback')[index],groups,self.device.currentData(),
                self.filename if index==2 else None,self.monitor.isChecked())

    def source(self, options=None):
        options=self.options() if options is None else options
        if options is None:return None
        mode,groups,device,filename,monitor=options
        return AudioSource(mode,[Mapping(**group) for group in groups],device,filename,monitor)

    def levels(self,values):
        for meter,value in zip(self.meters,values):meter.setValue(round(value*100))
