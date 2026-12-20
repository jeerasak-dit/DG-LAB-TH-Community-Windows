"""COYOTE Thai Desktop — Windows engineering preview, GPL-3.0-or-later."""
import asyncio
import concurrent.futures
import io
import json
import os
from pathlib import Path
from collections import deque
from auto_play import PROFILES
AUDIO_MODE = 3 + len(PROFILES)
AXIOM_MODE = AUDIO_MODE + 1
from name_help import NameHelp, set_help
from time_field import TimeField
from intensity_tracks import step_milliseconds
import sys
import threading
import time
import traceback

from PySide6.QtCore import Qt, QObject, Signal, QTimer, QStandardPaths, QLocale, QSettings
from PySide6.QtGui import QPainter, QPen, QPolygonF, QPixmap, QIcon, QFont, QKeySequence, QShortcut
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QPushButton, QComboBox, QSpinBox, QSlider, QStackedWidget, QListWidget,
    QCheckBox, QInputDialog, QDialog, QDialogButtonBox, QKeySequenceEdit, QDial, QLineEdit, QTextEdit, QGroupBox, QFormLayout, QFileDialog, QMessageBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QTabWidget, QDoubleSpinBox, QSystemTrayIcon)
from core import Wave, presets, generate_wave, parse_wave
from engine import Engine
from paging import Pages, TablePages
from playback_history import PlaybackHistory
from appearance import add_theme_choices, apply_theme, tr
from desktop_controls import FloatingControls, TrayControls
from advanced_ui import AndroidEditor, SettingsPanel
from android_wave import load_wave_text

STYLE = '''
QWidget { background:$window; color:$text; font-family:"Leelawadee UI"; font-size:14px; }
QMainWindow { background:$window; }
QLabel#title { font-size:24px; font-weight:700; }
QLabel#subtitle { color:$muted; font-size:13px; }
QLabel#badge { color:$text; background:$selection; border-radius:6px; padding:6px 12px; }
QLabel#big, QLabel#levelA, QLabel#levelB { font-size:30px; font-weight:700; color:$accent; }
QGroupBox { border:1px solid $border; border-radius:12px; margin-top:13px; padding:11px 10px 7px; background:$panel; }
QGroupBox::title { subcontrol-origin:margin; left:14px; color:$text; padding:0 6px; }
QGroupBox QLabel { background:transparent; }
QLabel#levelA, QGroupBox#channelA::title { color:$channel_a; font-weight:700; }
QLabel#levelB, QGroupBox#channelB::title { color:$channel_b; font-weight:700; }
QLabel#playbackLCD { background:$input; color:$text; border:1px solid $border;
    border-radius:8px; padding:12px; font-size:22px; font-weight:700; }
QPushButton { background:$button; border:1px solid $border; border-radius:7px; padding:5px 10px; min-height:18px; }
QPushButton:hover { background:$hover; }
QPushButton:checked { background:$selection; border-color:$accent; }
QPushButton:disabled { color:$disabled; background:$panel; border-color:$border; }
QPushButton#primary { background:#217766; border-color:#3dba9e; color:white; font-weight:700; }
QPushButton#stop { background:#8c253e; border-color:#e45e79; color:white; font-size:18px; font-weight:700; }
QPushButton#stop:hover { background:#a32e49; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit, QListWidget, QTableWidget { background:$input; border:1px solid $border; border-radius:6px; padding:4px; selection-background-color:$selection; selection-color:$text; }
QPushButton:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border-color:$accent; }
QComboBox QAbstractItemView { background:$panel; selection-background-color:$selection; selection-color:$text; }
QListWidget::item { padding:8px; border-radius:5px; }
QListWidget::item:selected { background:$selection; color:$text; }
QHeaderView::section { background:$button; padding:8px; border:0; }
QSlider::groove:horizontal { background:$border; height:7px; border-radius:3px; }
QSlider::sub-page:horizontal { background:$accent; border-radius:3px; }
QSlider::handle:horizontal { background:$accent; width:18px; margin:-6px 0; border-radius:8px; }
QTabWidget::pane { border:1px solid $border; }
QTabBar::tab { background:$panel; border:1px solid $border; padding:5px 10px; }
QTabBar::tab:selected { background:$selection; color:$text; }
QMenu { background:$panel; border:1px solid $border; }
QMenu::item { padding:5px 22px; }
QMenu::item:selected { background:$selection; color:$text; }
QMenu::separator { height:1px; background:$border; margin:3px 6px; }
QWidget#floatingControls { background:$panel; }
QLabel#floatingChannelA, QLabel#floatingChannelB { border-radius:5px; padding:5px 7px; font-weight:700; }
QLabel#floatingChannelA { color:$channel_a; background:$channel_a_bg; }
QLabel#floatingChannelB { color:$channel_b; background:$channel_b_bg; }
QLabel#floatingClock { background:transparent; color:$text; padding:0 4px; font-weight:700; }
QLabel#floatingLevel { background:$input; color:$text; border:1px solid $border;
    border-radius:5px; font-size:19px; font-weight:700; }
QLabel#floatingLevel:disabled { color:$muted; }
QWidget#floatingControls QPushButton { padding:4px 3px; }
QWidget#floatingControls QPushButton#stop { font-size:14px; padding:4px 8px; }
'''

class Bus(QObject):
    event = Signal(str, object)
    done = Signal(str, str)

class Runner:
    def __init__(self, bus):
        self.bus = bus; self.loop = asyncio.new_event_loop()
        self.engine = Engine(bus.event.emit)
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_forever()
        finally:
            pending=asyncio.all_tasks(self.loop)
            for task in pending:task.cancel()
            if pending:self.loop.run_until_complete(asyncio.gather(*pending,return_exceptions=True))
            self.loop.close()

    def call(self, name, *args):
        future = asyncio.run_coroutine_threadsafe(getattr(self.engine, name)(*args), self.loop)
        def finished(f):
            error = ''
            try: f.result()
            except Exception as e: error = str(e)
            self.bus.done.emit(name, error)
        future.add_done_callback(finished)
        return future

class WaveView(QWidget):
    def __init__(self):
        super().__init__(); self.wave = None
        self.setMinimumHeight(150)

    def set_wave(self, wave):
        self.wave = wave; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(12, 12, -12, -22)
        palette = self.palette()
        p.fillRect(self.rect(), palette.base())
        p.setPen(QPen(palette.mid().color(), 1))
        for i in range(5):
            y = rect.top() + rect.height() * i / 4
            p.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
        if self.wave:
            values = [n for f in self.wave.frames for n in f[4:]]
            stride = max(1, len(values) // 1200); values = values[::stride]
            points = [QPointF(rect.left() + i * rect.width() / max(1, len(values)-1),
                              rect.bottom() - n * rect.height()/100) for i, n in enumerate(values)]
            p.setPen(QPen(palette.link().color(), 2)); p.drawPolyline(QPolygonF(points))
        p.setPen(palette.placeholderText().color()); p.drawText(12, self.height()-5, tr('ระดับพัลส์ 0–100 • แต่ละตัวอย่าง 25 ms'))

def label(text, name=''):
    x=QLabel(text); x.setWordWrap(True)
    if name: x.setObjectName(name)
    return x

def button(text, callback, name=''):
    x=QPushButton(text); x.clicked.connect(callback)
    if name: x.setObjectName(name)
    return x

def spin(low, high, value, suffix=''):
    x=QSpinBox(); x.setRange(low, high); x.setValue(value); x.setSuffix(suffix); return x

from session_setup import SessionSetup

class MainWindow(QMainWindow,SessionSetup):
    def __init__(self, *, companion=False):
        super().__init__(); self.setWindowTitle('DG-LAB TH Community | v1.0')
        self.companion_mode=companion
        self.resize(1520, 920); self.setMinimumSize(1000, 730)
        self.bus=Bus(); self.runner=Runner(self.bus)
        self.bus.event.connect(self.handle_event); self.bus.done.connect(self.finished)

        self.waves=presets()
        self.custom=[]; self.playing=False; self.mode=''; self.busy=False; self.pending=0
        self.devices=[]; self.closing=False; self.allow_close=False
        self.sequence=[[],[]]; self.logs=[]; self.preview_wave=None
        self.live_snapshots={}
        self.live_errors={}
        self.loading_session=False
        self.auto_values=[(0,100,100) for _ in PROFILES]
        self.auto_edit_index=0
        self.loading_auto=False
        self.data_dir=Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.load_custom()
        self.load_tags()
        root=QWidget(); self.setCentralWidget(root); outer=QVBoxLayout(root); outer.setContentsMargins(14,9,14,9)
        top=QHBoxLayout(); titlebox=QVBoxLayout()
        logo_lbl=QLabel(); logo_pix=QPixmap(str(Path(__file__).with_name('app_logo.png')))
        if not logo_pix.isNull():
            logo_lbl.setPixmap(logo_pix.scaled(30,30,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            top.addWidget(logo_lbl)
        title=label('DG-LAB TH Community','title');title.setWordWrap(False);titlebox.addWidget(title)
        
        top.addLayout(titlebox,1)
        self.brand_title=title
        self.appearance_settings=QSettings('LocalTools','CoyoteThaiAppearance')
        self.language_choice=QComboBox();self.language_choice.addItem('ไทย','th');self.language_choice.addItem('English','en')
        self.theme_choice=QComboBox()
        add_theme_choices(self.theme_choice)
        self.theme_choice.setFixedWidth(196)
        self.theme_choice.view().setMinimumWidth(224)
        for combo,key in [(self.language_choice,'language'),(self.theme_choice,'theme')]:
            value = self.appearance_settings.value(key)
            if key == 'theme' and value == 'dark':
                value = 'oled_teal'
            combo.setCurrentIndex(max(0,combo.findData(value)))
            top.addWidget(combo)
        self.badge=label('ยังไม่ได้เชื่อมต่อ', 'badge'); self.badge.setMinimumWidth(154);self.badge.setWordWrap(False); top.addWidget(self.badge)
        self.battery_badge=label("แบตเตอรี่ —"); top.addWidget(self.battery_badge)
        self.civet_badge=label('Civet · —','badge')
        top.addWidget(self.civet_badge)
        self.civet_link=None
        self.civet_preferences=QSettings('LocalTools','CoyoteThaiCivet')
        self.floating_button=button('แผงลอย',self.show_floating)
        set_help(self.floating_button,'แผงลอย')
        top.addWidget(self.floating_button)
        self.help_button=button('Help · F1',self.show_help)
        top.addWidget(self.help_button)
        self.inspect_help_button=button('?',lambda checked:self.name_help.set_active(checked))
        self.inspect_help_button.setFixedWidth(42)
        self.inspect_help_button.setCheckable(True)
        self.inspect_help_button.setAccessibleName('ดูคำอธิบายรายจุด')
        top.addWidget(self.inspect_help_button)
        self.help_shortcut=QShortcut(QKeySequence('F1'),self)
        self.help_shortcut.activated.connect(self.show_help)
        outer.addLayout(top)
        body=QHBoxLayout(); self.nav=QListWidget(); self.nav.setFixedWidth(145);self.nav.setObjectName("navigation")
        self.nav.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff);self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.pages=QStackedWidget()
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)
        body.addWidget(self.nav); body.addWidget(self.pages,1); outer.addLayout(body,1)
        self.history=PlaybackHistory()
        self.connection_page(); self.control_page(); self.library_page(); self.editor_page()
        self.sequence_page(); self.settings_page(); self.info_page()
        from audio_ui import AudioPanel
        self.audio_panel=AudioPanel()
        self.audio_panel.use_button.clicked.connect(lambda:self.play_mode.setCurrentIndex(AUDIO_MODE))
        self.audio_panel.mode.currentIndexChanged.connect(self.audio_mode_changed)
        self.pages.addWidget(self.audio_panel)
        self.hardware_page();self.accessory_page()
        original=[self.pages.widget(i) for i in range(self.pages.count())]
        self.editable_pages=[original[i] for i in (2,3,4,5,7,8)]
        for page in original:self.pages.removeWidget(page)
        from love_ui import LovePanel
        from love_status_ui import LoveStatusPanel
        from accessory_ui import OpossumPanel, PawPanel
        self.love_panel=LovePanel()
        self.love_status_panel=LoveStatusPanel(self.love_panel)
        self.love_panel.start.connect(lambda settings, simulated, probe, phone:
                                      self.command('start_love',settings,simulated,probe,phone))
        self.love_panel.listen_usb.connect(lambda:self.command('listen_love_usb'))
        self.love_panel.setup_usb.connect(lambda path:self.command('set_up_love_usb',path))
        self.love_panel.test_ble.connect(lambda:self.command('test_love_ble'))
        self.love_panel.stop.connect(lambda:self.command('stop_love',force=True))
        self.love_panel.settings_changed.connect(self.update_love_settings)
        self.love_status_panel.read_radio.connect(self.read_love_radio)
        self.love_status_panel.test_ble.connect(lambda:self.command('test_love_ble'))
        self.device_tabs=QTabWidget()
        self.coyote_tabs=QTabWidget()
        self.coyote_tabs.addTab(original[0],'เชื่อมอุปกรณ์')
        self.coyote_tabs.addTab(original[8],'ฮาร์ดแวร์')
        self.device_tabs.addTab(self.coyote_tabs,'COYOTE')
        self.device_tabs.addTab(original[9],'Civet')
        self.love_tabs=QTabWidget()
        self.love_tabs.addTab(self.love_panel,'ตั้งค่าและเล่น')
        self.love_tabs.addTab(self.love_status_panel,'สถานะช่อง C')
        self.love_tabs.currentChanged.connect(self.inspect_love_status)
        self.device_tabs.addTab(self.love_tabs,'Love Spouse')
        self.opossum_panel=OpossumPanel()
        self.paw_panel=PawPanel()
        self.accessory_panels={'opossum':self.opossum_panel,'paw':self.paw_panel}
        for name,accessory in (('Opossum',self.opossum_panel),('PawPrint',self.paw_panel)):
            self.device_tabs.addTab(accessory,name)
            accessory.action.connect(self.run_device_accessory)
        from offline_rules import RulesPanel
        self.offline_rules=RulesPanel(self)
        self.device_tabs.addTab(self.offline_rules,'กฎเชื่อมอุปกรณ์')
        self.wave_tabs=QTabWidget()
        self.wave_tabs.addTab(original[2],'คลังคลื่น')
        self.wave_tabs.addTab(original[3],'สร้าง / แก้คลื่น')
        self.playback_tabs=QTabWidget()
        self.playback_tabs.addTab(original[1],'ควบคุม')
        self.playback_tabs.addTab(original[4],'ลำดับ')
        auto_page=QWidget()
        auto_grid=QGridLayout(auto_page)
        self.auto_buttons=[]
        for i,(name,description) in enumerate(PROFILES):
            select=button(name,lambda _=False,i=i:self.play_mode.setCurrentIndex(3+i))
            select.setCheckable(True)
            select.setToolTip(description)
            self.auto_buttons.append(select)
            auto_grid.addWidget(select,i//2,i%2)
        options=QGroupBox('ตั้งค่าโปรไฟล์ Auto')
        form=QFormLayout(options)
        self.auto_details=label(PROFILES[0][1])
        form.addRow(self.auto_details)
        self.auto_controls=(spin(0,100,0,' %'),spin(0,100,100,' %'),spin(25,400,100,' %'))
        for caption,control in zip(('สัดส่วนต่ำสุด','สัดส่วนสูงสุด','ความเร็วโปรไฟล์'),self.auto_controls):
            form.addRow(caption,control)
            control.valueChanged.connect(self.save_auto_values)
        form.addRow(button('คืนค่าโปรไฟล์นี้',self.reset_auto_values))
        auto_grid.addWidget(options,5,0,1,2)
        self.playback_tabs.addTab(auto_page,'โปรไฟล์ Auto')
        from axiom_ui import AxiomPanel
        self.axiom_panel=AxiomPanel(self,AXIOM_MODE)
        self.playback_tabs.addTab(self.axiom_panel,'Axiom')
        from funscript_ui import FunscriptPanel
        self.funscript_panel=FunscriptPanel(self)
        self.funscript_panel.activated.connect(lambda:self.play_mode.setCurrentIndex(2))
        for name,page in [('อุปกรณ์',self.device_tabs),('เล่น',self.playback_tabs),('คลื่น',self.wave_tabs),
                          ('Funscript',self.funscript_panel),('เสียง',original[7]),
                          ('ตั้งค่า A/B',original[5]),('บันทึก',original[6])]:
            self.pages.addWidget(page);self.nav.addItem(name)
        self.nav.setCurrentRow(0)
        bottom=QHBoxLayout(); self.status=label('เลือกวิธีเชื่อมต่อ หรือทดลองโดยไม่ใช้อุปกรณ์', 'subtitle'); bottom.addWidget(self.status,1)
        bottom.addWidget(self.play_button)
        self.footer_targets=[]
        for ch,target in enumerate(self.targets):
            bottom.addWidget(set_help(label('AB'[ch]),'ระดับเป้าหมาย'))
            control=spin(0,target.maximum(),target.value())
            control.setFixedWidth(78)
            control.setAccessibleName('AB'[ch]+' target')
            control.valueChanged.connect(target.setValue)
            target.valueChanged.connect(control.setValue)
            self.footer_targets.append(control)
            self.limits[ch].valueChanged.connect(control.setMaximum)
            bottom.addWidget(control)
            self.channel_mute[ch].setText('Mute '+'AB'[ch]);bottom.addWidget(self.channel_mute[ch])
        self.footer_time=label('00:00 / —','subtitle')
        bottom.addWidget(self.footer_time)
        self.mute_button=button('Mute A+B',self.toggle_mute)
        self.mute_button.setCheckable(True)
        bottom.addWidget(self.mute_button)
        self.stop_button=button('■  หยุดทั้งหมด   Esc', self.stop, 'stop'); self.stop_button.setMinimumWidth(250); bottom.addWidget(self.stop_button)
        outer.addLayout(bottom)
        self.floating=FloatingControls(self)
        for limit in self.limits:
            limit.valueChanged.connect(self.floating.refresh_levels)
        self.tray=None
        if not companion and QSystemTrayIcon.isSystemTrayAvailable() and not QApplication.instance().windowIcon().isNull():
            self.tray=TrayControls(self)
            self.tray.show()
            QApplication.instance().setQuitOnLastWindowClosed(False)
        self.shortcut=QShortcut(QKeySequence('Escape'), self); self.shortcut.activated.connect(self.stop)
        self.shortcut_bindings=[];self.load_shortcuts()
        self.timer=QTimer(self); self.timer.timeout.connect(self.heartbeat); self.timer.start(250)
        self.refresh_waves(); self.refresh_controls()
        self.language_choice.currentIndexChanged.connect(self.apply_language)
        self.theme_choice.currentIndexChanged.connect(self.apply_color)
        QApplication.instance().styleHints().colorSchemeChanged.connect(self.system_color_changed)
        self.language_timer=QTimer(self);self.language_timer.setInterval(500)
        self.language_timer.timeout.connect(self.sync_language)
        for widget,key in (
                (self.language_choice,'ภาษา'),(self.theme_choice,'ธีม'),(self.badge,'สถานะ COYOTE'),
                (self.battery_badge,'แบตเตอรี่ COYOTE'),(self.civet_badge,'สถานะ Civet'),
                (self.civet_pressure,'แรงดันสด'),(self.civet_choice,'อุปกรณ์ Civet'),
                (self.device_combo,'อุปกรณ์ COYOTE'),
                (self.footer_time,'เวลาเล่น / เวลาเหลือ'),(self.lcd,'เวลาเล่น / เวลาเหลือ'),
                (self.play_mode,'การเล่น'),(self.log_view,'ข้อมูลวินิจฉัย'),
                (self.funscript_panel.position,'ตำแหน่ง Funscript')):
            set_help(widget,key)
        for group,key in ((self.targets,'ระดับเป้าหมาย'),(self.dials,'ระดับเป้าหมาย'),
                          (self.footer_targets,'ระดับเป้าหมาย'),(self.wave_select,'คลื่นที่ใช้'),
                          (self.limits,'ขีดจำกัด Windows'),(self.command_labels,'เอาต์พุตที่ส่ง'),
                          (self.actual_labels,'ค่าที่อุปกรณ์ยืนยัน')):
            for widget in group:
                set_help(widget,key)
        self.name_help=NameHelp(self)
        self.name_help.index(self.floating)
        self.apply_color();self.apply_language()
        if companion:
            self.prepare_client_surface(top)

    def prepare_client_surface(self, header):
        """Keep the existing controls in an inline pane owned by the Client."""
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.centralWidget().layout().setContentsMargins(0, 0, 0, 0)
        for control in (self.brand_title, self.language_choice, self.theme_choice,
                        self.floating_button, self.nav):
            control.hide()
        header.insertStretch(1)
        self.playback_tabs.addTab(self.funscript_panel, 'Funscript')
        self.playback_tabs.addTab(self.audio_panel, 'เสียง')
        settings = self.pages.widget(3)
        self.playback_tabs.addTab(settings, 'ตั้งค่า A/B')
        self.setMinimumSize(0, 0)
        self.sync_language()

    def client_playback_tab(self, index):
        self.nav.setCurrentRow(1)
        self.pages.setCurrentIndex(1)
        self.playback_tabs.setCurrentIndex(index)

    def sync_language(self):
        from appearance import translate_tree
        translate_tree(self,self.language_choice.currentData())
        self.theme_choice.setToolTip(self.theme_choice.currentText())

    def apply_language(self):
        lang=self.language_choice.currentData()
        QApplication.instance().setProperty('coyote_language',lang)
        self.appearance_settings.setValue('language',lang)
        self.sync_language()
        self.floating.retranslate(lang)
        if self.tray:
            self.tray.retranslate()
        self.love_status_panel.refresh()
        if lang=='en':self.language_timer.start()
        else:self.language_timer.stop()

    def apply_color(self):
        theme=self.theme_choice.currentData()
        self.appearance_settings.setValue('theme',theme)
        apply_theme(STYLE,theme)
        self.theme_choice.setToolTip(self.theme_choice.currentText())

    def system_color_changed(self,*_):
        if self.theme_choice.currentData()=='system':self.apply_color()

    def show_floating(self):
        self.floating.present()

    def show_main_window(self):
        if self.companion_mode:
            return
        if self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()

    def request_exit(self):
        if not self.closing:
            self.closing=True
            self.command('shutdown',force=True)

    def refresh_floating_clock(self):
        text = self.love_panel.clock.text() if self.love_panel.active and not self.playing else self.footer_time.text()
        self.floating.set_clock(text)


    def page(self, title, subtitle):
        page=QWidget(); layout=QVBoxLayout(page); layout.setContentsMargins(20,4,0,0)
        layout.addWidget(label(title, 'title'))
        if subtitle:layout.addWidget(label(subtitle, 'subtitle'))
        self.pages.addWidget(page)
        return layout

    def accessory_page(self):
        layout=self.page('อุปกรณ์เสริม Bluetooth','Civet Edging Sensor • หากค้นหาไม่พบ กดปุ่มเปิดเครื่องห้าครั้งให้ไอคอน Bluetooth เป็นสีเหลือง')
        self.civet_choice=QComboBox()
        self.civet_status=label('ยังไม่ได้เชื่อม Civet')
        self.civet_pressure=label('แรงดัน — kPa','big')
        device_row=QHBoxLayout();layout.addLayout(device_row)
        device_row.addWidget(self.civet_choice,1)
        self.civet_latest=button('เชื่อม Civet เครื่องล่าสุด',lambda:self.accessory_action('latest'))
        device_row.addWidget(self.civet_latest)
        layout.addWidget(self.civet_status);layout.addWidget(self.civet_pressure)
        self.edge_mode=QComboBox();self.edge_mode.addItems(['ปิด','Civet จริง','ทดลองแรงดันจำลอง'])
        from civet_plot import CivetPlot
        self.civet_plot=CivetPlot();layout.addWidget(self.civet_plot)
        rule_row=QHBoxLayout()
        self.civet_rule_status=label('บันทึก Civet')
        rule_sample=QDoubleSpinBox()
        rule_sample.setRange(0,200)
        rule_sample.setSuffix(' kPa')
        rule_row.addWidget(rule_sample)
        rule_row.addWidget(button('จำลองกฎ Civet',lambda:self.offline_rules.simulate_pressure(rule_sample.value())))
        rule_row.addWidget(button('บันทึก Civet',lambda:self.offline_rules.show_history()))
        rule_row.addWidget(self.civet_rule_status,1)
        layout.addLayout(rule_row)
        self.edge_state=label('หยุด')
        layout.addWidget(self.edge_state)
        tabs=QTabWidget();layout.addWidget(tabs)
        self.edge_fields={}
        self.edge_defaults={}
        self.edge_phase_waves={}
        self.edge_channels=QComboBox()
        self.edge_channels.addItems(['A + B','A','B'])
        groups=[
            ('เกณฑ์แรงดัน',[
                ('low','เส้นน้ำเงิน',0,100,15,' kPa'),
                ('high','เส้นแดง',0,100,17,' kPa'),
                ('gap','ระยะห่างขั้นต่ำ',.3,5,.3,' kPa'),
                ('sim','แรงดันจำลอง',0,100,0,' kPa'),
                ('blue_ratio','สัดส่วนเส้นน้ำเงิน',0,40,40,' %'),
                ('red_ratio','สัดส่วนเส้นแดง',60,100,80,' %')]),
            ('เงื่อนไขพัก',[
                ('rise','แรงดันเพิ่มฉับพลัน · 0 = ปิด',0,100,0,' %'),
                ('red_hold','อยู่เหนือเส้นแดงต่อเนื่อง',0,120,0,' วินาที'),
                ('cooldown','พักอย่างน้อย',0,300,10,' วินาที'),
                ('recovery','อยู่ต่ำกว่าเส้นน้ำเงินต่อเนื่อง',0,300,5,' วินาที')]),
            ('เกณฑ์ปรับตามช่วง',[
                ('red_after','ลดเส้นแดงหลังเข้าช่วงพัก',0,100,0,' %'),
                ('red_delay','รอก่อนลดเส้นแดง · 0 = ปิด',0,3600,300,' วินาที'),
                ('red_rate','ลดเส้นแดงต่อ 10 วินาที',0,100,1,' %'),
                ('blue_follow','อัตราลดเส้นน้ำเงินตามเส้นแดง',0,100,30,' %'),
                ('blue_delay','รอก่อนเพิ่มเส้นน้ำเงิน · 0 = ปิด',0,3600,300,' วินาที'),
                ('blue_rate','เพิ่มเส้นน้ำเงินต่อ 10 วินาที',0,100,.5,' %')]),
            ('เอาต์พุต COYOTE',[
                ('cool_a','ระดับช่วงพัก A · เทียบกับระดับที่ตั้ง',0,100,0,' %'),
                ('cool_b','ระดับช่วงพัก B · เทียบกับระดับที่ตั้ง',0,100,0,' %'),
                ('final_a','ระดับช่วงสุดท้าย A · เทียบกับระดับที่ตั้ง',0,100,100,' %'),
                ('final_b','ระดับช่วงสุดท้าย B · เทียบกับระดับที่ตั้ง',0,100,100,' %'),
            ]),
            ('ช่วงสุดท้าย',[
                ('final_count','รอบพักก่อนอนุญาตช่วงสุดท้าย · 0 = ปิด',0,100,5,' รอบ'),
                ('final_count_max','ขอบบนสุ่มจำนวนรอบ · 0 = คงที่',0,100,0,' รอบ'),
                ('leak','ชดเชยแรงดันรั่ว · 0 = ปิด',0,5,3,'') ,
                ('final_after','เวลาเล่นก่อนอนุญาตช่วงสุดท้าย · 0 = ปิด',0,3600,0,' วินาที'),
                ('final_seconds','หยุดหลังเข้าช่วงสุดท้าย · 0 = ปิด',0,3600,1800,' วินาที')]),
        ]
        self.edge_calibration=None
        self.edge_sample=None
        for title, fields in groups:
            panel=QWidget();form=QFormLayout(panel);tabs.addTab(panel,title)
            if title=='เกณฑ์แรงดัน':
                form.addRow('แหล่งแรงดัน',self.edge_mode)
            if title=='เอาต์พุต COYOTE':
                form.addRow('ช่องที่ให้ Civet พัก',self.edge_channels)
            for key, caption, minimum, maximum, default, suffix in fields:
                field=QDoubleSpinBox() if suffix==' kPa' or key in ('red_rate','blue_rate','red_after','red_hold') else QSpinBox()
                field.setRange(minimum,maximum);field.setValue(default);field.setSuffix(suffix)
                if isinstance(field,QDoubleSpinBox):field.setSingleStep(.1)
                self.edge_defaults[key]=default
                self.edge_fields[key]=field;form.addRow(caption,field)
            if title=='เกณฑ์แรงดัน':
                self.edge_detect=button('เริ่มวัดช่วงแรงดัน',self.detect_civet)
                form.addRow(self.edge_detect)
        waves_panel=QWidget();waves_form=QFormLayout(waves_panel)
        tabs.addTab(waves_panel,'คลื่นตามช่วง')
        for phase in ('กำลังเล่น','พัก','ช่วงสุดท้าย'):
            pair=(QComboBox(),QComboBox())
            self.edge_phase_waves[phase]=pair
            row=QHBoxLayout()
            for ch, combo in zip(('A','B'),pair):
                row.addWidget(set_help(label(ch),'แหล่งคลื่นตามช่วง'))
                row.addWidget(set_help(combo,'แหล่งคลื่นตามช่วง'),1)
            waves_form.addRow(phase,row)
        power_panel=QWidget();power_form=QFormLayout(power_panel)
        tabs.addTab(power_panel,'ประหยัดพลังงาน')
        self.civet_power_fields=[]
        for caption,minimum,maximum,default in (
                ('ความสว่างหน้าจอ',1,100,70),
                ('รอก่อนหรี่หน้าจอ (วินาที) · 255 = ปิด',1,255,180),
                ('ปิดเครื่องอัตโนมัติ (นาที) · 255 = ปิด',1,255,5),
                ('ความสว่างเมื่อพักหน้าจอ',0,100,30)):
            field=spin(minimum,maximum,default)
            self.civet_power_fields.append(field);power_form.addRow(caption,field)
        self.civet_read_power=button('อ่านค่าจาก Civet',lambda:self.command('accessory','power',None))
        self.civet_write_power=button('บันทึกลง Civet',self.apply_civet_power)
        power_actions=QHBoxLayout()
        power_actions.addWidget(self.civet_read_power);power_actions.addWidget(self.civet_write_power)
        power_form.addRow(power_actions)
        self.edge_low=self.edge_fields['low'];self.edge_high=self.edge_fields['high']
        self.edge_cooldown=self.edge_fields['cooldown'];self.edge_sim=self.edge_fields['sim']
        for field in (self.edge_low,self.edge_high):
            field.valueChanged.connect(self.update_civet_plot_limits)
        self.edge_sim.valueChanged.connect(self.update_simulated_civet)
        self.civet_play=button('เริ่มเล่น COYOTE',self.play,'primary')
        session_actions=QHBoxLayout();layout.addLayout(session_actions)
        session_actions.addWidget(self.civet_play)
        self.civet_reset=button('คืนค่าเริ่มต้น Civet',self.reset_civet)
        session_actions.addWidget(self.civet_reset)
        self.edge_sim.valueChanged.connect(lambda value:self.runner.loop.call_soon_threadsafe(setattr,self.runner.engine,'simulated_pressure',value))
        self.civet_buttons=[]
        actions=QGridLayout();layout.addLayout(actions)
        self.edge_mode.currentIndexChanged.connect(self.change_civet_source)

        for title,action in [('ค้นหา Civet','scan'),('เชื่อมต่อ','connect'),('เริ่มรายงานแรงดัน','start'),('หยุดรายงาน','stop'),('ตั้งแรงดันเป็นศูนย์','zero'),('จอปกติ','normal'),('กลับจอ','flipped'),('ตัดการเชื่อมต่อ','close')]:
            control=button(title,lambda checked=False,a=action:self.accessory_action(a))
            row,col=divmod(len(self.civet_buttons),4)
            actions.addWidget(control,row,col);self.civet_buttons.append(control)
        layout.addStretch()

    def reset_civet(self):
        self.edge_calibration=None
        self.edge_detect.setText(tr('เริ่มวัดช่วงแรงดัน'))
        for key,field in self.edge_fields.items():
            field.setValue(self.edge_defaults[key])
        self.edge_channels.setCurrentIndex(0)
        for pair in self.edge_phase_waves.values():
            for selector in pair:selector.setCurrentIndex(0)
        for field,value in zip(self.civet_power_fields,(70,180,5,30)):
            field.setValue(value)

    def apply_civet_power(self):
        values=tuple(field.value() for field in self.civet_power_fields)
        if values[3]>values[0]:
            self.show_error('ความสว่างเมื่อพักหน้าจอต้องไม่เกินความสว่างหน้าจอ')
            return
        self.command('accessory','power',values)

    def change_civet_source(self, index):
        self.edge_calibration=None
        self.edge_detect.setText(tr('เริ่มวัดช่วงแรงดัน'))
        self.show_civet_pressure(None)
        if index==2:
            self.show_civet_pressure(self.edge_sim.value())
        self.refresh_controls()

    def update_civet_plot_limits(self, *_):
        self.civet_plot.thresholds=(self.edge_low.value(),self.edge_high.value())
        self.civet_plot.update()

    def update_simulated_civet(self, value):
        if self.edge_mode.currentIndex()==2:
            self.show_civet_pressure(value)

    def show_civet_pressure(self, value):
        previous=self.edge_sample
        self.edge_sample=value
        self.civet_plot.append(value)
        delta=value-previous if value is not None and previous is not None else 0
        self.civet_pressure.setText(f'{value:.2f} kPa  ·  Δ {delta:+.2f}' if value is not None else 'แรงดัน — kPa')
        if self.edge_calibration is not None and value is not None:
            low,high=self.edge_calibration
            self.edge_calibration=min(low,value),max(high,value)

    def detect_civet(self):
        if self.edge_calibration is None:
            if self.edge_sample is None:
                self.show_error('เริ่มรับแรงดัน Civet ก่อน');return
            self.edge_calibration=(self.edge_sample,self.edge_sample)
            self.edge_detect.setText('ใช้ช่วงแรงดันที่วัดได้')
            return
        low,high=self.edge_calibration
        self.edge_calibration=None
        self.edge_detect.setText('เริ่มวัดช่วงแรงดัน')
        blue=round(low+(high-low)*self.edge_fields['blue_ratio'].value()/100,2)
        red=round(low+(high-low)*self.edge_fields['red_ratio'].value()/100,2)
        if blue<0 or red>100 or red-blue<self.edge_fields['gap'].value()-1e-9:
            self.show_error('ช่วงที่วัดได้ไม่ผ่านระยะห่างขั้นต่ำของเส้นแดงและน้ำเงิน');return
        self.edge_low.setValue(blue);self.edge_high.setValue(red)

    def accessory_action(self, action):
        index=self.civet_choice.currentIndex()
        if action=='connect' and index<0:
            self.show_error('ค้นหาและเลือก Civet ก่อน');return
        if action=='latest':
            address=self.civet_preferences.value('lastAddress','',type=str)
            if not address:return
            self.command('accessory',action,address)
        else:
            self.command('accessory',action,index)

    def add_playback_graph(self, layout):
        from playback_view import PlaybackPlot
        header=QHBoxLayout()
        self.playback_waves=label('A — | B —')
        header.addWidget(self.playback_waves,1)
        view=QComboBox();view.addItems(['รูปคลื่น A/B','คาบพัลส์ A/B','ความถี่พัลส์ A/B','สเปกตรัม'])
        view.currentIndexChanged.connect(self.change_plot)
        header.addWidget(set_help(view,'แสดงกราฟ'))
        self.clip_button=button('บันทึกคลื่นย้อนหลัง',self.save_recent);self.clip_button.setEnabled(False);header.addWidget(self.clip_button)
        layout.addLayout(header)
        self.playback_plot=PlaybackPlot();self.playback_plot.setMinimumHeight(105);self.playback_plot.single=0
        from playback_view import PlaybackPlot
        other=PlaybackPlot();other.single=1
        other.history=self.playback_plot.history;other.periods=self.playback_plot.periods
        self.plot_b=other
        for v,w in zip(self.card_layouts,(self.playback_plot,other)):v.addWidget(w,1)

    def change_plot(self,index):
        self.playback_plot.mode=('level','period','frequency','spectrum')[index]
        self.plot_b.mode=self.playback_plot.mode;self.plot_b.update();self.playback_plot.update()

    def connection_page(self):
        l=self.page('เริ่มต้นที่การเชื่อมต่อ', 'ทำงานออฟไลน์ 100% ผ่าน Bluetooth โดยตรงจาก Windows หรือโหมดทดลอง')
        box=QGroupBox('วิธีเชื่อมต่อ'); f=QFormLayout(box)
        self.mode_combo=QComboBox(); self.mode_combo.addItems(['ทดลองหน้าจอ — ไม่เชื่อมต่ออุปกรณ์', 'Bluetooth โดยตรงจาก Windows'])
        self.mode_combo.currentIndexChanged.connect(self.connection_mode); f.addRow('โหมด', self.mode_combo)
        self.scan_button=button('ค้นหา COYOTE 3.0', self.scan); self.device_combo=QComboBox(); f.addRow(self.scan_button, self.device_combo)
        self.latest_button=button('เชื่อมเครื่องล่าสุด',lambda:self.command('reconnect_latest'));f.addRow(self.latest_button)
        self.connect_button=button('เชื่อมต่อ', self.connect_device, 'primary'); self.disconnect_button=button('ตัดการเชื่อมต่อ', lambda:self.command('disconnect'))
        row=QHBoxLayout(); row.addWidget(self.connect_button); row.addWidget(self.disconnect_button); f.addRow(row); l.addWidget(box)
        notice=QGroupBox('DG-LAB TH Community v1.0 (ออฟไลน์ 100%)')
        nl=QVBoxLayout(notice)
        nl.addWidget(label('แอปอิสระโดยชุมชนสำหรับแจกฟรี ไม่เกี่ยวข้องอย่างเป็นทางการกับผู้ผลิต • ทำงานออฟไลน์ผ่าน Bluetooth โดยตรง ไม่เชื่อมต่อเซิร์ฟเวอร์ภายนอก', 'subtitle'))
        l.addWidget(notice)
        l.addWidget(label('Bluetooth: ปิดการเชื่อมต่อของมือถือก่อนค้นหาจาก Windows หากตั้งโหมดผูกกับมือถือไว้ ให้ปลดจากแอปเดิมก่อน', 'subtitle'))
        l.addStretch(); self.connection_mode()

    def hardware_page(self):
        l=self.page('ตัวเลือกฮาร์ดแวร์ COYOTE 3.0', 'Bluetooth โดยตรงเท่านั้น • แอปลดระดับเป็นศูนย์ชั่วคราวก่อนส่งค่า')
        l.addWidget(label('ส่วนทดลอง: อ้างอิงคำสั่งจาก APK ที่ให้มา ไม่อยู่ในเอกสาร BLE V3 สาธารณะ และยังไม่ทดสอบกับเครื่องจริง\nส่งเฉพาะเมื่อกดปุ่มด้านล่าง ตรวจเวอร์ชันก่อนส่ง และรอคำตอบตรงคำสั่งจึงรายงานว่าสำเร็จ\nค่าที่เลือกเป็นค่าที่ต้องการส่ง ไม่ใช่ค่าปัจจุบันที่อ่านจากอุปกรณ์'))
        box=QGroupBox('ค่าที่ต้องการเปลี่ยน');f=QFormLayout(box);l.addWidget(box)
        self.hardware_profile=QComboBox();self.hardware_profile.addItems(['ไม่เปลี่ยนโปรไฟล์','มาตรฐาน','นุ่มนวล']);f.addRow('การตอบสนอง',self.hardware_profile)
        self.hardware_wheel_mode=QComboBox();self.hardware_wheel_mode.addItems(['ไม่เปลี่ยนข้อจำกัดล้อ','เปิดข้อจำกัดล้อ','ปิดข้อจำกัดล้อ']);f.addRow('การหมุนล้อ (เวอร์ชัน ≥ 10)',self.hardware_wheel_mode)
        self.hardware_wheel=spin(1,50,10);f.addRow('ค่าข้อจำกัดตาม Android',self.hardware_wheel)
        self.hardware_apply=button('ส่งค่าที่เลือกไปยังเครื่อง',self.apply_hardware);l.addWidget(self.hardware_apply)
        l.addWidget(label('ผลการตอบรับจะแสดงในหน้าสถานะ / ขอบเขต หากเปลี่ยนหลายค่าแล้วบางคำสั่งล้มเหลว ค่าที่ตอบรับก่อนหน้าอาจเปลี่ยนแล้ว','subtitle'));l.addStretch()

    def apply_hardware(self):
        profile=[None,'standard','soft'][self.hardware_profile.currentIndex()]
        mode=self.hardware_wheel_mode.currentIndex();wheel=None if mode==0 else self.hardware_wheel.value() if mode==1 else 255
        if profile is None and wheel is None:self.show_error('เลือกอย่างน้อยหนึ่งค่าที่ต้องการเปลี่ยน');return
        self.command('hardware_options',profile,wheel)

    def control_page(self):
        l=self.page('แผงควบคุม', '')
        cards=QHBoxLayout(); self.dials=[]; self.targets=[]; self.limits=[]; self.wave_select=[]; self.command_labels=[]; self.actual_labels=[]
        self.channel_power=[];self.channel_mute=[]
        for ch in range(2):
            box=QGroupBox('ช่อง '+ 'AB'[ch]); v=QVBoxLayout(box)
            box.setObjectName('channel'+'AB'[ch])
            from PySide6.QtWidgets import QSlider,QProgressBar
            row=QHBoxLayout();v.addLayout(row)
            combo=QComboBox();row.addWidget(label('คลื่นที่ใช้'));row.addWidget(combo,1);self.wave_select.append(combo)
            row.addWidget(button('คลังคลื่น',lambda:self.nav.setCurrentRow(2)))
            meter=QHBoxLayout();v.addLayout(meter)
            big=label('0','level'+'AB'[ch]);meter.addWidget(big);self.command_labels.append(big)
            actual=label('ค่าที่อุปกรณ์ยืนยัน: —','subtitle');meter.addWidget(actual,1);self.actual_labels.append(actual)
            target=spin(0,50,0);meter.addWidget(label('ระดับเป้าหมาย'));meter.addWidget(target)
            slider=QSlider(Qt.Horizontal);slider.setRange(0,target.maximum());slider.setAccessibleName('ระดับเป้าหมายช่อง '+'AB'[ch])
            target.valueChanged.connect(slider.setValue);slider.valueChanged.connect(target.setValue)
            v.addWidget(slider);self.dials.append(slider)
            target.valueChanged.connect(self.target_changed); self.targets.append(target)
            limit=spin(0,200,50); limit.valueChanged.connect(lambda value,t=target,s=slider:(t.setMaximum(value),s.setMaximum(value)))
            meter.addWidget(label('ขีดจำกัด Windows'));meter.addWidget(limit);self.limits.append(limit)
            limit.valueChanged.connect(self.live_limit_changed)
            combo.currentIndexChanged.connect(lambda index,ch=ch:self.change_live_wave(ch,index))
            power=QCheckBox('เปิดช่อง');power.setChecked(True)
            mute=QCheckBox('Mute')
            power.toggled.connect(lambda checked,ch=ch:self.channel_changed(ch,checked))
            mute.toggled.connect(self.update_channel_state)
            row.addWidget(power)
            self.channel_power.append(power);self.channel_mute.append(mute)
            cards.addWidget(box,1)
            if not ch:self.card_layouts=[]
            self.card_layouts.append(v)
        self.lcd=label('พร้อมตั้งค่า','playbackLCD')
        self.save_session_button=button('บันทึกชุดตั้งค่า',self.save_session)
        self.load_session_button=button('โหลดชุดตั้งค่า',self.load_session)
        self.shortcuts_button=button('ตั้งคำสั่งลัด',self.edit_shortcuts)
        self.duration=TimeField(1,3600000,300000,step=1000)
        self.ramp=TimeField(1,60000,500,step=10)
        for control in (self.duration,self.ramp):
            control.valueChanged.connect(self.live_timing_changed)
        self.play_mode=QComboBox(); self.play_mode.addItems(['เล่นคลื่นที่เลือก วนจนหมดเวลา', 'เล่นตามลำดับ วนจนหมดเวลา','เล่น Funscript',*('Auto · '+name for name,_ in PROFILES),'เล่นตามเสียง','Axiom'])
        self.play_mode.setMaxVisibleItems(self.play_mode.count())
        mode_row=QHBoxLayout();mode_row.addWidget(label('การเล่น'));mode_row.addWidget(self.play_mode,1)
        for b in (self.load_session_button,self.save_session_button,self.shortcuts_button):mode_row.addWidget(b)
        l.addLayout(mode_row)
        self.play_mode.currentIndexChanged.connect(self.play_mode_changed)
        play_tabs=QTabWidget()
        graph_page=QWidget();graph_layout=QVBoxLayout(graph_page)
        graph_layout.addLayout(cards,1)
        self.add_playback_graph(graph_layout)
        self.manual_profiles=[]
        for ch,v in enumerate(self.card_layouts):
            form=QFormLayout();v.addLayout(form)
            self.manual_profiles.append(self.profile_fields(form,'AB'[ch]))
        play_tabs.addTab(graph_page,'กราฟการเล่น')
        l.addWidget(play_tabs,1)
        timing=QHBoxLayout();l.addLayout(timing)
        for caption,w in [('หยุดอัตโนมัติหลัง',self.duration),('เวลาเพิ่ม 1 ระดับ',self.ramp)]:
            timing.addWidget(label(caption));timing.addWidget(w)
        self.progress=QProgressBar();self.progress.setTextVisible(False);self.progress.setFixedHeight(9);self.progress.setValue(0)
        timing.addWidget(self.progress,1);timing.addWidget(self.lcd)
        self.profile_status=label('ใช้ค่าช่อง A/B จากหน้า “ตั้งค่าแบบ Android” • ขีดจำกัด Windows ยังคุมสูงสุด', 'subtitle');l.addWidget(self.profile_status)
        advanced=QGroupBox('สมดุลพัลส์ • ใช้ได้เฉพาะ Bluetooth โดยตรง'); af=QFormLayout(advanced); self.balance=[]
        for title in ['สมดุลความถี่ A', 'สมดุลความถี่ B', 'สมดุลความกว้างพัลส์ A', 'สมดุลความกว้างพัลส์ B']:
            control=spin(0,255,160 if len(self.balance)<2 else 0); self.balance.append(control); af.addRow(title,control)
        play_tabs.addTab(advanced,'สมดุลพัลส์')
        self.play_button=button('▶  เริ่มเล่นจากศูนย์', self.play, 'primary')

    def library_page(self):
        l=self.page('คลังคลื่น', 'สำเร็จรูป COYOTE จาก Android 24 แบบ • ตรวจเฟรมตรง SDK ทุกแบบ • แก้ไขเป็นสำเนาได้')
        picker=QFormLayout()
        self.tag_filter=QComboBox()
        self.library_wave=QComboBox()
        self.library_wave.setMaxVisibleItems(12)
        picker.addRow('กรองแท็ก',self.tag_filter)
        picker.addRow('เลือกคลื่น',self.library_wave)
        l.addLayout(picker)
        self.tag_filter.currentIndexChanged.connect(self.filter_tags)
        self.library_wave.currentIndexChanged.connect(lambda _:self.show_wave(self.selected_library_index()))
        self.graph=WaveView();l.addWidget(self.graph,1)
        self.wave_detail=label('');l.addWidget(self.wave_detail)
        l.addWidget(button('จัดแท็กคลื่นที่เลือก',self.edit_tags))
        row=QHBoxLayout(); row.addWidget(button('ใช้กับ A', lambda:self.assign_wave(0))); row.addWidget(button('ใช้กับ B', lambda:self.assign_wave(1)))
        row.addWidget(button('นำเข้า .pulse / ZIP / JSON',self.import_wave)); row.addWidget(button('ส่งออก JSON',self.export_wave)); l.addLayout(row)
        row=QHBoxLayout();row.addWidget(button('นำเข้า QR จากภาพ',self.import_qr_image));row.addWidget(button('นำเข้า QR จากข้อความที่คัดลอก',self.import_qr_clipboard));l.addLayout(row)
        row=QHBoxLayout();row.addWidget(button('แก้ไขเป็นสำเนาแบบ Android',self.edit_wave));row.addWidget(button('ส่งออก .pulse',self.export_android_wave));l.addLayout(row)
        l.addWidget(label('อ่าน/เขียนรูปแบบ .pulse ที่พบใน APK และ ZIP ที่มี .pulse • การนำเข้ากลับบนมือถือจริงยังไม่ทดสอบ', 'subtitle'))

    def editor_page(self):
        l=self.page('สร้างและแก้ไขคลื่น', 'ตั้งค่าเป็นช่วงแบบ Android หรือใช้ตัวสร้างพื้นฐาน • การแก้ไขไม่ส่งเอาต์พุตทันที')
        self.editor_tabs=QTabWidget();l.addWidget(self.editor_tabs)
        self.android_editor=AndroidEditor(WaveView);self.android_editor.saved.connect(self.add_custom);self.editor_tabs.addTab(self.android_editor,'แบบ Android / แก้ไขสำเร็จรูป')
        simple=QWidget();l=QVBoxLayout(simple);self.editor_tabs.addTab(simple,'สร้างพื้นฐาน')
        box=QGroupBox('พารามิเตอร์'); f=QFormLayout(box)
        self.wave_name=QLineEdit('คลื่นของฉัน'); self.wave_name.setMaxLength(80)
        self.shape=QComboBox(); self.shape.addItems(['คงที่', 'ขึ้นลงนุ่มนวล', 'ไล่ระดับ', 'จังหวะสั้น'])
        self.period=TimeField(10,1000,100); self.amplitude=spin(0,100,50); self.wave_seconds=spin(1,60,4,' วินาที')
        for title,w in [('ชื่อ',self.wave_name),('รูปแบบ',self.shape),('คาบพัลส์',self.period),('ระดับพัลส์',self.amplitude),('ระยะเวลาหนึ่งรอบ',self.wave_seconds)]: f.addRow(title,w)
        l.addWidget(box); self.editor_graph=WaveView(); l.addWidget(self.editor_graph)
        row=QHBoxLayout(); row.addWidget(button('ดูตัวอย่าง',self.preview)); row.addWidget(button('บันทึกลงคลัง',self.save_wave,'primary')); l.addLayout(row); l.addStretch(); self.preview()
        from wave_guide import WaveGuide
        self.wave_guide=WaveGuide()
        self.editor_tabs.addTab(self.wave_guide,'คู่มือสร้างคลื่น')

    def profile_fields(self, form, channel):
        row=QHBoxLayout()
        enabled=QCheckBox('ใช้ช่วง '+channel)
        low=spin(0,200,0); high=spin(0,200,10); rate=TimeField(1,60000,500,step=10)
        mode=QComboBox(); mode.addItems(['ค้างสูงสุด','ค่อย ๆ ลงแล้ววน','กลับต่ำสุดทันทีแล้ววน'])
        for title, widget in [('เปิด',enabled),('ต่ำ',low),('สูง',high),('ต่อระดับ',rate),('เมื่อถึงสูงสุด',mode)]:
            if widget is mode:
                form.addRow(row);row=QHBoxLayout()
            if widget is not enabled:row.addWidget(label(title))
            row.addWidget(set_help(widget,title))
        form.addRow(row)
        return enabled,low,high,rate,mode

    def selected_profile(self, fields):
        from intensity_tracks import profile
        enabled,low,high,rate,mode=fields
        if enabled.isChecked():
            return profile(low.value(),high.value(),mode=('hold','triangle','restart')[mode.currentIndex()],step_ms=rate.value())

    def sequence_page(self):
        layout=self.page('ลำดับการเล่นแยก A/B','แต่ละช่องวนตามเวลารวมของตนเอง • เลือกแถวเพื่อโหลดค่ามาแก้ แล้วกดแทนที่ช่วง')
        self.sequence_channel=QComboBox();self.sequence_channel.addItems(['ช่อง A','ช่อง B'])
        self.segment_seconds=TimeField(1,3600000,30000,step=100)
        form=QFormLayout();layout.addLayout(form)
        self.segment_wave=QComboBox()
        form.addRow('แก้ลำดับของ',self.sequence_channel);form.addRow('คลื่นของช่วง',self.segment_wave);form.addRow('เวลาช่วง',self.segment_seconds)
        self.segment_profile=self.profile_fields(form,'ช่วงนี้')
        self.sequence_table=QTableWidget(0,3)
        self.sequence_table.setHorizontalHeaderLabels(['คลื่น','ms','ช่วงความแรง'])
        self.sequence_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.sequence_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.sequence_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        layout.addWidget(self.sequence_table)
        self.sequence_pages=TablePages(self.sequence_table,7,31);layout.addWidget(self.sequence_pages)
        self.sequence_channel.currentIndexChanged.connect(lambda _:self.refresh_sequence(0))
        self.sequence_table.cellClicked.connect(self.load_segment)
        layout.addWidget(button('ใช้ลำดับนี้',lambda:self.play_mode.setCurrentIndex(1)))
        row=QHBoxLayout();layout.addLayout(row)
        for title,action in [('เพิ่มช่วง',lambda:self.add_segment()),('แทนที่ช่วง',lambda:self.add_segment(True)),('ลบช่วง',self.remove_segment),('ขึ้น',lambda:self.move_segment(-1)),('ลง',lambda:self.move_segment(1)),('ส่งออก JSON',self.export_sequence),('ชุด Android',self.export_android_sequence),('นำเข้า JSON',self.import_sequence)]:
            row.addWidget(button(title,action))

    def settings_page(self):
        l=self.page('ตั้งค่าช่องแบบ Android','ค่าเริ่มต้นและปรับเอง แยก A/B • ใช้กับเซสชันที่กำลังเล่น')
        self.settings_panel=SettingsPanel();l.addWidget(self.settings_panel)
        l.addWidget(label('ผ่านมือถือ: ค่าหน้านี้ประมวลผลที่ Windows ไม่ได้เขียนทับการตั้งค่า Android และข้อจำกัดของ Android ยังมีผลด้วย', 'subtitle'))

    def info_page(self):
        l=self.page('วินิจฉัย','บันทึกเหตุการณ์ของเซสชัน')
        self.ble_logs=deque(maxlen=1800)
        self.ble_dirty=False
        self.show_ble=QCheckBox('แสดงเหตุการณ์ BLE')
        self.show_ble.toggled.connect(self.refresh_log_view)
        l.addWidget(self.show_ble)
        self.log_view=label('—')
        self.log_view.setAlignment(Qt.AlignTop)
        self.log_view.setTextFormat(Qt.PlainText)
        self.log_view.setTextInteractionFlags(Qt.TextSelectableByMouse)
        l.addWidget(self.log_view,1)
        self.log_lines=[]
        self.log_pages=Pages(14,self.show_log_page);l.addWidget(self.log_pages)
        self.log_pages.update_total(0)
        l.addWidget(button('ส่งออกบันทึกข้อความ',self.export_log))

    def load_custom(self):
        file=self.data_dir/'waves.json'
        if not file.exists(): return
        try:
            data=json.loads(file.read_text('utf-8'))
            if not isinstance(data,list) or len(data)>200: raise ValueError('คลังใหญ่เกินกำหนด')
            self.custom=[parse_wave(json.dumps(doc)) for doc in data]
            self.waves.extend(self.custom)
        except Exception:
            self.logs.append('โหลดคลังเดิมไม่สำเร็จ ไฟล์เดิมยังอยู่')

    def persist(self):
        if len(self.custom)>200: raise ValueError('บันทึกคลื่นส่วนตัวได้สูงสุด 200 คลื่น')
        temp=self.data_dir/'waves.tmp'; temp.write_text(json.dumps([w.document() for w in self.custom],ensure_ascii=False), 'utf-8')
        temp.replace(self.data_dir/'waves.json')

    def refresh_waves(self):
        self.opossum_panel.set_waves(self.waves)
        self.offline_rules.refresh_waves()
        controls=self.wave_select+[self.segment_wave]
        old=[c.currentIndex() for c in controls]
        for c,index in zip(controls,old):
            blocked=c.blockSignals(True)
            c.clear();c.addItems([w.name for w in self.waves])
            c.setCurrentIndex(max(0,index))
            c.blockSignals(blocked)
        for pair in self.edge_phase_waves.values():
            for selector in pair:
                index=selector.currentIndex()
                selector.clear();selector.addItem(tr('ใช้คลื่นจากหน้าเล่น'))
                selector.addItems([wave.name for wave in self.waves])
                selector.setCurrentIndex(max(0,min(index,selector.count()-1)))
        old_tag=self.tag_filter.currentData()
        self.tag_filter.blockSignals(True);self.tag_filter.clear()
        self.tag_filter.addItem('ทุกแท็ก',None);self.tag_filter.addItem('ไม่มีแท็ก','')
        for tag in sorted({tag for wave in self.waves for tag in wave.tags},key=str.casefold):
            self.tag_filter.addItem(tag,tag)
        self.tag_filter.setCurrentIndex(max(0,self.tag_filter.findData(old_tag)))
        self.tag_filter.blockSignals(False);self.filter_tags()

    def selected_library_index(self):
        index=self.library_wave.currentData()
        return index if isinstance(index,int) and 0<=index<len(self.waves) else -1

    def filter_tags(self):
        tag=self.tag_filter.currentData()
        selected=self.selected_library_index()
        combo=self.library_wave
        combo.blockSignals(True)
        combo.clear()
        for i,wave in enumerate(self.waves):
            if tag is None or (not wave.tags if tag=='' else tag in wave.tags):
                combo.addItem(wave.name,i)
        combo.setCurrentIndex(max(0,combo.findData(selected)) if combo.count() else -1)
        combo.blockSignals(False)
        self.show_wave(self.selected_library_index())

    def load_tags(self):
        from dataclasses import replace
        path=self.data_dir/'wave-tags.json'
        try:
            saved=json.loads(path.read_text('utf-8'))
            self.waves=[replace(w,tags=tuple(saved.get(self.tag_key(w),w.tags))) for w in self.waves]
        except (ValueError,TypeError,AttributeError,OSError):
            pass

    @staticmethod
    def tag_key(wave):
        from hashlib import sha256
        return sha256(wave.name.encode()+b'\0'+b''.join(wave.frames)).hexdigest()

    def edit_tags(self):
        from dataclasses import replace
        i=self.selected_library_index()
        if i<0:return
        wave=self.waves[i]
        from interface_tools import choose_tags
        tags=choose_tags(self,[tag for item in self.waves for tag in item.tags],wave.tags)
        if tags is None:return
        try:
            updated=replace(wave,tags=tags)
            path=self.data_dir/'wave-tags.json'
            saved=json.loads(path.read_text('utf-8')) if path.exists() else {}
            saved[self.tag_key(wave)]=list(updated.tags)
            temp=path.with_suffix('.tmp');temp.write_text(json.dumps(saved,ensure_ascii=False),'utf-8');temp.replace(path)
            self.waves[i]=updated
            self.sequence=[[(updated if self.tag_key(w)==self.tag_key(wave) else w,d,p) for w,d,p in track] for track in self.sequence]
            self.refresh_waves()
        except Exception as e:self.show_error(str(e))


    def show_wave(self,index):
        if not 0<=index<len(self.waves):
            self.graph.set_wave(None);self.wave_detail.setText('ไม่มีคลื่นตรงตัวกรอง');return
        wave=self.waves[index]; self.graph.set_wave(wave)
        tags=", ".join(wave.tags) or "—"
        self.wave_detail.setText(f'{wave.name} • {len(wave.frames)/10:.1f} วินาที/รอบ • {len(wave.frames)} เฟรม | แท็ก {tags}')

    def assign_wave(self,ch):
        index=self.selected_library_index()
        if index>=0:
            self.wave_select[ch].setCurrentIndex(index)
            if not self.companion_mode:
                self.nav.setCurrentRow(1)

    def preview(self):
        try:
            self.preview_wave=generate_wave(self.wave_name.text(),['steady','sine','ramp','beat'][self.shape.currentIndex()],self.period.value(),self.amplitude.value(),self.wave_seconds.value())
            self.editor_graph.set_wave(self.preview_wave); return self.preview_wave
        except Exception as e: self.show_error(str(e)); return None

    def save_wave(self):
        wave=self.preview()
        if wave: self.add_custom(wave)

    def add_custom(self,wave):
        try:self.add_custom_waves([wave])
        except Exception as e:self.show_error(str(e))

    def add_custom_waves(self,waves):
        if len(self.custom)+len(waves)>200:
            raise ValueError('คลังส่วนตัวครบ 200 คลื่นแล้ว')
        old_count=len(self.custom)
        self.custom.extend(waves)
        try:self.persist()
        except Exception:
            del self.custom[old_count:]
            raise
        self.waves.extend(waves)
        self.refresh_waves()
        if not self.playing:
            self.tag_filter.setCurrentIndex(0)
            self.library_wave.setCurrentIndex(self.library_wave.findData(len(self.waves)-1))
            self.wave_tabs.setCurrentIndex(0);self.nav.setCurrentRow(2)
        self.log('บันทึกคลื่น: '+', '.join(wave.name for wave in waves))

    def import_qr_image(self):
        filename,_=QFileDialog.getOpenFileName(self,'เลือกรูป QR คลื่น','','Images (*.png *.jpg *.jpeg *.bmp *.webp)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:
                from wave_qr import read_image
                self.add_custom(read_image(filename))
            except Exception as e:self.show_error(str(e))

    def import_qr_clipboard(self):
        try:
            from wave_qr import parse_qr
            self.add_custom(parse_qr(QApplication.clipboard().text()))
        except Exception as e:self.show_error(str(e))

    def import_wave(self):
        filename,_=QFileDialog.getOpenFileName(self,'นำเข้าคลื่น','','Pulse / ZIP / JSON (*.pulse *.zip *.json)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:
                if Path(filename).suffix.lower()=='.zip':
                    from wave_archive import read_wave_archive
                    waves=read_wave_archive(filename)
                    if len(self.custom)+len(waves)>200:raise ValueError('เกินขีดจำกัดคลังส่วนตัว 200 คลื่น')
                    old=list(self.custom);self.custom.extend(waves)
                    try:self.persist()
                    except Exception:self.custom=old;raise
                    self.waves.extend(waves);self.refresh_waves();self.log(f'นำเข้า {len(waves)} คลื่นจาก ZIP')
                else:
                    if Path(filename).stat().st_size>2_000_000: raise ValueError('ไฟล์ใหญ่เกิน 2 MB')
                    self.add_custom(load_wave_text(Path(filename).read_text('utf-8'),Path(filename).stem))
            except Exception as e: self.show_error(str(e))

    def edit_wave(self):
        if self.selected_library_index()<0:return
        try:
            self.android_editor.load_wave(self.waves[max(0,self.selected_library_index())]);self.editor_tabs.setCurrentIndex(0);self.wave_tabs.setCurrentIndex(1);self.nav.setCurrentRow(2)
        except Exception as e:self.show_error(str(e))

    def export_android_wave(self):
        if self.selected_library_index()<0:return
        wave=self.waves[max(0,self.selected_library_index())]
        if not wave.android_source:self.show_error('คลื่นนี้เป็นเฟรมดิบ ไม่มีข้อมูลช่วงสำหรับส่งออก .pulse');return
        filename,_=QFileDialog.getSaveFileName(self,'ส่งออก Android pulse','wave.pulse','Android pulse (*.pulse)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:Path(filename).write_text(wave.android_source,'utf-8')
            except Exception as e:self.show_error(str(e))

    def export_wave(self):
        index=self.selected_library_index()
        if index>=0: self.save_json(self.waves[index].document(),'wave.json')

    def save_json(self,data,name):
        filename,_=QFileDialog.getSaveFileName(self,'บันทึกไฟล์',name,'JSON (*.json)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try: Path(filename).write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf-8')
            except Exception as e: self.show_error(str(e))

    def add_segment(self, replace=False):
        ch=self.sequence_channel.currentIndex(); track=self.sequence[ch]
        row=self.sequence_table.currentRow()
        try:
            entry=((self.segment_wave.currentData() or self.waves[self.segment_wave.currentIndex()]),self.segment_seconds.value()/1000,self.selected_profile(self.segment_profile))
            if replace:
                if row<0:return
                track[row]=entry
            elif len(track)<100:
                track.append(entry)
                row=len(track)-1
            else:
                raise ValueError('ลำดับช่องนี้เต็ม 100 ช่วง')
            self.refresh_sequence(row);self.sequence_table.selectRow(row)
            if self.playing and self.play_mode.currentIndex()==1:
                self.sync_live_settings()
        except ValueError as e:self.show_error(str(e))

    def load_segment(self,row,column):
        wave,seconds,profile=self.sequence[self.sequence_channel.currentIndex()][row]
        index=next((i for i,w in enumerate(self.waves) if w==wave),None)
        if index is None:
            self.segment_wave.addItem(wave.name,wave)
            index=self.segment_wave.count()-1
        self.segment_wave.setCurrentIndex(index)
        self.segment_seconds.setValue(round(seconds*1000))
        enabled,low,high,rate,mode=self.segment_profile
        enabled.setChecked(profile is not None)
        if profile:
            low.setValue(profile['low']);high.setValue(profile['high']);rate.setValue(step_milliseconds(profile))
            mode.setCurrentIndex(('hold','triangle','restart').index(profile['mode']))

    def move_segment(self, delta):
        track=self.sequence[self.sequence_channel.currentIndex()]
        row=self.sequence_table.currentRow()
        if row>=0 and 0<=row+delta<len(track):
            track[row],track[row+delta]=track[row+delta],track[row]
            self.refresh_sequence(row+delta);self.sequence_table.selectRow(row+delta)

    def remove_segment(self):
        row=self.sequence_table.currentRow()
        if row>=0:
            self.sequence[self.sequence_channel.currentIndex()].pop(row)
            self.refresh_sequence()

    def refresh_sequence(self, selected=None):
        track=self.sequence[self.sequence_channel.currentIndex()]
        self.sequence_table.setRowCount(len(track))
        for row,(wave,seconds,profile) in enumerate(track):
            description='ตามเป้าหมาย' if profile is None else f"{profile['low']}–{profile['high']} · {step_milliseconds(profile)} ms · "+{'hold':'ค้าง','triangle':'ขึ้นลง','restart':'เริ่มใหม่'}[profile['mode']]
            for col,text in enumerate([wave.name,str(round(seconds*1000)),description]):
                self.sequence_table.setItem(row,col,QTableWidgetItem(text))
        self.sequence_pages.update_total(len(track),selected)

    def export_sequence(self):
        tracks={ch:[dict(wave=w.document(),seconds=s,profile=p) for w,s,p in track] for ch,track in zip(('a','b'),self.sequence)}
        self.save_json(dict(format='coyote-th-sequence',version=2,tracks=tracks),'sequence.json')

    def export_android_sequence(self):
        from android_sequence import export_bundle
        filename,_=QFileDialog.getSaveFileName(self,'ชุดคลื่น Android','android-sequence.zip','ZIP (*.zip)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:
                skipped=export_bundle(filename,self.sequence)
                self.log(f'ส่งออกชุด Android แล้ว • คลื่นที่แปลงไม่ได้ {skipped} ช่วง')
                QMessageBox.information(self,'ชุด Android','นำเข้า ZIP เป็นคลังคลื่น แล้วจัดลำดับตามไฟล์รายการแยก A/B ที่อยู่ใน ZIP จำนวนช่วงที่ไม่มี .pulse: '+str(skipped))
            except Exception as e:self.show_error(str(e))

    def import_sequence(self):
        from intensity_tracks import read_tracks
        filename,_=QFileDialog.getOpenFileName(self,'โหลดลำดับ','','JSON (*.json)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:
                path=Path(filename)
                if path.stat().st_size>5_000_000:raise ValueError('ไฟล์ใหญ่เกิน 5 MB')
                self.sequence=read_tracks(json.loads(path.read_text('utf-8')))
                self.refresh_sequence()
            except Exception as e:self.show_error(str(e))

    def connection_mode(self):
        mode=self.mode_combo.currentIndex()
        self.scan_button.setEnabled(mode==1 and not self.busy); self.device_combo.setEnabled(mode==1)
        self.latest_button.setVisible(mode==1)
        self.latest_button.setEnabled(mode==1 and not self.busy)

    def scan(self): self.command('scan')

    def connect_device(self):
        mode=['demo','ble'][self.mode_combo.currentIndex()]
        arg=None
        if mode=='ble':
            index=self.device_combo.currentIndex()
            if index<0 or index>=len(self.devices): self.show_error('ค้นหาและเลือก COYOTE 3.0 ก่อน'); return
            arg=self.devices[index][0]
        self.command('connect',mode,arg)

    def save_auto_values(self, *_):
        if not self.loading_auto:
            self.auto_values[self.auto_edit_index]=tuple(control.value() for control in self.auto_controls)

    def edit_auto_values(self, index):
        self.auto_edit_index=index
        self.auto_details.setText(PROFILES[index][0]+' · '+PROFILES[index][1])
        self.loading_auto=True
        try:
            for control,value in zip(self.auto_controls,self.auto_values[index]):
                control.setValue(value)
        finally:
            self.loading_auto=False

    def reset_auto_values(self):
        self.auto_values[self.auto_edit_index]=(0,100,100)
        self.edit_auto_values(self.auto_edit_index)

    def source_options(self, mode):
        # Including the immutable wave objects keeps a library update from changing indices mid-session.
        waves=tuple(self.waves[selector.currentIndex()] for selector in self.wave_select)
        if mode in (0,AUDIO_MODE):
            profiles=tuple(self.selected_profile(fields) for fields in self.manual_profiles)
            audio=self.audio_panel.options() if mode==AUDIO_MODE else None
            if mode==AUDIO_MODE and audio is None:
                raise ValueError('เลือกแหล่งเสียงที่หน้าเสียงก่อน')
            return waves,profiles,audio
        if mode==1:
            return tuple(tuple(track) for track in self.sequence)
        if mode==2:
            return self.funscript_panel.path,id(self.funscript_panel.actions),self.funscript_panel.options()
        if mode==AXIOM_MODE:return self.axiom_panel.options()
        values=self.auto_values[mode-3]
        if values[0]>values[1]:
            raise ValueError('สัดส่วนต่ำสุด Auto ต้องไม่เกินสัดส่วนสูงสุด')
        return waves,values

    def playback_source(self, mode, options):
        waves=tuple(self.waves[selector.currentIndex()] for selector in self.wave_select)
        source=dict(mode=mode,segments=[(*waves,3600)],live_manual=mode in (0,AUDIO_MODE),
                    tracks=None,audio=None,funscript=None,script_id=None,auto=None,axiom=None)
        if mode in (0,AUDIO_MODE):
            waves,profiles,audio=options
            source.update(tracks=[[(wave,3600,profile)] for wave,profile in zip(waves,profiles)],
                          audio=self.audio_panel.source(audio) if audio is not None else None)
        elif mode==1:
            if not any(options) and not self.playing:
                raise ValueError('เพิ่มช่วงอย่างน้อยหนึ่งช่องก่อนเริ่ม')
            source['tracks']=options
        elif mode==2:
            source.update(funscript=self.funscript_panel.player(),script_id=options[:2])
        elif mode==AXIOM_MODE:
            source['axiom']=options
        else:
            source.update(auto=mode-3,auto_options=options[1])
        return source

    def civet_config(self):
        if not self.edge_mode.currentIndex():
            return None
        if self.edge_calibration is not None:
            raise ValueError('บันทึกช่วงแรงดันที่วัดให้เสร็จก่อนใช้เกณฑ์ใหม่')
        if self.playing and self.edge_mode.currentIndex()==1 and self.edge_sample is None:
            raise ValueError('เริ่มรับแรงดัน Civet ก่อน')
        config={key:field.value() for key,field in self.edge_fields.items()}
        for key in ('sim','blue_ratio','red_ratio'):
            config.pop(key)
        config['waves']={
            phase:tuple(self.waves[selector.currentIndex()-1] if selector.currentIndex()>0 else None
                        for selector in pair)
            for phase,pair in self.edge_phase_waves.items()}
        config.update(demo=self.edge_mode.currentIndex()==2,
                      channels=((True,True),(True,False),(False,True))[self.edge_channels.currentIndex()])
        return config

    def audio_mode_changed(self, index):
        if index==0 and not self.loading_session and self.play_mode.currentIndex()==AUDIO_MODE:
            self.play_mode.setCurrentIndex(0)

    def play_mode_changed(self, mode):
        if 3<=mode<AUDIO_MODE:
            self.edit_auto_values(mode-3)
        if self.playing and not self.loading_session:
            self.sync_live_settings()
        self.refresh_controls()

    def sync_live_settings(self):
        companion=getattr(self,'client_companion',None)
        if companion and (companion.native.armed or companion.native_pending):
            return
        if not self.playing or self.closing or self.loading_session:
            return
        mode=self.play_mode.currentIndex()
        readers={
            'source':lambda:(mode,self.source_options(mode)),
            'profiles':lambda:[setting.document() for setting in self.settings_panel.settings()],
            'edge':self.civet_config,
            'balance':lambda:tuple(x.value() for x in self.balance),
        }
        changes={}
        for kind,read in readers.items():
            try:
                value=read()
                if value!=self.live_snapshots.get(kind):
                    changes[kind]=self.playback_source(*value) if kind=='source' else value
                    self.live_snapshots[kind]=value
            except (ValueError,TypeError,IndexError) as error:
                message=str(error)
                if self.live_errors.get(kind)!=message:
                    self.live_errors[kind]=message
                    self.status.setText(message)
                    self.log(message)
            else:
                self.live_errors.pop(kind,None)
        if changes:
            self.runner.loop.call_soon_threadsafe(self.runner.engine.update_playback,changes)

    def play(self):
        companion=getattr(self,'client_companion',None)
        if companion and (companion.native.armed or companion.native_pending):
            self.show_error(tr('กดหยุดทั้งหมดในหน้าหลักก่อนกลับมาใช้โหมดเล่นของ Windows'))
            return
        mode=self.play_mode.currentIndex()
        try:
            options=self.source_options(mode)
            config=self.playback_source(mode,options)
            profiles=[s.document() for s in self.settings_panel.settings()]
            edge=self.civet_config()
            love=self.love_panel.linked_config()
        except Exception as error:
            self.show_error(str(error));return
        balance=tuple(x.value() for x in self.balance)
        self.live_snapshots=dict(source=(mode,options),profiles=profiles,edge=edge,balance=balance)
        self.live_errors.clear()
        config.update(limits=[x.value() for x in self.limits],targets=[x.value() for x in self.targets],
                      balance=balance,duration_ms=self.play_duration_ms(),edge=edge,
                      ramp_ms=self.ramp.value(),channel_settings=profiles,love=love,
                      channel_enabled=[w.isChecked() for w in self.channel_power],
                      channel_muted=[w.isChecked() for w in self.channel_mute])
        self.command('start',config)

    def update_love_settings(self, settings):
        self.runner.loop.call_soon_threadsafe(self.runner.engine.love.update,settings)

    def play_duration_ms(self):
        return self.duration.value()

    def live_timing_changed(self, *_):
        if self.playing and not self.loading_session:
            self.runner.loop.call_soon_threadsafe(self.runner.engine.set_live_timing,
                    self.play_duration_ms(),self.ramp.value())

    def live_limit_changed(self, *_):
        companion=getattr(self,'client_companion',None)
        if companion and companion.native.armed:
            companion.run_native(companion.native.update_local_limits([x.value() for x in self.limits]))
            return
        if self.playing and not self.loading_session:
            self.runner.loop.call_soon_threadsafe(self.runner.engine.set_live_limits,
                    tuple(x.value() for x in self.limits),tuple(x.value() for x in self.targets))

    def target_changed(self):
        companion=getattr(self,'client_companion',None)
        if companion and companion.native.armed:
            return
        if self.playing and not self.loading_session:
            values=tuple(x.value() for x in self.targets)
            self.runner.loop.call_soon_threadsafe(self.runner.engine.set_targets,values)

    def change_live_wave(self,ch,index):
        companion=getattr(self,'client_companion',None)
        if companion and companion.native.armed:
            return
        if self.playing and not self.loading_session and self.play_mode.currentIndex() in (0,AUDIO_MODE) and 0<=index<len(self.waves):
            self.runner.loop.call_soon_threadsafe(self.runner.engine.change_manual_wave,ch,self.waves[index])

    def channel_changed(self,ch,enabled):
        if not enabled:
            self.targets[ch].setValue(0)
        self.update_channel_state()
        self.refresh_controls()

    def update_channel_state(self,*_):
        enabled=tuple(w.isChecked() for w in self.channel_power)
        muted=tuple(w.isChecked() for w in self.channel_mute)
        self.runner.loop.call_soon_threadsafe(self.runner.engine.set_channel_state,enabled,muted)

    def toggle_mute(self,checked):
        self.mute_button.setText('ยกเลิก Mute A+B' if checked else 'Mute A+B')
        self.runner.loop.call_soon_threadsafe(self.runner.engine.set_mute,checked)

    def save_recent(self):
        from clip_dialog import ClipDialog
        existing=getattr(self,'recent_dialog',None)
        if existing:
            existing.raise_();existing.activateWindow()
            return
        snapshot=self.history.snapshot()
        if not snapshot.frames:return
        dialog=ClipDialog(self,snapshot)
        self.recent_dialog=dialog
        def finish(result):
            self.recent_dialog=None
            try:
                if result==QDialog.Accepted:self.add_custom_waves(dialog.waves())
            except Exception as error:self.show_error(str(error))
            finally:dialog.deleteLater()
        dialog.finished.connect(finish)
        dialog.show()

    def stop(self):
        companion=getattr(self,'client_companion',None)
        if companion and (companion.native.armed or companion.native_pending):
            companion.set_native(False)
        self.runner.loop.call_soon_threadsafe(setattr,self.runner.engine,'stop_requested',True)
        self.command('stop',force=True)

    def command(self,name,*args,force=False):
        if (self.closing and name!='shutdown') or (self.busy and not force):return
        self.pending+=1; self.busy=True; self.refresh_controls(); self.runner.call(name,*args)

    def finished(self,name,error):
        self.pending=max(0,self.pending-1); self.busy=self.pending>0; self.refresh_controls()
        if error:
            if self.tray and not self.isVisible():
                self.show_main_window()
            self.show_error(error)
        if self.closing and name=='shutdown':
            if error:
                self.closing=False
                result=QMessageBox.question(self,'สถานะหยุดยังไม่ยืนยัน','กรุณาปิดเอาต์พุตที่ตัว COYOTE ก่อน\nต้องการปิดโปรแกรมต่อหรือไม่?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
                if result!=QMessageBox.Yes:return
            self.allow_close=True; self.close()

    def refresh_controls(self):
        self.love_panel.busy=self.busy
        self.love_panel.refresh()
        for accessory in self.accessory_panels.values():
            accessory.busy=self.busy
            accessory.refresh()
        for x in [self.connect_button,self.disconnect_button,self.mode_combo]: x.setEnabled(not self.busy)
        self.connection_mode()
        for x in self.limits+[self.play_mode,self.duration]:x.setEnabled(not self.busy)
        self.ramp.setEnabled(not self.busy)
        for w in (self.axiom_panel.session,self.axiom_panel.length,self.axiom_panel.ramp,self.axiom_panel.ramp_time):w.setEnabled(not self.busy)
        for i,option in enumerate(self.auto_buttons):
            option.setEnabled(not self.busy)
            option.setChecked(self.play_mode.currentIndex()==3+i)
        for x in self.balance:x.setEnabled(not self.busy)
        for control in self.civet_buttons+[self.civet_choice,self.edge_mode,self.edge_channels,self.edge_detect,*self.edge_fields.values()]:
            control.setEnabled(not self.busy)
        editable=not self.busy
        self.civet_latest.setEnabled(editable and bool(self.civet_preferences.value('lastAddress','')))
        self.civet_reset.setEnabled(editable)
        for pair in self.edge_phase_waves.values():
            for selector in pair:selector.setEnabled(editable)
        for control in (*self.civet_power_fields,self.civet_read_power,self.civet_write_power):
            control.setEnabled(editable and self.civet_link is not None)
        self.edge_sim.setEnabled(self.edge_mode.currentIndex()==2)

        self.hardware_apply.setEnabled(self.mode=='ble' and not self.busy)
        for fields in self.manual_profiles:
            for widget in fields:widget.setEnabled(not self.busy)
        self.settings_panel.setEnabled(not self.busy)
        for page in self.editable_pages:page.setEnabled(not self.busy)
        for control in (self.load_session_button,self.save_session_button,self.shortcuts_button):
            control.setEnabled(not self.busy)
        self.play_button.setEnabled(not self.playing and not self.busy and bool(self.mode))
        self.civet_play.setEnabled(self.play_button.isEnabled() and bool(self.edge_mode.currentIndex()))
        self.mute_button.setEnabled(self.playing and not self.busy)
        self.funscript_panel.set_editable(not self.busy)
        for ch in range(2):
            self.channel_power[ch].setEnabled(not self.busy)
            self.channel_mute[ch].setEnabled(not self.busy and self.channel_power[ch].isChecked())
            for control in (self.targets[ch],self.dials[ch],self.footer_targets[ch],self.axiom_panel.maxima[ch],self.axiom_panel.bars[ch]):
                control.setEnabled(not self.busy and self.channel_power[ch].isChecked())
            self.wave_select[ch].setEnabled(not self.busy)
        self.floating.refresh_levels()
        self.refresh_floating_clock()
        # Stop remains reachable during scan, connection, and playback.

    def heartbeat(self):
        self.runner.loop.call_soon_threadsafe(setattr,self.runner.engine,'heartbeat',time.monotonic())
        self.sync_live_settings()
        if self.ble_dirty and self.show_ble.isChecked() and self.log_view.isVisible():
            self.refresh_log_view()

    def handle_event(self,kind,value):
        source,_,event=kind.partition('-')
        if source in self.accessory_panels:
            self.accessory_panels[source].receive(event,value)
            rules=self.offline_rules
            if kind=='paw-trigger' and value[0] in (0x5a,0x5b):
                rules.dispatch(2 if value[0]==0x5a else 3)
            elif kind=='paw-sample':
                pressed=bool(value[0])
                if pressed!=rules.paw_pressed:
                    rules.paw_pressed=pressed
                    rules.dispatch(2 if pressed else 3)
            elif kind=='paw-link':
                rules.paw_pressed=False
            elif kind=='opossum-buttons':
                keys=set(value[1])
                for index,key in enumerate(('A','B','HOME'),4):
                    if key in keys-rules.buttons:
                        rules.dispatch(index)
                rules.buttons=keys
            elif kind=='opossum-link':
                rules.buttons.clear()
            if event in ('link','notice','route'):
                self.log(f'{source} {event} {value}')
            return
        if kind=='status':self.status.setText(value); self.log(value)
        elif kind=='log':self.log(value)
        elif kind=='ble-log':
            self.ble_logs.append(time.strftime('%H:%M:%S')+f'.{int(time.time()*1000)%1000:03d}  '+value)
            self.ble_dirty=True
        elif kind=='wheel-stop':
            self.channel_power[value].setChecked(False)
            self.offline_rules.dispatch(7+value)
            self.log('COYOTE: หยุดช่อง '+'AB'[value]+' จากลูกบิด')
        elif kind=='error':
            self.log(value); self.status.setText(value)
            if self.tray and not self.isVisible():
                self.show_main_window()
        elif kind=='lost':
            self.battery_badge.setText('แบตเตอรี่ —')
            self.badge.setText('การเชื่อมต่อมีปัญหา'); self.status.setText(value); self.log(value)
            for x in self.actual_labels:x.setText('ค่าที่อุปกรณ์ยืนยัน: ไม่ทราบ')
        elif kind=='connected':
            self.mode=value; self.badge.setText({'demo':'โหมดทดลอง • ไม่มีอุปกรณ์','ble':'Bluetooth • COYOTE 3.0','':'ยังไม่ได้เชื่อมต่อ'}[value])
            if not value:
                self.battery_badge.setText('แบตเตอรี่ —')
                for x in self.actual_labels:x.setText('ค่าที่อุปกรณ์ยืนยัน: —')
            if value in ('demo','ble') and not self.companion_mode:self.nav.setCurrentRow(1)
            self.refresh_controls()
        elif kind=='scan':
            self.devices=value; self.device_combo.clear(); self.device_combo.addItems([name+' • '+dev.address for dev,name in value]); self.log(f'พบ COYOTE 3.0 {len(value)} เครื่อง')
            if not value:self.status.setText('สแกนเสร็จแต่ไม่พบ COYOTE 3.0 — ตรวจว่าเปิดเครื่อง อยู่ใกล้คอม และไม่มีมือถือเชื่อมอยู่ แล้วค้นหาอีกครั้ง')
        elif kind=='live-warning':self.status.setText(value);self.log(value)
        elif kind=='love-usb-code':self.love_panel.set_usb_code(value)
        elif kind=='love-usb-link':self.love_panel.set_usb_link(value)
        elif kind=='love-ble-result':
            self.love_panel.show_ble_result(*value)
            self.love_status_panel.show_test(*value)
        elif kind=='love-radio':self.love_status_panel.show_radio(*value)
        elif kind=='love-state':
            self.love_panel.set_active(value)
            self.love_status_panel.set_active(value)
            self.refresh_floating_clock()
        elif kind=='love-tick':
            command,elapsed,remaining,simulated,phase=value
            self.love_panel.tick(command,elapsed,remaining,simulated)
            self.love_status_panel.tick(elapsed,remaining,phase)
            self.refresh_floating_clock()
        elif kind=='love-stopping':self.love_status_panel.set_stopping()
        elif kind=='love-output':self.love_status_panel.show_output(*value)
        elif kind=='love-probe':self.love_panel.mark_probe(*value)
        elif kind=='love-status':
            self.love_panel.status.setText(tr(value));self.log(value)
        elif kind=='audio-levels':self.audio_panel.levels(value)
        elif kind=='battery':self.battery_badge.setText(f'แบตเตอรี่ {value}%' if type(value) is int and 0<=value<=100 else 'แบตเตอรี่ —')
        elif kind=='actual':
            for x,n in zip(self.actual_labels,value):x.setText(f'ค่าที่อุปกรณ์ยืนยัน: {n}')
        elif kind=='civet-devices':
            self.civet_choice.clear();self.civet_choice.addItems(value)
            self.civet_status.setText(f'พบ Civet {len(value)} เครื่อง')
        elif kind=='civet-status':self.civet_status.setText(value)
        elif kind=='civet-link':
            self.offline_rules.previous=None
            self.civet_link=value
            if value is None:
                self.civet_badge.setText('Civet · —')
            else:
                address,battery=value
                self.civet_preferences.setValue('lastAddress',address)
                self.civet_badge.setText(f'Civet · BLE · {battery}%' if battery is not None else 'Civet · BLE')
            self.refresh_controls()
        elif kind=='civet-power':
            for field,setting in zip(self.civet_power_fields,value):field.setValue(setting)
            self.civet_status.setText(tr('ยืนยันค่าประหยัดพลังงานจาก Civet แล้ว'))
        elif kind=='edge-state':
            self.edge_state.setText(tr(value));self.update_civet_plot_limits()
            self.offline_rules.record(time.strftime('%H:%M:%S')+' · '+str(value))
        elif kind=='edge-reading':
            phase,count,low,high=value
            self.civet_plot.thresholds=(low,high);self.civet_plot.update()
            self.edge_state.setText(tr(phase)+f'  ·  {count}  ·  🔵 {low:.2f}  🔴 {high:.2f} kPa')
        elif kind=='civet-pressure':
            if self.edge_mode.currentIndex()!=2:self.show_civet_pressure(value)
            self.offline_rules.pressure(value)
        elif kind=='playing':
            if value:
                self.playback_plot.reset();self.history.reset();self.clip_button.setEnabled(False)
            self.offline_rules.previous=None
            self.offline_rules.last_fire.clear()
            self.playing=value
            if not value:
                self.progress.setValue(0);self.plot_b.update()
                self.footer_time.setText('00:00 / —')
                for x in self.targets:x.setValue(0)
                for x in self.command_labels:x.setText('0')
                self.lcd.setText('หยุดแล้ว')
                self.mute_button.setChecked(False);self.mute_button.setText('Mute A+B')
                if self.mode=='demo':
                    for item in self.actual_labels:item.setText('ค่าจำลอง: 0')
            self.refresh_controls()
        elif kind=='tick':
            if 'axiom' in value:self.axiom_panel.status.setText(value['axiom'])
            if 'script_time' in value:
                position,end=value['script_time']
                self.funscript_panel.position.setText(f'Funscript  {position:.3f} / {end:.3f} s')
            elif self.funscript_panel.position.text()!='—':
                self.funscript_panel.position.setText('—')
            for x,n in zip(self.command_labels,value['command']):x.setText(str(n))
            if self.mode=='demo':
                for x,n in zip(self.actual_labels,value['command']):x.setText(f'ค่าจำลอง: {n}')
            self.playback_plot.feed_rows(self.history.feed(value['frames'],value['command']))
            self.plot_b.update()
            self.clip_button.setEnabled(True)
            self.playback_waves.setText('A '+value['wave_names'][0]+' | B '+value['wave_names'][1])
            elapsed=int(value['elapsed']);remaining=max(0,int(value['remaining']))
            self.progress.setValue(int(100*elapsed/max(1,elapsed+remaining)))
            self.footer_time.setText(f'{elapsed//60:02}:{elapsed%60:02} / {remaining//60:02}:{remaining%60:02}')
            self.refresh_floating_clock()
            states=['OFF '+ch if not enabled else 'MUTE '+ch
                    for ch,enabled,gated in zip('AB',value.get('enabled',(True,True)),value.get('gated',())) if gated]
            marker=(' · '+', '.join(states)) if states else ''
            self.lcd.setText(f'A {value["command"][0]:02d}     B {value["command"][1]:02d}{marker}\nเล่น {elapsed//60:02}:{elapsed%60:02}  |  เหลือ {remaining//60:02}:{remaining%60:02}')
            if 'profiles' in value:
                self.profile_status.setText(' | '.join(f'{"AB"[i]}: สูงสุด {s["limit"]} • อุ่น {s["warm"]}% • สะสม {s["heat"]}% • เพิ่ม {s["extra"]}+{s["variation"]}'+(' • พัก' if s['gated'] else '') for i,s in enumerate(value['profiles'])))
        elif kind=='segment':
            pass

    def show_log_page(self,start,end):
        self.log_view.setText('\n'.join(self.log_lines[start:end]) or '—')

    def refresh_log_view(self, *_):
        import textwrap
        was_last=self.log_pages.index==max(0,len(self.log_lines)-1)//self.log_pages.page_size
        entries=self.ble_logs if self.show_ble.isChecked() else self.logs
        self.log_lines=[piece for entry in entries for line in entry.splitlines()
                        for piece in (textwrap.wrap(line,90) or [''])]
        self.log_pages.update_total(len(self.log_lines),max(0,len(self.log_lines)-1) if was_last else None)
        self.ble_dirty=False

    def log(self,text):
        text=time.strftime('%H:%M:%S')+'  '+str(text); self.logs.append(text); self.logs=self.logs[-500:]
        if hasattr(self,'log_view') and not self.show_ble.isChecked():
            self.refresh_log_view()

    def show_help(self):
        from help_text import HELP
        page=self.pages.currentIndex()
        if self.companion_mode and page==3:
            page=6
        tabs={0:self.device_tabs,1:self.playback_tabs,2:self.wave_tabs}
        subpage=tabs[page].currentIndex() if page in tabs else 0
        if page==1 and subpage==3:
            from axiom_ui import HELP as AXIOM_HELP
            english=self.language_choice.currentData()=='en'
            QMessageBox.information(self,'Axiom','\n\n'.join(k+'\n'+v[int(english)] for k,v in AXIOM_HELP.items()))
            return
        if self.companion_mode and page==1 and subpage>=4:
            page,subpage=subpage-1,0
        if page==0:
            subpage=(2 if self.coyote_tabs.currentIndex()==1 else 0, 1,
                     3+self.love_tabs.currentIndex(), 5, 6)[subpage]
        thai_title,thai_body,english_title,english_body=HELP[page,subpage]
        english=self.language_choice.currentData()=='en'
        QMessageBox.information(self,english_title if english else thai_title,english_body if english else thai_body)

    def inspect_love_status(self, index):
        if self.love_tabs.widget(index) is self.love_status_panel and self.love_status_panel.radio[0] is None:
            self.read_love_radio()

    def run_device_accessory(self, kind, action, value):
        self.command('device_accessory',kind,action,value,force=action=='stop')

    def read_love_radio(self):
        if not self.closing and self.love_status_panel.radio[0] != 'READING':
            self.love_status_panel.show_radio('READING', None, None)
            asyncio.run_coroutine_threadsafe(self.runner.engine.read_love_radio(),self.runner.loop)

    def show_error(self,text):
        self.log(text)
        QMessageBox.warning(self,'ตรวจสอบการทำงาน',text)

    def export_log(self):
        filename,_=QFileDialog.getSaveFileName(self,'บันทึกสถานะ','coyote-log.txt','Text (*.txt)',options=QFileDialog.Option.DontUseNativeDialog)
        if filename:
            try:Path(filename).write_text('\n'.join(self.ble_logs if self.show_ble.isChecked() else self.logs),'utf-8')
            except Exception as e:self.show_error(str(e))

    def closeEvent(self,event):
        if self.allow_close:
            self.timer.stop()
            self.floating.close()
            self.runner.loop.call_soon_threadsafe(self.runner.loop.stop)
            if self.tray:
                self.tray.hide()
                QApplication.instance().setQuitOnLastWindowClosed(True)
                QTimer.singleShot(0, QApplication.instance().quit)
            elif self.companion_mode:
                QTimer.singleShot(0, QApplication.instance().quit)
            event.accept()
            return
        event.ignore()
        if self.closing:
            return
        if self.companion_mode:
            self.hide()
            return
        if not self.tray or not QSystemTrayIcon.isSystemTrayAvailable():
            self.request_exit()
            return
        self.hide()
        if self.busy or self.playing or self.love_panel.active or self.opossum_panel.playing:
            self.show_floating()
        if self.tray.supportsMessages() and not self.appearance_settings.value('trayHintShown', False, type=bool):
            self.appearance_settings.setValue('trayHintShown', True)
            self.tray.showMessage('DG-LAB TH Community', tr('โปรแกรมยังอยู่ใน System Tray ใช้เมนูที่ไอคอนเพื่อเปิด หยุด หรือออก'))

def main():
    global app, window  # Keep Qt ownership roots alive through interpreter teardown.
    if '--self-test' in sys.argv:
        import qrcode
        from bleak.backends.winrt.client import BleakClientWinRT
        from bleak.backends.winrt.scanner import BleakScannerWinRT
        import sounddevice,soundfile,zxingcpp,numpy
        import pyaudiowpatch
        from wave_qr import parse_qr
        from love_spouse import FAMILY, manufacturer_payload, windows_command_uuid
        from winrt.windows.devices.bluetooth.genericattributeprofile import GattServiceProvider
        assert GattServiceProvider is not None
        assert manufacturer_payload(FAMILY,0).hex()=="6db643ce97fe427ce5157d"
        assert str(windows_command_uuid(FAMILY,0))=='19008b4a-7ac1-a7a5-f5c9-5314fb7a5b67'
        waves=presets()
        assert parse_qr(waves[0].android_source).frames==waves[0].frames
        assert sounddevice.get_portaudio_version()
        assert pyaudiowpatch.get_portaudio_version()
        assert 'WAV' in soundfile.available_formats()
        assert zxingcpp.read_barcodes(qrcode.make('runtime-qr').convert('RGB'))[0].text=='runtime-qr'
        buffer=io.BytesIO();qrcode.make('offline-runtime-test').save(buffer,format='PNG')
        async def check():
            engine=Engine(lambda *_:None)
            await engine.connect('demo')
            await engine.start(dict(limits=[10,10],targets=[2,2],balance=[0]*4,seconds=1,ramp=2,segments=[(waves[0],waves[1],1)]))
            await engine.task
            await engine.disconnect()
            if '--check-windows-ble' in sys.argv:
                return await engine.test_love_ble()
            return None
        ble_passed=asyncio.run(check())
        Path(sys.argv[sys.argv.index('--self-test')+1]).write_text(json.dumps({'ok':ble_passed is not False,'presets':len(waves),'qr_bytes':len(buffer.getvalue()),'ble_winrt_imports':True,'wasapi_backend':True,'demo_timer_stop':True,'love_spouse_gatt_imports':True,'windows_ble_diagnostic':ble_passed,'hardware_tested':False},indent=2),'utf-8')
        return
    QLocale.setDefault(QLocale(QLocale.English,QLocale.UnitedStates))
    app=QApplication(sys.argv); app.setApplicationName('DGLABTHCommunity'); app.setApplicationDisplayName('DG-LAB TH Community'); app.setOrganizationName('CommunityTools')
    app.setStyle('Fusion')
    app.setWindowIcon(QIcon(str(Path(__file__).with_name('app_logo.ico'))))
    companion='--client-companion' in sys.argv
    if companion:
        app.setApplicationDisplayName('DG-LAB TH Companion')
        app.setQuitOnLastWindowClosed(False)
    window=MainWindow(companion=companion)
    if companion:
        from client_companion import ClientCompanion
        index=sys.argv.index('--client-companion')
        window.client_companion=ClientCompanion(window,*sys.argv[index+1:index+3])
    else:
        window.showMaximized()
    if '--screenshot' in sys.argv:
        index=sys.argv.index('--screenshot'); dest=sys.argv[index+1]
        page=int(sys.argv[sys.argv.index('--screenshot-page')+1]) if '--screenshot-page' in sys.argv else 1
        window.nav.setCurrentRow(page)
        if page==3:
            window.android_editor.template.setCurrentIndex(9);window.android_editor.load_preset()
        QTimer.singleShot(800,lambda:(window.grab().save(dest),window.request_exit()))
    result=app.exec()
    window.runner.thread.join(timeout=4)
    sys.exit(result)

if __name__=='__main__':main()
