"""Click a caption for help, or inspect actions without activating them."""

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QAbstractButton, QAbstractItemView, QAbstractSpinBox, QComboBox, QDialog, QFileDialog,
    QFormLayout, QGroupBox, QHeaderView, QLabel, QLineEdit, QListWidget, QMessageBox,
    QTabBar, QWidget,
)

from appearance import tr
from auto_play import PROFILES
from help_details import DETAILS, OPTION_DETAILS
from help_text import HELP
from ui_strings import EN

ENGLISH_KEYS = {value:key for key,value in EN.items()}


def key_for(caption):
    return caption if caption in DETAILS else ENGLISH_KEYS.get(caption,caption)


def set_help(widget, key):
    widget.setProperty('helpKey',key)
    return widget


def caption_for(widget):
    if isinstance(widget,(QLabel,QAbstractButton)):
        return widget.text().strip()
    if isinstance(widget,QGroupBox):
        return widget.title()
    return tr(widget.accessibleName() or widget.property('helpCaption') or '')


class NameHelp(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window=window
        self.dialog=None
        self.active=False
        self.index(window)
        QApplication.instance().installEventFilter(self)

    def set_active(self, active):
        self.active=active
        if active:
            self.window.setCursor(Qt.CursorShape.WhatsThisCursor)
        else:
            self.window.unsetCursor()

    def index(self, root):
        for form in root.findChildren(QFormLayout):
            for row in range(form.rowCount()):
                label_item=form.itemAt(row,QFormLayout.ItemRole.LabelRole)
                field_item=form.itemAt(row,QFormLayout.ItemRole.FieldRole)
                if not label_item or not isinstance(label_item.widget(),QLabel):
                    continue
                caption=label_item.widget()
                field=field_item.widget() if field_item else None
                key=(field.property('helpKey') if field else None) or key_for(caption.text())
                set_help(caption,key)
                if field:
                    set_help(field,key)
                    field.setProperty('helpCaption',caption.text())
        for label in root.findChildren(QLabel):
            key=label.property('helpKey') or key_for(label.text())
            if key in DETAILS and not (label.textInteractionFlags() & Qt.TextInteractionFlag.TextSelectableByMouse):
                set_help(label,key)
                label.setCursor(Qt.CursorShape.WhatsThisCursor)
                if not label.toolTip():
                    label.setToolTip(tr('คลิกชื่อเพื่อดูคำอธิบาย'))
        for button in root.findChildren(QAbstractButton):
            key=key_for(button.text())
            if not button.property('helpKey') and key in DETAILS:
                set_help(button,key)
        root.setProperty('nameHelpIndexed',True)

    def _inside(self, widget):
        while widget is not None:
            if widget is self.window or widget is self.window.floating:
                return True
            widget=widget.parentWidget()
        return False

    def _localized(self, pair):
        return pair[1] if self.window.language_choice.currentData()=='en' else pair[0]

    def lookup(self, widget, position=None):
        caption=caption_for(widget)
        key=widget.property('helpKey') or key_for(caption)
        if key in DETAILS:
            if key!=caption and key.startswith('ab.') and not caption:
                caption=widget.accessibleName()
            return caption or tr(key),self._localized(DETAILS[key])
        if isinstance(widget,QAbstractButton):
            for name,description in PROFILES:
                if caption==name:
                    english={
                        'The Tease':'Build, back off, and repeat.',
                        'The Slow Burner':'Rise gradually toward a late peak.',
                        'The Wildcard':'Vary the level in randomly shaped blocks.',
                        'The Relentless':'Ramp up and hold the resulting level.',
                        'The Gentle One':'Use gentle swells with regular breaks.',
                        'The Drill Sergeant':'Alternate firm intervals and fixed rests.',
                        'The Metronome':'Build for five seconds, fall for five seconds, and repeat.',
                        'The Tidal':'Rise and fall in long, smooth cycles.',
                        'The Staircase':'Increase through a series of held levels.',
                        'The Jolt':'Alternate silent periods and short bursts.',
                    }[name]
                    return name,self._localized((description,english))
        if isinstance(widget,QTabBar) and position is not None:
            i=widget.tabAt(position)
            if i<0:
                return None
            area=widget.parentWidget()
            groups=(self.window.device_tabs,self.window.playback_tabs,self.window.wave_tabs)
            if area in groups:
                content=HELP[groups.index(area),i]
                return content[2:] if self.window.language_choice.currentData()=='en' else content[:2]
            caption=widget.tabText(i)
            return self.section_help(caption)
        if isinstance(widget,QHeaderView) and position is not None and widget.orientation()==Qt.Orientation.Horizontal:
            col=widget.logicalIndexAt(position)
            cell=widget.model().headerData(col,Qt.Orientation.Horizontal) if col>=0 else None
            if isinstance(cell,str):
                return self.section_help(cell)
        if isinstance(widget.parentWidget(),QAbstractItemView) and position is not None:
            view=widget.parentWidget()
            combo=view.parentWidget()
            while combo is not None and not isinstance(combo,QComboBox):
                combo=combo.parentWidget()
            if combo is not None:
                index=view.indexAt(position)
                option=index.data() if index.isValid() else None
                if isinstance(option,str):
                    key=ENGLISH_KEYS.get(option,option)
                    if key in OPTION_DETAILS:
                        return option,self._localized(OPTION_DETAILS[key])
                    context=self.lookup(combo)
                    if context:
                        return option,context[1]
        if isinstance(widget.parentWidget(),QListWidget) and position is not None:
            listing=widget.parentWidget()
            item=listing.itemAt(position)
            if item and listing is self.window.nav:
                content=HELP[listing.row(item),0]
                return content[2:] if self.window.language_choice.currentData()=='en' else content[:2]
            if item:
                return item.text(),self._localized((
                    'ติ๊กเพื่อรวมรายการนี้ในการเลือก บันทึกเพื่อยืนยันรายการที่ติ๊ก',
                    'Check this item to include it and save to confirm the selected items.'))
        if isinstance(widget,QLineEdit) and widget.placeholderText():
            caption=widget.placeholderText()
            key=key_for(caption)
            if key in DETAILS:
                return caption,self._localized(DETAILS[key])
        if isinstance(widget,QGroupBox) and caption:
            return self.section_help(caption)
        if caption and isinstance(widget,(QAbstractButton,QLabel)):
            return self.section_help(caption)
        return None

    def section_help(self, caption):
        key=key_for(caption)
        if key in DETAILS:
            return caption,self._localized(DETAILS[key])
        page=self.window.nav.currentRow()
        tabs={0:self.window.device_tabs,1:self.window.playback_tabs,2:self.window.wave_tabs}
        subpage=tabs[page].currentIndex() if page in tabs else 0
        content=HELP.get((page,subpage))
        if content:
            return caption,self._localized((content[1],content[3]))
        return None

    def show(self, title, text):
        if self.dialog is not None:
            self.dialog.close()
        parent=QApplication.activeModalWidget() or QApplication.activeWindow() or self.window
        dialog=QMessageBox(QMessageBox.Icon.Information,title,text,QMessageBox.StandardButton.Ok,parent)
        dialog.setModal(False)
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        if self.window.playing or self.window.love_panel.active:
            escape=QShortcut(QKeySequence('Escape'),dialog)
            escape.activated.connect(self.window.stop)
        self.dialog=dialog
        dialog.finished.connect(lambda _:self.clear_dialog(dialog))
        dialog.show()

    def clear_dialog(self, dialog):
        if self.dialog is dialog:
            self.dialog=None

    def eventFilter(self, watched, event):
        kind=event.type()
        if kind==QEvent.Type.Show and isinstance(watched,QDialog) and not isinstance(watched,(QFileDialog,QMessageBox)):
            if self._inside(watched) and not watched.property('nameHelpIndexed'):
                self.index(watched)
            return False
        if kind not in (QEvent.Type.MouseButtonPress,QEvent.Type.MouseButtonRelease) or not isinstance(watched,QWidget):
            return False
        if not self._inside(watched) or isinstance(watched.window(),(QMessageBox,QFileDialog)):
            return False
        if watched in (self.window.help_button,self.window.inspect_help_button):
            return False
        point=event.globalPosition().toPoint()
        widget=watched
        if self.active:
            # Disabled controls can still be inspected. Qt may dispatch their click to an ancestor.
            under=QApplication.widgetAt(point)
            if under is not None and self._inside(under):
                widget=under
        right=event.button()==Qt.MouseButton.RightButton
        if not right and event.button()!=Qt.MouseButton.LeftButton:
            return False
        selectable=isinstance(widget,QLabel) and bool(
            widget.textInteractionFlags() & Qt.TextInteractionFlag.TextSelectableByMouse)
        if selectable and not self.active:
            return False
        direct=isinstance(widget,QLabel) and (
            bool(widget.property('helpKey')) or key_for(widget.text()) in DETAILS)
        if not (self.active or direct or right):
            return False
        current=widget
        while current is not None and current is not self.window:
            if current in (self.window.help_button,self.window.inspect_help_button):
                return False
            if right and not self.active and isinstance(current,(QLineEdit,QAbstractSpinBox)):
                return False
            if isinstance(current,QGroupBox) and current.mapFromGlobal(point).y()>current.fontMetrics().height()+7:
                return False
            if not isinstance(current,QLabel) or direct or self.active or right:
                resolved=self.lookup(current,current.mapFromGlobal(point))
                if resolved:
                    if kind==QEvent.Type.MouseButtonRelease:
                        self.show(*resolved)
                    return True
            current=current.parentWidget()
        return False
