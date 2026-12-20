import copy
from time_field import TimeChoices
import json
from pathlib import Path
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,
    QComboBox,QSpinBox,QDoubleSpinBox,QLineEdit,QCheckBox,QListWidget,QTableWidget,
    QHeaderView,QFileDialog,QMessageBox,QTabWidget,QGroupBox,QScrollArea)
from android_wave import AndroidWave,Section,Point,PERIODS,DURATIONS,android_presets
from channel_settings import ChannelSettings
from paging import TablePages

def text(value):
    widget=QLabel(value);widget.setWordWrap(True);return widget

def action(title,callback):
    widget=QPushButton(title);widget.clicked.connect(callback);return widget

class AndroidEditor(QWidget):
    saved=Signal(object)
    def __init__(self,plot_factory):
        super().__init__();self.model=AndroidWave();self.loading=False;self.section_index=0
        self.templates=android_presets()
        l=QVBoxLayout(self);l.setContentsMargins(0,0,0,0)
        sections_tab=QTabWidget()
        setup_page=QWidget();setup_layout=QVBoxLayout(setup_page)
        points_page=QWidget();points_layout=QVBoxLayout(points_page)
        preview_page=QWidget();preview_layout=QVBoxLayout(preview_page)
        sections_tab.addTab(setup_page,'ช่วงและคาบ')
        sections_tab.addTab(points_page,'จุดคลื่น')
        sections_tab.addTab(preview_page,'ตัวอย่าง')
        l.addWidget(sections_tab,1)
        top=QHBoxLayout();self.template=QComboBox();self.template.addItems([w.name for w in self.templates]);self.template.setProperty('helpKey','คลื่นสำเร็จรูปสำหรับแก้ไข');top.addWidget(self.template,1)
        top.addWidget(action('โหลดสำเร็จรูปเพื่อแก้ไข',self.load_preset));top.addWidget(action('คลื่นใหม่',lambda:self.load_model(AndroidWave())));setup_layout.addLayout(top)
        form=QFormLayout();self.name=QLineEdit(self.model.name);self.name.setMaxLength(80);self.name.textChanged.connect(self.changed)
        self.speed=QComboBox();self.speed.addItems(['1×','2×','4×']);self.speed.currentIndexChanged.connect(self.changed)
        self.rest=QDoubleSpinBox();self.rest.setRange(0,10);self.rest.setDecimals(1);self.rest.setSingleStep(.1);self.rest.setSuffix(' วินาที');self.rest.valueChanged.connect(self.changed)
        form.addRow('ชื่อคลื่น',self.name);row=QHBoxLayout();row.addWidget(text('ความเร็ว'));self.speed.setProperty('helpKey','ความเร็ว');row.addWidget(self.speed);row.addWidget(text('พักท้ายคลื่น'));self.rest.setProperty('helpKey','พักท้ายคลื่น');row.addWidget(self.rest);form.addRow(row);setup_layout.addLayout(form)
        body=QHBoxLayout();left=QVBoxLayout();self.sections=QComboBox();self.sections.setMaximumWidth(190);self.sections.setProperty('helpKey','เลือกช่วง Android');self.sections.currentIndexChanged.connect(self.select_section);left.addWidget(self.sections)
        row=QHBoxLayout();row.addWidget(action('+ ช่วง',self.add_section));row.addWidget(action('ลบช่วง',self.remove_section));left.addLayout(row)
        row=QHBoxLayout();row.addWidget(action('↑',lambda:self.move_section(-1)));row.addWidget(action('↓',lambda:self.move_section(1)));left.addLayout(row);body.addLayout(left)
        right=QFormLayout();self.enabled=QCheckBox('เปิดใช้ช่วงนี้');self.enabled.toggled.connect(self.changed);right.addRow(self.enabled)
        self.mode=QComboBox();self.mode.addItems(['คงที่','ไล่ตลอดช่วง','ไล่ภายในรอบจุด','ไล่ระหว่างรอบจุด']);self.mode.currentIndexChanged.connect(self.changed);right.addRow('รูปแบบคาบ',self.mode)
        self.start=TimeChoices(PERIODS);self.end=TimeChoices(PERIODS)
        for period in (self.start,self.end):period.setProperty('helpKey','คาบพัลส์')
        for w in (self.start,self.end):w.currentIndexChanged.connect(self.changed)
        row=QHBoxLayout();row.addWidget(self.start);row.addWidget(text('ถึง'));row.addWidget(self.end);right.addRow('คาบพัลส์',row)
        self.duration=TimeChoices([v*100 for v in DURATIONS],seconds=True);self.duration.currentIndexChanged.connect(self.changed);right.addRow('เวลาช่วงที่ขอ',self.duration)
        body.addLayout(right,1);setup_layout.addLayout(body);setup_layout.addStretch()
        points_layout.addWidget(text('จุดระดับพัลส์ • ที่ความเร็ว 1× แต่ละจุดยาว 0.1 วินาที • ช่วงจะเล่นให้จบรอบจุดเสมอ'))
        self.points=QTableWidget(0,2);self.points.setHorizontalHeaderLabels(['ระดับพัลส์ 0–100','จุดยึด']);self.points.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch);points_layout.addWidget(self.points)
        self.point_pages=TablePages(self.points,3,36);points_layout.addWidget(self.point_pages)
        row=QHBoxLayout();row.addWidget(action('+ จุด',self.add_point));row.addWidget(action('ลบจุดที่เลือก',self.remove_point));row.addWidget(action('ไล่ค่าระหว่างจุดยึด',self.interpolate));points_layout.addLayout(row)
        from interface_tools import PointGraph
        self.point_graph=PointGraph();self.point_graph.edited.connect(self.move_graph_point);points_layout.addWidget(self.point_graph)
        self.graph=plot_factory();self.graph.setMinimumHeight(110);preview_layout.addWidget(self.graph)
        self.summary=text('');l.addWidget(self.summary)
        row=QHBoxLayout();self.save_button=action('บันทึกสำเนาลงคลัง',self.save);row.addWidget(self.save_button);row.addWidget(action('ส่งออก .pulse',self.export));l.addLayout(row)
        l.addWidget(text('ไฟล์ .pulse ใช้โครงสร้างเดียวกับที่พบใน APK • ยังต้องตรวจนำเข้ากลับบนมือถือจริง'))
        self.load_model(self.model)

    def load_model(self,model):
        self.loading=True;self.model=copy.deepcopy(model);self.section_index=0
        self.name.setText(self.model.name);self.speed.setCurrentIndex([1,2,4].index(self.model.speed));self.rest.setValue(self.model.rest/10)
        self.sections.clear();self.sections.addItems([f'ช่วง {i+1}' for i in range(len(self.model.sections))]);self.sections.setCurrentIndex(0)
        self.loading=False;self.load_section();self.preview()

    def load_preset(self):
        model=copy.deepcopy(self.templates[self.template.currentIndex()]);model.name+=' — สำเนา';self.load_model(model)

    def load_wave(self,wave):
        if not wave.android_source:raise ValueError('คลื่นนี้ไม่มีข้อมูลช่วงแบบ Android กรุณาใช้ตัวสร้างพื้นฐานหรือเลือกคลื่น Android')
        self.load_model(AndroidWave.parse(wave.android_source,wave.name+' — สำเนา'))

    def select_section(self,index):
        if self.loading or index<0:return
        self.section_index=index;self.load_section()

    def load_section(self,point=0):
        self.loading=True;s=self.model.sections[self.section_index]
        self.enabled.setChecked(bool(s.enabled));self.mode.setCurrentIndex(s.mode-1);self.start.setCurrentIndex(s.start);self.end.setCurrentIndex(s.end);self.duration.setCurrentIndex(s.duration)
        self.points.setRowCount(len(s.points))
        for row,p in enumerate(s.points):
            value=QDoubleSpinBox();value.setProperty('helpKey','ระดับพัลส์ 0–100');value.setRange(0,100);value.setDecimals(2);value.setValue(p.level);value.valueChanged.connect(self.changed)
            anchor=QCheckBox('ยึดค่าจุดนี้');anchor.setChecked(bool(p.anchor));anchor.toggled.connect(self.changed)
            self.points.setCellWidget(row,0,value);self.points.setCellWidget(row,1,anchor)
            self.points.setRowHeight(row,36)
        self.point_pages.update_total(len(s.points),point)
        self.loading=False
        self.point_graph.set_values([point.level for point in s.points])

    def move_graph_point(self,index,value):
        self.point_pages.update_total(self.points.rowCount(),index)
        self.points.setCurrentCell(index,0)
        self.points.cellWidget(index,0).setValue(value)

    def changed(self,*_):
        if self.loading:return
        s=self.model.sections[self.section_index]
        s.start=self.start.currentIndex();s.end=self.end.currentIndex();s.duration=self.duration.currentIndex();s.mode=self.mode.currentIndex()+1;s.enabled=int(self.enabled.isChecked())
        s.points=[Point(self.points.cellWidget(i,0).value(),int(self.points.cellWidget(i,1).isChecked())) for i in range(self.points.rowCount())]
        self.point_graph.set_values([point.level for point in s.points])
        self.model.name=self.name.text();self.model.speed=[1,2,4][self.speed.currentIndex()];self.model.rest=round(self.rest.value()*10)
        self.preview()

    def preview(self):
        try:
            wave=self.model.compile();self.graph.set_wave(wave);self.summary.setText(f'{len(self.model.sections)} ช่วง • {len(wave.frames)/10:g} วินาทีต่อรอบจริง • {len(wave.frames)} เฟรม');self.save_button.setEnabled(True)
        except Exception as e:self.summary.setText(str(e));self.save_button.setEnabled(False)

    def refresh_sections(self,index):
        self.loading=True;self.sections.clear();self.sections.addItems([f'ช่วง {i+1}' for i in range(len(self.model.sections))]);self.sections.setCurrentIndex(index);self.section_index=index;self.loading=False;self.load_section();self.preview()

    def add_section(self):
        if len(self.model.sections)<10:self.model.sections.append(Section());self.refresh_sections(len(self.model.sections)-1)

    def remove_section(self):
        if len(self.model.sections)>1:self.model.sections.pop(self.section_index);self.refresh_sections(max(0,self.section_index-1))

    def move_section(self,direction):
        index=self.section_index+direction
        if 0<=index<len(self.model.sections):
            items=self.model.sections;items[self.section_index],items[index]=items[index],items[self.section_index];self.refresh_sections(index)

    def add_point(self):
        points=self.model.sections[self.section_index].points
        if len(points)<100:
            points.append(Point());self.load_section(len(points)-1);self.points.setCurrentCell(len(points)-1,0);self.preview()

    def remove_point(self):
        row=self.points.currentRow();points=self.model.sections[self.section_index].points
        if row>=0 and len(points)>2:points.pop(row);self.load_section(min(row,len(points)-1));self.preview()

    def interpolate(self):
        points=self.model.sections[self.section_index].points;anchors=[i for i,p in enumerate(points) if p.anchor]
        for a,b in zip(anchors,anchors[1:]):
            for i in range(a+1,b):points[i].level=round(points[a].level+(points[b].level-points[a].level)*(i-a)/(b-a),2)
        self.load_section();self.preview()

    def save(self):
        try:self.saved.emit(self.model.compile())
        except Exception as e:QMessageBox.warning(self,'ตรวจสอบคลื่น',str(e))

    def export(self):
        try:content=self.model.serialize()
        except Exception as e:QMessageBox.warning(self,'ตรวจสอบคลื่น',str(e));return
        filename,_=QFileDialog.getSaveFileName(self,'ส่งออกคลื่น Android','custom.pulse','Android pulse (*.pulse)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:Path(filename).write_text(content,'utf-8')
            except Exception as e:QMessageBox.warning(self,'บันทึกไม่สำเร็จ',str(e))

# label, key, minimum, maximum, unit. Defaults are loaded separately, never inferred from widget ranges.
GROUPS=[('ขีดจำกัดและการสะสม',[
 ('รูปแบบ','mode',['แบบง่าย','แบบละเอียด'],['simple','complex']),('ระดับสบาย','comfort',1,200,''),('สูงสุดของโปรไฟล์','absolute',1,200,''),
 ('สะสมเต็มใน','heat_up',1,3600,' วินาที'),('ลดสะสมหมดใน','heat_down',1,3600,' วินาที'),('รอก่อนลดสะสม','heat_delay',1,3600,' วินาที'),('จำกัดที่ระดับสบายต่ออีก','heat_hold',1,3600,' วินาที'),
 ('ปรับขีดจำกัดอัตโนมัติ','adaptive'),('เพิ่มขีดจำกัดได้รวม','adaptive_max',0,200,''),('ปรับส่วนใด','adaptive_scope',['ระดับสบาย','สูงสุด','ทั้งสอง'],[1,2,3]),('เพิ่ม 1 หลังมีเอาต์พุต','adaptive_up',1,3600,' วินาที'),('คืน 1 หลังไม่มีเอาต์พุต','adaptive_down',1,3600,' วินาที')]),
 ('อุ่นและลดระดับพัลส์',[
 ('อุ่นพัลส์แบบ Android','warmup'),('อุ่นเต็มที่ระดับช่องต่ำ','warm_low',5,120,' วินาที'),('อุ่นเต็มที่ระดับช่อง 200','warm_high',5,120,' วินาที'),('ลดสเกลเมื่อไม่มีเอาต์พุต','cooldown'),('รอก่อนลดสเกล','cool_delay',1,120,' วินาที'),('ลดหมดที่ระดับช่อง 200','cool_low',5,120,' วินาที'),('ลดหมดที่ระดับช่องต่ำ','cool_high',5,120,' วินาที')]),
 ('เพิ่มระดับและคืนค่า',[
 ('เพิ่มระดับอัตโนมัติ','auto'),('เพิ่มได้รวมไม่เกิน','auto_max',1,200,''),('ช่วงเวลาต่ำสุด','auto_min_time',1,1200,' วินาที'),('ช่วงเวลาสูงสุด','auto_max_time',1,1200,' วินาที'),('สุ่มช่วงเวลา','auto_random'),('คืนส่วนที่เพิ่มเมื่อเงียบ','restore'),('คืน 1 ทุก','restore_time',1,1200,' วินาที')]),
 ('เปลี่ยนระดับชั่วคราว',[
 ('เปิดเปลี่ยนระดับชั่วคราว','variation'),('รูปแบบ','variation_mode',['สุ่มค่าคงที่','ตามเส้นจังหวะ'],['classic','rhythm']),('เพิ่มอย่างน้อย','variation_min',1,50,''),('เพิ่มมากสุด','variation_max',1,50,''),
 ('รออย่างน้อย','interval_min',1,3600,' วินาที'),('รอมากสุด','interval_max',1,3600,' วินาที'),('สุ่มเวลารอ','interval_random'),('นานอย่างน้อย','variation_duration_min',1,3600,' วินาที'),('นานมากสุด','variation_duration_max',1,3600,' วินาที'),('สุ่มระยะเวลา','duration_random'),('เส้นจังหวะ 0–100 คั่นด้วย ,','variation_curve')]),
 ('เวลาของช่องนี้',[
 ('หน่วงเริ่ม','delay'),('หน่วงนาน','delay_seconds',1,86400,' วินาที'),('หยุดช่องตามเวลา','stop_timer'),('หยุดหลังเริ่มจริง','stop_seconds',1,86400,' วินาที'),('เล่นสลับพัก','intermittent'),('เล่นอย่างน้อย','work_min',1,3600,' วินาที'),('เล่นมากสุด','work_max',1,3600,' วินาที'),('สุ่มเวลาเล่น','work_random'),('พักอย่างน้อย','pause_min',1,3600,' วินาที'),('พักมากสุด','pause_max',1,3600,' วินาที'),('สุ่มเวลาพัก','pause_random')])]

class SettingsPanel(QWidget):
    def __init__(self):
        super().__init__();l=QVBoxLayout(self);self.widgets=[{},{}];self.overrides=[None,None]
        l.addWidget(text('ค่าเริ่มต้นอ่านจาก APK • แยก A/B • ขีดจำกัด Windows ในแผงควบคุมยังมีผลเสมอ\nการเปลี่ยนโปรไฟล์จะใช้ในเซสชันที่กำลังเล่น'))
        row=QHBoxLayout();row.addWidget(action('คืนค่าเริ่มต้น Android A/B',self.defaults));row.addWidget(action('บันทึกโปรไฟล์',self.export));row.addWidget(action('โหลดโปรไฟล์',self.load));l.addLayout(row)
        self.tabs=QTabWidget();l.addWidget(self.tabs)
        for ch in (0,1):
            page=QTabWidget()
            for title,items in GROUPS:
                group=QWidget();layout=QVBoxLayout(group)
                page.addTab(group,title)
                box=QGroupBox(title);columns=QHBoxLayout(box)
                forms=[QFormLayout(),QFormLayout()]
                for form in forms:columns.addLayout(form)
                for i,item in enumerate(items):
                    form=forms[int(i>=(len(items)+1)//2)]
                    title,key,*spec=item
                    if len(spec)==2:
                        w=QComboBox()
                        for label,value in zip(*spec):w.addItem(label,value)
                    elif spec:
                        w=QSpinBox();w.setRange(spec[0],spec[1]);w.setSuffix(spec[2])
                    elif key=='variation_curve':w=QLineEdit();w.setMaxLength(2000)
                    else:w=QCheckBox()
                    w.setProperty('helpKey','ab.'+key);self.widgets[ch][key]=w;form.addRow(title,w)
                layout.addWidget(box);layout.addStretch()
            group=QWidget();layout=QVBoxLayout(group);page.addTab(group,"คลื่นแทน")
            row=QHBoxLayout();row.addWidget(action('เลือกคลื่น .pulse แทนช่วงชั่วคราว',lambda checked=False,c=ch:self.set_override(c)));row.addWidget(action('ยกเลิกคลื่นแทน',lambda checked=False,c=ch:self.clear_override(c)));layout.addLayout(row)
            state=text('ไม่ใช้คลื่นแทน');self.widgets[ch]['override_label']=state;layout.addWidget(state);layout.addStretch()
            self.tabs.addTab(page,'ช่อง '+'AB'[ch])
        self.defaults()

    def apply(self,settings):
        for ch,s in enumerate(settings):
            doc=s.document();self.overrides[ch]=doc.pop('override_wave')
            for key,value in doc.items():
                w=self.widgets[ch][key]
                if isinstance(w,QCheckBox):w.setChecked(value)
                elif isinstance(w,QComboBox):w.setCurrentIndex(w.findData(value))
                elif isinstance(w,QLineEdit):w.setText(value)
                else:w.setValue(value)
            self.widgets[ch]['override_label'].setText('คลื่นแทน: '+self.overrides[ch]['name'] if self.overrides[ch] else 'ไม่ใช้คลื่นแทน')

    def settings(self):
        result=[]
        for ch in (0,1):
            doc={'override_wave':self.overrides[ch]}
            for key,w in self.widgets[ch].items():
                if key=='override_label':continue
                if isinstance(w,QCheckBox):value=w.isChecked()
                elif isinstance(w,QComboBox):value=w.currentData()
                elif isinstance(w,QLineEdit):value=w.text()
                else:value=w.value()
                doc[key]=value
            result.append(ChannelSettings.from_dict(doc))
        return result

    def defaults(self):self.apply([ChannelSettings.android_default(ch) for ch in (0,1)])

    def set_override(self,ch):
        filename,_=QFileDialog.getOpenFileName(self,'คลื่นชั่วคราว','','Pulse / JSON (*.pulse *.json)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:
                from android_wave import load_wave_text
                if Path(filename).stat().st_size>2_000_000:raise ValueError('ไฟล์ใหญ่เกินกำหนด')
                wave=load_wave_text(Path(filename).read_text('utf-8'),Path(filename).stem)
                self.overrides[ch]=wave.document();self.widgets[ch]['override_label'].setText('คลื่นแทน: '+wave.name)
            except Exception as e:QMessageBox.warning(self,'อ่านคลื่นไม่สำเร็จ',str(e))

    def clear_override(self,ch):self.overrides[ch]=None;self.widgets[ch]['override_label'].setText('ไม่ใช้คลื่นแทน')

    def export(self):
        try:doc={'format':'coyote-th-settings','version':1,'channels':[s.document() for s in self.settings()]}
        except Exception as e:QMessageBox.warning(self,'ตรวจสอบการตั้งค่า',str(e));return
        filename,_=QFileDialog.getSaveFileName(self,'บันทึกโปรไฟล์','settings.json','JSON (*.json)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:Path(filename).write_text(json.dumps(doc,ensure_ascii=False,indent=2),'utf-8')
            except Exception as e:QMessageBox.warning(self,'บันทึกไม่สำเร็จ',str(e))

    def load(self):
        filename,_=QFileDialog.getOpenFileName(self,'โหลดโปรไฟล์','','JSON (*.json)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:
                if Path(filename).stat().st_size>5_000_000:raise ValueError('ไฟล์ใหญ่เกินกำหนด')
                doc=json.loads(Path(filename).read_text('utf-8'))
                if doc.get('format')!='coyote-th-settings' or doc.get('version')!=1 or len(doc.get('channels',[]))!=2:raise ValueError('รูปแบบโปรไฟล์ไม่ถูกต้อง')
                settings=[ChannelSettings.from_dict(d) for d in doc['channels']];self.apply(settings)
            except Exception as e:QMessageBox.warning(self,'อ่านไม่สำเร็จ',str(e))
