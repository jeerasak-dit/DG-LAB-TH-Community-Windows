import json
from time_field import TimeField
from functools import partial
from time import monotonic, strftime
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,
    QPushButton,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QComboBox,QSpinBox,QDoubleSpinBox,QLineEdit,QCheckBox,QMessageBox)

EVENTS=('Civet ↑','Civet ↓','PawPrint กด','PawPrint ปล่อย','Opossum A','Opossum B','Opossum HOME','COYOTE หยุด A','COYOTE หยุด B')
ACTIONS=('Mute','เปลี่ยนคลื่นจากคลัง','STOP','ใช้ลำดับ A/B','ใช้การเล่นปกติ')

class RulesPanel(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window=window
        self.settings=QSettings()
        try:
            self.rules=json.loads(self.settings.value('offlineLinks','[]'))
        except (TypeError,ValueError):
            self.rules=[]
        self.previous=None
        self.sample=0.
        self.buttons=set()
        self.paw_pressed=False
        self.last_fire={}
        self.civet_log=[]
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel('อุปกรณ์และกฎเชื่อมโยง  ·  Offline'))
        self.selection=QComboBox()
        self.selection.hide()
        self.table=QTableWidget(0,6)
        self.table.setHorizontalHeaderLabels(['เปิด','กฎ','เหตุการณ์','การกระทำ','ช่อง','ลำดับ'])
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.table.setFixedHeight(200)
        self.table.currentCellChanged.connect(self.select_row)
        self.table.itemChanged.connect(self.toggle_row)
        layout.addWidget(self.table)
        tabs=QHBoxLayout()
        layout.addLayout(tabs)
        self.page=0
        self.page_label=QLabel()
        for caption,delta in [('‹',-1),('›',1)]:
            btn=QPushButton(caption)
            btn.clicked.connect(lambda _,n=delta:self.turn_page(n))
            tabs.addWidget(btn)
        tabs.addWidget(self.page_label,1)
        device_row=QHBoxLayout()
        layout.addLayout(device_row)
        for index,name in enumerate(('COYOTE','Civet','Love Spouse','Opossum','PawPrint')):
            shortcut=QPushButton(name)
            shortcut.clicked.connect(lambda checked=False,i=index:window.device_tabs.setCurrentIndex(i))
            device_row.addWidget(shortcut)
        form=QFormLayout()
        layout.addLayout(form)
        self.name=QLineEdit()
        self.name.setMaxLength(70)
        self.trigger=QComboBox()
        self.trigger.addItems(EVENTS)
        self.threshold=QDoubleSpinBox()
        self.threshold.setRange(0,200)
        self.threshold.setSuffix(' kPa')
        self.action=QComboBox()
        self.action.addItems(ACTIONS)
        self.channel=QComboBox()
        self.channel.addItems(['A','B','A+B'])
        self.wave=QComboBox()
        self.cooldown=TimeField(0,60000,500)
        self.cooldown.units.setCurrentIndex(0)
        self.enabled=QCheckBox()
        self.priority=QSpinBox()
        self.priority.setRange(0,100)
        self.priority.setToolTip('เลขสูงทำก่อน หากกฎสั่งเปลี่ยนคลื่นช่องเดียวกันจะใช้กฎแรก')
        self.condition=QComboBox()
        self.condition.addItems(['ทุกโหมดขณะเล่น','เฉพาะเลือกคลื่นเอง','เฉพาะลำดับ','เฉพาะ Funscript','เฉพาะ Axiom'])
        for label,field in [('ชื่อ',self.name),('เหตุการณ์',self.trigger),('เกณฑ์ Civet',self.threshold),
                            ('การกระทำ',self.action),('ช่อง COYOTE',self.channel),('คลื่น',self.wave),
                            ('เว้นก่อนทำซ้ำ',self.cooldown),('ลำดับความสำคัญ',self.priority),('เงื่อนไขโหมด',self.condition),('เปิดใช้งาน',self.enabled)]:
            form.addRow(label,field)
        self.trigger.currentIndexChanged.connect(lambda i:self.threshold.setEnabled(i<2))
        self.action.currentIndexChanged.connect(lambda i:self.wave.setEnabled(i==1))
        self.selection.currentIndexChanged.connect(self.load)
        row=QHBoxLayout()
        layout.addLayout(row)
        for title, callback in [('+ เพิ่มกฎ',self.add),('บันทึก',self.save),('คัดลอก',partial(self.save,True)),
                                ('ลบ',self.delete),('ขึ้น',partial(self.move,-1)),('ลง',partial(self.move,1)),('จำลองเหตุการณ์',self.simulate)]:
            button=QPushButton(title)
            button.clicked.connect(lambda checked=False,fn=callback:fn())
            row.addWidget(button)
        self.result=QLabel('เงื่อนไขทั่วไป: COYOTE ต้องกำลังเล่น · เปลี่ยนคลื่นได้ในโหมดเลือกคลื่นเอง')
        self.result.setWordWrap(True)
        layout.addWidget(self.result)
        layout.addStretch()
        self.refresh()

    def refresh(self,index=0):
        self.selection.blockSignals(True)
        self.selection.clear()
        self.selection.addItem('กฎใหม่')
        for rule in self.rules:
            self.selection.addItem(('✓ ' if rule['enabled'] else '○ ')+rule['name'])
        self.selection.setCurrentIndex(index)
        self.selection.blockSignals(False)
        self.load(index)
        if index:self.page=(index-1)//5
        self.render_table(index)

    def turn_page(self,delta):
        self.page=max(0,min(self.page+delta,(len(self.rules)-1)//5))
        self.render_table(self.selection.currentIndex())

    def render_table(self,index):
        self.page=max(0,min(self.page,(len(self.rules)-1)//5))
        self.table.blockSignals(True)
        self.table.clearSelection()
        rows=self.rules[self.page*5:self.page*5+5]
        self.table.setRowCount(len(rows))
        for row,rule in enumerate(rows):
            for col,value in enumerate(('',rule['name'],EVENTS[rule['event']],ACTIONS[rule['action']],
                                         ('A','B','A+B')[rule['channel']],str(rule.get('priority',0)))):
                item=QTableWidgetItem(value)
                if col==0:item.setCheckState(Qt.Checked if rule['enabled'] else Qt.Unchecked)
                self.table.setItem(row,col,item)
            self.table.setRowHeight(row,31)
        selected=index-1-self.page*5
        if index and 0<=selected<len(rows):self.table.selectRow(selected)
        self.table.blockSignals(False)
        self.page_label.setText(f'{self.page+1} / {max(1,(len(self.rules)+4)//5)}  ·  {len(self.rules)} กฎ')

    def select_row(self,row,*_):
        if row>=0:self.selection.setCurrentIndex(self.page*5+row+1)

    def toggle_row(self,item):
        if item.column()!=0:return
        index=self.page*5+item.row()
        self.rules[index]['enabled']=item.checkState()==Qt.Checked
        if self.selection.currentIndex()==index+1:self.enabled.setChecked(self.rules[index]['enabled'])
        self.settings.setValue('offlineLinks',json.dumps(self.rules,ensure_ascii=False))

    def add(self):
        self.new()
        self.save()

    def move(self,step):
        index=self.selection.currentIndex()-1
        target=index+step
        if index>=0 and 0<=target<len(self.rules):
            self.rules[index],self.rules[target]=self.rules[target],self.rules[index]
            self.persist(target+1)

    def new(self):
        self.selection.setCurrentIndex(0)
        self.load(0)
        self.render_table(0)

    def load(self,index):
        rule=self.rules[index-1] if index>0 else {}
        self.name.setText(rule.get('name',''))
        self.trigger.setCurrentIndex(rule.get('event',0))
        self.threshold.setValue(rule.get('threshold',17))
        self.action.setCurrentIndex(rule.get('action',0))
        self.channel.setCurrentIndex(rule.get('channel',0))
        self.refresh_waves(rule.get('wave',''))
        self.cooldown.setValue(rule.get('cooldown',500))
        self.enabled.setChecked(rule.get('enabled',False))
        self.priority.setValue(rule.get('priority',0))
        self.condition.setCurrentIndex(rule.get('condition',0))
        self.wave.setEnabled(self.action.currentIndex()==1)

    def refresh_waves(self,name=None):
        name=self.wave.currentText() if name is None else name
        self.wave.clear()
        self.wave.addItems([wave.name for wave in self.window.waves])
        index=self.wave.findText(name)
        if name and index<0:
            self.wave.addItem(name)
            index=self.wave.count()-1
        if index>=0:self.wave.setCurrentIndex(index)

    def draft(self):
        event=self.trigger.currentIndex()
        return dict(name=self.name.text().strip() or EVENTS[event],event=event,
                    threshold=self.threshold.value(),action=self.action.currentIndex(),channel=self.channel.currentIndex(),
                    wave=self.wave.currentText(),cooldown=self.cooldown.value(),enabled=self.enabled.isChecked(),
                    priority=self.priority.value(),condition=self.condition.currentIndex())

    def save(self,copy=False):
        index=self.selection.currentIndex()
        rule=self.draft()
        if copy or index<1:
            if copy:rule.update(name=rule['name']+' (copy)',enabled=False)
            self.rules.append(rule)
            index=len(self.rules)
        else:
            self.rules[index-1]=rule
        self.persist(index)

    def delete(self):
        index=self.selection.currentIndex()
        if index>0 and QMessageBox.question(self,'DG-LAB','ลบกฎที่เลือกหรือไม่?')==QMessageBox.Yes:
            del self.rules[index-1]
            self.persist(0)

    def persist(self,index):
        self.settings.setValue('offlineLinks',json.dumps(self.rules,ensure_ascii=False))
        self.last_fire.clear()
        self.refresh(index)

    def simulate(self):
        event=self.trigger.currentIndex()
        threshold=self.threshold.value()
        old,new=(threshold-1,threshold) if event==0 else (threshold+1,threshold)
        self.dispatch(event,old,new,preview=True)

    def matches_mode(self,rule):
        from main import AXIOM_MODE
        wanted=rule.get('condition',0)
        return not wanted or self.window.play_mode.currentIndex()==(0,1,2,AXIOM_MODE)[wanted-1]

    def pressure(self,value):
        old=self.previous
        self.previous=value
        if old is not None and value is not None:
            self.dispatch(0,old,value)
            self.dispatch(1,old,value)

    def dispatch(self,event,old=None,new=None,preview=False):
        now=monotonic()
        window=self.window
        if not preview and (not window.playing or window.busy):
            return
        ordered=sorted(enumerate(self.rules),key=lambda pair:(pair[1]['action']!=2,-pair[1].get('priority',0)))
        wave_channels=set()
        results=[]
        source_claimed=False
        simulated_mode=window.play_mode.currentIndex()
        for index,rule in ordered:
            if not rule['enabled'] or rule['event']!=event or not self.matches_mode(rule):
                continue
            threshold=rule['threshold']
            if event==0 and not old<threshold<=new:
                continue
            if event==1 and not old>threshold>=new:
                continue
            if not preview and now-self.last_fire.get(index,-1e9)<rule['cooldown']/1000:
                self.report(rule,'รอช่วงเว้น')
                continue
            if not preview:self.last_fire[index]=now
            action=rule['action']
            channels=(0,1) if rule['channel']==2 else (rule['channel'],)
            if action==2:
                if not preview:window.stop()
                self.report(rule,'STOP',preview)
                return [(rule,'STOP')]
            if action in (1,3,4):
                mode=1 if action==3 else 0
                if source_claimed and mode!=simulated_mode:
                    self.report(rule,'ข้าม · มีกฎเลือกโหมดลำดับสูงกว่า',preview)
                    continue
                if action==3 and not any(window.sequence):
                    self.report(rule,'ข้าม · ยังไม่มีช่วงในลำดับ A/B',preview)
                    continue
                if action==1 and not any(w.name==rule['wave'] for w in window.waves):
                    self.report(rule,'ข้าม · ไม่พบคลื่นในคลัง',preview)
                    continue
            if action==1:
                channels=tuple(ch for ch in channels if ch not in wave_channels and window.channel_power[ch].isChecked())
                if not channels:
                    self.report(rule,'ข้าม · ช่องปิดหรือมีกฎลำดับสูงกว่า',preview)
                    continue
                wave_channels.update(channels)
            if action in (1,3,4):
                source_claimed=True
                simulated_mode=mode
            results.append((rule,ACTIONS[action]))
            if preview:
                self.report(rule,ACTIONS[action],True)
                continue
            for ch in channels:
                if action==0:
                    window.channel_mute[ch].setChecked(True)
                elif window.channel_power[ch].isChecked():
                    wave_index=next(i for i,w in enumerate(window.waves) if w.name==rule['wave'])
                    window.wave_select[ch].setCurrentIndex(wave_index)
            if action in (1,3,4):
                window.play_mode.setCurrentIndex(mode)
            self.report(rule,ACTIONS[action])
        if preview:
            self.result.setText('จำลอง · '+(' | '.join(rule['name']+' → '+action for rule,action in results)
                                             if results else 'ไม่มีกฎที่ตรงกับเหตุการณ์และโหมดปัจจุบัน'))
        return results

    def report(self,rule,message,simulation=False):
        line=f"{strftime('%H:%M:%S')} · {rule['name']} · {message}"
        self.result.setText(line)
        if rule['event']<2:
            self.record(line)
        if not simulation:
            self.window.log(line)

    def record(self,line):
        self.civet_log=(self.civet_log+[line])[-100:]
        self.window.civet_rule_status.setText(line)

    def show_history(self):
        from PySide6.QtWidgets import QDialog,QPlainTextEdit
        dialog=QDialog(self)
        dialog.setWindowTitle('บันทึก Civet')
        layout=QVBoxLayout(dialog)
        output=QPlainTextEdit('\n'.join(self.civet_log))
        output.setReadOnly(True)
        layout.addWidget(output)
        dialog.resize(700,380)
        dialog.exec()

    def simulate_pressure(self,pressure):
        old=self.sample
        self.sample=pressure
        event=0 if pressure>=old else 1
        matches=self.dispatch(event,old,pressure,preview=True) or []
        names=', '.join(rule['name'] for rule,_ in matches)
        self.record(f"{strftime('%H:%M:%S')} · จำลอง {old:g} → {pressure:g} kPa · {len(matches)} กฎ {names}")
