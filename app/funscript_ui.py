from pathlib import Path
from dataclasses import asdict
from PySide6.QtCore import Qt,Signal
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QDoubleSpinBox,
    QCheckBox,QLabel,QPushButton,QFileDialog,QGroupBox)
from funscript import FunscriptPlayer,ScriptMapping,read_funscript
from appearance import tr
from time_field import TimeField

class FunscriptPanel(QWidget):
    activated=Signal()
    def __init__(self, window):
        super().__init__()
        self.path=None
        self.actions=None
        self.window=window
        layout=QVBoxLayout(self)
        row=QHBoxLayout()
        self.choose_button=QPushButton('เปิด Funscript…');self.choose_button.clicked.connect(self.choose)
        self.status=QLabel('ยังไม่ได้เลือก Funscript');self.status.setWordWrap(True)
        self.use_button=QPushButton('ใช้โหมด Funscript');self.use_button.clicked.connect(self.activated.emit)
        row.addWidget(self.choose_button);row.addWidget(self.status,1);row.addWidget(self.use_button);layout.addLayout(row)
        columns=QHBoxLayout();layout.addLayout(columns)
        self.fields={}
        defaults=asdict(ScriptMapping())
        for title,entries in (
                ('การเคลื่อนไหวและระดับ',[
                    ('scale','ตัวคูณความแรง',.1,10,.1),('motion','ความโค้งการเคลื่อนไหว',0,1,.05),
                    ('pan','แยก A/B ตามตำแหน่ง',0,1,.05),('window','หน้าต่างเฉลี่ย',.01,1,.01),
                    ('normalize','ขยายช่วงของแกน',None,None,None)]),
                ('ความถี่และเวลา',[
                    ('low_hz','ความถี่ต่ำ (Hz)',1,100,1),('high_hz','ความถี่สูง (Hz)',1,100,1),
                    ('energy','สัดส่วนความเร็วต่อความถี่',0,1,.05),('direction','ผลของทิศทางต่อความถี่',0,1,.05),
                    ('flip','กลับทิศผลความถี่',None,None,None),('speed','ความเร็วเล่น (×)',.25,4,.25),
                    ('offset','ชดเชยเวลา',-.5,.5,.01),('start_at','เริ่มที่',0,21600,1)])):
            box=QGroupBox(title);form=QFormLayout(box);columns.addWidget(box,1)
            for key,label,lo,hi,step in entries:
                if lo is None:
                    control=QCheckBox();control.setChecked(defaults[key])
                elif key in ('window','offset','start_at'):
                    control=TimeField(lo,hi,defaults[key],seconds=True,step=10 if key!='start_at' else 1000)
                else:
                    control=QDoubleSpinBox();control.setRange(lo,hi);control.setSingleStep(step)
                    control.setDecimals(2);control.setValue(defaults[key])
                self.fields[key]=control
                form.addRow(label,control)
        hint=QLabel('รองรับไฟล์แกนเดียวและหลายแกนในไฟล์เดียว • ตั้งระดับเป้าหมาย A/B ที่แท็บควบคุม')
        hint.setWordWrap(True);layout.addWidget(hint);layout.addStretch()
        self.position=QLabel('—')
        layout.addWidget(self.position)

    def set_editable(self,enabled):
        for widget in (self.choose_button,self.use_button,*self.fields.values()):
            widget.setEnabled(enabled)

    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,tr('เปิด Funscript…'),'','Funscript (*.funscript);;JSON (*.json)',options=QFileDialog.Option.DontUseNativeDialog)
        if not path:return
        try:self.set_file(path,read_funscript(path))
        except Exception as error:self.window.show_error(str(error));return
        self.activated.emit()

    def set_file(self,path,actions):
        self.path=path
        self.actions=actions
        self.position.setText('—')
        caption=Path(path).name if path else ''
        if actions:
            duration=max(rows[-1][0] for rows in actions.values())
            self.status.setText(f'{caption[:60]} · {duration:.1f} s · '+', '.join(actions))
        elif path:
            self.status.setText(f'{caption[:60]} · '+tr('กรุณาเลือกไฟล์ใหม่'))
        else:self.status.setText('ยังไม่ได้เลือก Funscript')

    def options(self):
        return {key:widget.isChecked() if isinstance(widget,QCheckBox) else widget.value()
                for key,widget in self.fields.items()}

    def checked_options(self,options):
        if not isinstance(options,dict) or options.keys()!=self.fields.keys():
            raise ValueError('ตัวเลือก Funscript ไม่ครบ')
        for key,widget in self.fields.items():
            value=options[key]
            if isinstance(widget,QCheckBox):
                if type(value) is not bool:raise ValueError('ค่า Funscript ไม่ถูกต้อง: '+key)
            elif type(value) not in (float,int) or not widget.minimum()<=value<=widget.maximum():
                raise ValueError('ค่า Funscript ไม่ถูกต้อง: '+key)
        if options['low_hz']>options['high_hz']:raise ValueError('ความถี่ต่ำต้องไม่เกินความถี่สูง')
        return options

    def apply_options(self,options):
        for key,value in options.items():
            widget=self.fields[key]
            if isinstance(widget,QCheckBox):widget.setChecked(value)
            else:widget.setValue(value)

    def player(self):
        if not self.actions:raise ValueError('เปิดไฟล์ Funscript ก่อนเริ่ม')
        return FunscriptPlayer(Path(self.path).stem,self.actions,
                               ScriptMapping(**self.checked_options(self.options())))
