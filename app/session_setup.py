import json
from pathlib import Path
from PySide6.QtGui import QKeySequence,QShortcut
from PySide6.QtWidgets import QDialog,QDialogButtonBox,QFormLayout,QKeySequenceEdit,QFileDialog,QComboBox
from core import parse_wave,bounded
from intensity_tracks import read_tracks,profile,step_milliseconds
from channel_settings import ChannelSettings

class SessionSetup:
    def setup_fields(self):
        fields={'duration_ms':self.duration,'ramp_ms':self.ramp,'mode':self.play_mode,
                'edge_mode':self.edge_mode,'edge_high':self.edge_high,
                'edge_low':self.edge_low,'edge_wait':self.edge_cooldown,
                'audio_mode':self.audio_panel.mode}
        for i,widget in enumerate(self.limits+self.balance):
            fields[f'control_{i}']=widget
        for ch,group in enumerate(self.audio_panel.fields):
            for key,widget in group.items():fields[f'audio_{ch}_{key}']=widget
        return fields

    def save_session(self):
        try:
            controls={key:widget.currentIndex() if isinstance(widget,QComboBox) else widget.value()
                      for key,widget in self.setup_fields().items()}
            tracks={ch:[dict(wave=w.document(),seconds=d,profile=p) for w,d,p in track]
                    for ch,track in zip('ab',self.sequence)}
            doc=dict(format='coyote-th-session',version=1,controls=controls,
                     waves=[self.waves[w.currentIndex()].document() for w in self.wave_select],
                     tracks=tracks,profiles=[self.selected_profile(p) for p in self.manual_profiles],
                     channels=[s.document() for s in self.settings_panel.settings()],
                     audio_file=self.audio_panel.filename,
                     audio_device=self.audio_panel.device.currentText(),
                     audio_monitor=self.audio_panel.monitor.isChecked(),
                     audio_loopback=self.audio_panel.device.currentData() if controls['audio_mode']==3 else None,
                     auto=self.auto_values, audio_mode_separate=True)
            doc['axiom']=self.axiom_panel.options()
            doc['funscript']={'path':self.funscript_panel.path,'options':self.funscript_panel.checked_options(self.funscript_panel.options())}
            self.save_json(doc,'session.json')
        except Exception as e:self.show_error(str(e))

    def load_session(self):
        if self.busy:return
        filename,_=QFileDialog.getOpenFileName(self,'โหลดชุดตั้งค่าการเล่น','','JSON (*.json)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:
                path=Path(filename)
                if path.stat().st_size>16_000_000:raise ValueError('ไฟล์ใหญ่เกิน 16 MB')
                self.apply_session(json.loads(path.read_text('utf-8')))
            except Exception as e:self.show_error(str(e))

    def apply_session(self,doc):
        self.loading_session=True
        try:
            self._apply_session(doc)
        finally:
            self.loading_session=False
        if self.playing:
            self.live_limit_changed()
            self.live_timing_changed()
            self.sync_live_settings()

    def _apply_session(self,doc):
        if doc.get('format')!='coyote-th-session' or doc.get('version')!=1:
            raise ValueError('รูปแบบชุดตั้งค่าไม่ถูกต้อง')
        fields=self.setup_fields()
        controls=dict(doc['controls'])
        if 'minutes' in controls:
            minutes=bounded(controls.pop('minutes'),0,60,'นาที')
            extra=bounded(controls.pop('extra_ms',0),0,59999,'ms')
            controls['duration_ms']=max(1,minutes*60000+extra)
            rate=bounded(controls.pop('ramp'),1,10,'ความเร็วเพิ่มระดับ')
            controls['ramp_ms']=round(1000/rate)
        if fields.keys()!=controls.keys():raise ValueError('ชุดตั้งค่ามีตัวควบคุมไม่ครบ')
        if not doc.get('audio_mode_separate') and controls['mode'] in (0,1) and controls['audio_mode']:
            from main import AUDIO_MODE
            controls['mode']=AUDIO_MODE
        auto=doc.get('auto',[(0,100,100)]*len(self.auto_values))
        if not isinstance(auto,list) or len(auto)!=len(self.auto_values):
            raise ValueError('จำนวนโปรไฟล์ Auto ไม่ถูกต้อง')
        auto_values=[]
        for row in auto:
            if not isinstance(row,(list,tuple)) or len(row)!=3:
                raise ValueError('ค่าของโปรไฟล์ Auto ไม่ครบ')
            low,high,speed=row
            auto_values.append((bounded(low,0,100,'Auto ต่ำสุด'),bounded(high,low,100,'Auto สูงสุด'),
                                bounded(speed,25,400,'ความเร็ว Auto')))
        for key,widget in fields.items():
            value=controls[key]
            if isinstance(widget,QComboBox):
                bounded(value,0,widget.count()-1,key)
            elif type(value) not in (float,int) or not widget.minimum()<=value<=widget.maximum() or (type(widget.value()) is int and type(value) is not int):
                raise ValueError('ค่าเกินช่วง: '+key)
        if controls['edge_mode'] and controls['edge_low']>=controls['edge_high']:
            raise ValueError('เส้นกลับมาเล่นต้องต่ำกว่าเส้นพัก')
        waves=[parse_wave(json.dumps(w)) for w in doc['waves']]
        channels=[ChannelSettings.from_dict(c) for c in doc['channels']]
        profiles=[profile(**p) if p is not None else None for p in doc['profiles']]
        if any(len(items)!=2 for items in (waves,channels,profiles)):
            raise ValueError('ชุดตั้งค่าต้องมีทั้ง A และ B')
        tracks=read_tracks(dict(format='coyote-th-sequence',version=2,tracks=doc['tracks']))
        audio_file=doc.get('audio_file')
        if audio_file is not None and not isinstance(audio_file,str):raise ValueError('ชื่อไฟล์เสียงไม่ถูกต้อง')
        audio_device=doc.get('audio_device','')
        if not isinstance(audio_device,str) or type(doc.get('audio_monitor')) is not bool:
            raise ValueError('ค่าอุปกรณ์เสียงไม่ถูกต้อง')
        loopback=doc.get('audio_loopback')
        if loopback is not None and not isinstance(loopback,str):
            raise ValueError('ชื่ออุปกรณ์เล่นเสียงไม่ถูกต้อง')
        script=doc.get('funscript')
        script_path=script_actions=None
        if script is not None:
            if not isinstance(script,dict) or (script.get('path') is not None and not isinstance(script['path'],str)):
                raise ValueError('ข้อมูลไฟล์ Funscript ไม่ถูกต้อง')
            self.funscript_panel.checked_options(script['options'])
            script_path=script.get('path')
            if script_path:
                from funscript import read_funscript
                try:script_actions=read_funscript(script_path)
                except (OSError,ValueError,TypeError,KeyError):pass
        if 'axiom' in doc:
            from axiom import validate
            validate(doc['axiom'])
            self.axiom_panel.restore(doc['axiom'])
        self.auto_values=auto_values
        if not self.playing:
            for target in self.targets:target.setValue(0)
        for key,widget in fields.items():
            if isinstance(widget,QComboBox):widget.setCurrentIndex(controls[key])
            else:widget.setValue(controls[key])
        for wave in waves:
            if wave not in self.waves:self.waves.append(wave)
        self.refresh_waves()
        for wave,selector in zip(waves,self.wave_select):selector.setCurrentIndex(self.waves.index(wave))
        for item,(enabled,low,high,rate,mode) in zip(profiles,self.manual_profiles):
            enabled.setChecked(item is not None)
            if item:
                low.setValue(item['low']);high.setValue(item['high']);rate.setValue(step_milliseconds(item))
                mode.setCurrentIndex(('hold','triangle','restart').index(item['mode']))
        self.sequence=tracks;self.refresh_sequence()
        self.settings_panel.apply(channels)
        self.audio_panel.filename=audio_file
        self.audio_panel.filelabel.setText(audio_file or 'ยังไม่ได้เลือกไฟล์')
        self.audio_panel.monitor.setChecked(doc['audio_monitor'])
        if controls['audio_mode']==1 and audio_device!=self.audio_panel.device.currentText():
            self.audio_panel.refresh_devices()
            index=self.audio_panel.device.findText(audio_device)
            if index>=0:self.audio_panel.device.setCurrentIndex(index)
            else:
                self.audio_panel.mode.setCurrentIndex(0)
                self.log('ไม่พบอุปกรณ์เสียงเดิม ปิดการแมปเสียงในชุดนี้')
        if controls['audio_mode']==3:
            self.audio_panel.refresh_devices()
            index=self.audio_panel.device.findData(loopback)
            if index>=0:self.audio_panel.device.setCurrentIndex(index)
            else:
                self.audio_panel.mode.setCurrentIndex(0)
                self.log('ไม่พบอุปกรณ์เล่นเสียงเดิม ปิดการแมปเสียงในชุดนี้')
        if script is not None:
            self.funscript_panel.apply_options(script['options'])
            self.funscript_panel.set_file(script_path,script_actions)
            if script_path and not script_actions:self.log('เปิด Funscript เดิมไม่ได้ เลือกไฟล์ใหม่ก่อนเล่น')
        if 3<=self.play_mode.currentIndex()<3+len(self.auto_values):
            self.edit_auto_values(self.play_mode.currentIndex()-3)
        self.lcd.setText('โหลดชุดตั้งค่าแล้ว')
        self.log('โหลดชุดตั้งค่าการเล่น')

    def shortcut_actions(self):
        return {'stop':('หยุดทั้งหมด',self.stop),
                'a_up':('เพิ่มเป้าหมาย A',lambda:self.step_target(0,1)),
                'a_down':('ลดเป้าหมาย A',lambda:self.step_target(0,-1)),
                'b_up':('เพิ่มเป้าหมาย B',lambda:self.step_target(1,1)),
                'b_down':('ลดเป้าหมาย B',lambda:self.step_target(1,-1)),
                'play_page':('เปิดหน้าเล่น',lambda:self.nav.setCurrentRow(1))}

    def step_target(self,ch,delta):
        if not self.busy and self.channel_power[ch].isChecked():
            target=self.targets[ch]
            target.setValue(target.value()+delta)

    def apply_shortcuts(self,bindings):
        sequences={}
        for key,value in bindings.items():
            if key not in self.shortcut_actions() or not isinstance(value,str):raise ValueError('คำสั่งลัดไม่ถูกต้อง')
            if not value:continue
            seq=QKeySequence.fromString(value,QKeySequence.PortableText)
            text=seq.toString(QKeySequence.PortableText)
            if seq.count()!=1 or text=='Esc' or not ('+' in text or (text.startswith('F') and text[1:].isdigit())):
                raise ValueError('ใช้คีย์ F1–F35 หรือคีย์ร่วม เช่น Ctrl+Shift+K โดย Esc ใช้หยุดอยู่แล้ว')
            if text in sequences:raise ValueError('คีย์ลัดซ้ำ: '+text)
            sequences[text]=(seq,key)
        for old in self.shortcut_bindings:
            old.setEnabled(False);old.deleteLater()
        self.shortcut_bindings=[]
        for sequence,key in sequences.values():
            shortcut=QShortcut(sequence,self)
            shortcut.setAutoRepeat(False)
            shortcut.activated.connect(self.shortcut_actions()[key][1])
            self.shortcut_bindings.append(shortcut)
        self.shortcut_values=bindings

    def load_shortcuts(self):
        self.shortcut_values={}
        try:self.apply_shortcuts(json.loads((self.data_dir/'shortcuts.json').read_text('utf-8')))
        except (OSError,ValueError,AttributeError):pass

    def edit_shortcuts(self):
        dialog=QDialog(self);dialog.setWindowTitle('คำสั่งลัด • Esc หยุดเสมอ')
        form=QFormLayout(dialog)
        fields={}
        for key,(title,_) in self.shortcut_actions().items():
            field=QKeySequenceEdit(QKeySequence.fromString(self.shortcut_values.get(key,''),QKeySequence.PortableText))
            field.setMaximumSequenceLength(1)
            field.setClearButtonEnabled(True)
            fields[key]=field;form.addRow(title,field)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);form.addRow(buttons)
        if dialog.exec():
            previous=self.shortcut_values
            try:
                self.apply_shortcuts({k:w.keySequence().toString(QKeySequence.PortableText) for k,w in fields.items()})
                path=self.data_dir/'shortcuts.json';temp=path.with_suffix('.tmp')
                temp.write_text(json.dumps(self.shortcut_values),'utf-8');temp.replace(path)
            except Exception as e:
                self.apply_shortcuts(previous);self.show_error(str(e))
