"""Floating playback controls and Windows notification-area actions."""

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QLayout, QMenu, QPushButton,
    QSystemTrayIcon, QWidget,
)

from appearance import tr, translate_tree
from name_help import set_help


class FloatingControls(QWidget):
    def __init__(self, window):
        super().__init__(None, Qt.Tool | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        self.setObjectName('floatingControls')
        self.setAttribute(Qt.WA_QuitOnClose, False)
        self.window = window
        self.settings = window.appearance_settings
        self.position = self.settings.value('floatingPosition', type=QPoint) if self.settings.contains('floatingPosition') else None
        self.setWindowIcon(window.windowIcon())

        row = QHBoxLayout(self)
        row.setContentsMargins(10, 8, 10, 8)
        row.setSpacing(5)
        row.setSizeConstraint(QLayout.SetFixedSize)
        self.channels = []
        for ch, target in zip('AB', window.targets):
            badge = set_help(QLabel(ch), 'ระดับเป้าหมาย')
            badge.setObjectName(f'floatingChannel{ch}')
            badge.setAlignment(Qt.AlignCenter)
            row.addWidget(badge)
            level = set_help(QLabel(), 'ระดับเป้าหมาย')
            level.setObjectName('floatingLevel')
            level.setAlignment(Qt.AlignCenter)
            level.setFixedSize(47, 30)
            minus = set_help(QPushButton('−'), f'ลดเป้าหมาย {ch}')
            plus = set_help(QPushButton('+'), f'เพิ่มเป้าหมาย {ch}')
            for button, action in ((minus, target.stepDown), (plus, target.stepUp)):
                button.setFixedWidth(31)
                button.clicked.connect(action)
            row.addWidget(minus)
            row.addWidget(level)
            row.addWidget(plus)
            if ch == 'A':
                row.addSpacing(6)
            self.channels.append((target, level, minus, plus))
            target.valueChanged.connect(self.refresh_levels)
        row.addSpacing(7)
        self.clock = set_help(QLabel(), 'เวลาเล่น / เวลาเหลือ')
        self.clock.setObjectName('floatingClock')
        self.clock.setAlignment(Qt.AlignCenter)
        self.clock.setFixedWidth(126)
        row.addWidget(self.clock, 1)

        self.pin = set_help(QPushButton('ปักหมุด'), 'ปักหมุด')
        self.pin.setCheckable(True)
        self.pin.setChecked(self.settings.value('floatingPinned', True, type=bool))
        self.setWindowFlag(Qt.WindowStaysOnTopHint, self.pin.isChecked())
        self.pin.toggled.connect(self.set_pinned)
        row.addWidget(self.pin)
        self.stop_button = set_help(QPushButton('■ หยุด · Esc'), '■  หยุดทั้งหมด   Esc')
        self.stop_button.setObjectName('stop')
        self.stop_button.clicked.connect(window.stop)
        row.addWidget(self.stop_button)
        self.escape = QShortcut(QKeySequence('Escape'), self)
        self.escape.activated.connect(window.stop)
        self.refresh_levels()
        self.set_clock(window.footer_time.text())

    def retranslate(self, language):
        self.setWindowTitle(tr('แผงควบคุมลอย') + ' · DG-LAB TH')
        self.pin.setToolTip(tr('แสดงแผงลอยเหนือหน้าต่างอื่น'))
        self.clock.setToolTip(tr('เวลาเล่น / เวลาเหลือ'))
        self.stop_button.setAccessibleName(tr('หยุดทั้งหมด'))
        for ch, (_, level, minus, plus) in zip('AB', self.channels):
            level.setAccessibleName(tr('ระดับเป้าหมาย') + ' ' + ch)
            for button, caption in ((minus, f'ลดเป้าหมาย {ch}'), (plus, f'เพิ่มเป้าหมาย {ch}')):
                button.setAccessibleName(tr(caption))
                button.setToolTip(tr(caption))
        translate_tree(self, language)

    def refresh_levels(self, *_):
        for target, level, minus, plus in self.channels:
            value = target.value()
            level.setText(str(value))
            level.setAccessibleDescription(str(value))
            enabled = target.isEnabled()
            level.setEnabled(enabled)
            minus.setEnabled(enabled and value > target.minimum())
            plus.setEnabled(enabled and value < target.maximum())

    def set_clock(self, text):
        self.clock.setText(text)

    def present(self):
        if not self.isVisible():
            self.adjustSize()
            screen = QApplication.screenAt(self.position) if self.position is not None else None
            area = (screen or self.window.screen()).availableGeometry()
            frame = self.frameGeometry()
            location = self.position if screen else area.bottomRight() - QPoint(frame.width() + 13, frame.height() + 13)
            self.move(max(area.left(), min(location.x(), area.right() - frame.width() + 1)),
                      max(area.top(), min(location.y(), area.bottom() - frame.height() + 1)))
            self.show()
        self.raise_()
        self.activateWindow()

    def set_pinned(self, pinned):
        visible = self.isVisible()
        self.remember_position()
        self.settings.setValue('floatingPinned', pinned)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, pinned)
        if visible:
            self.present()

    def remember_position(self):
        if self.isVisible():
            self.position = self.pos()
            self.settings.setValue('floatingPosition', self.position)

    def closeEvent(self, event):
        self.remember_position()
        super().closeEvent(event)


class TrayControls(QSystemTrayIcon):
    def __init__(self, window):
        icon = window.windowIcon()
        if icon.isNull():
            icon = QIcon(QApplication.instance().windowIcon())
        super().__init__(icon, window)
        self.setToolTip('DG-LAB TH Community')
        self.menu = QMenu(window)
        self.actions = [
            (self.menu.addAction(''), 'แสดงหน้าต่างหลัก', window.show_main_window),
            (self.menu.addAction(''), 'แผงควบคุมลอย', window.floating.present),
            (self.menu.addAction(''), 'หยุดทั้งหมด', window.stop),
        ]
        self.menu.addSeparator()
        self.actions.append((self.menu.addAction(''), 'ออกจากโปรแกรม', window.request_exit))
        for action, _, callback in self.actions:
            action.triggered.connect(callback)
        self.activated.connect(self.activate)
        self.messageClicked.connect(window.show_main_window)
        self.setContextMenu(self.menu)
        self.retranslate()

    def retranslate(self):
        for action, caption, _ in self.actions:
            action.setText(tr(caption))

    def activate(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.parent().show_main_window()
