from string import Template

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor,QIcon,QPainter,QPalette,QPixmap
from PySide6.QtWidgets import (QApplication,QLabel,QAbstractButton,QGroupBox,QComboBox,
    QListWidget,QTabWidget,QAbstractSpinBox,QTableWidget,QWidget)

THEMES = {
    # Each row defines: window, panel, main text, muted text, accent, and border RGB hex.
    'oled_teal': ('มืดสนิท OLED / เขียวมิ้นต์', '000000 0B0E14 F1F5F9 94A3B8 2DD4BF 202736', True),
    'thai_gold': ('ทองไทย (หมีโซ่ทอง)', '000000 120F08 FEF9E7 D6C79C FDE047 CA8A04', True),
    'crimson_red': ('แดงชาด (Crimson)', '000000 13080A FFF5F5 D4A5AC F87171 7F1D1D', True),
    'night': ('มืด', '1A252F 2C3640 E6E8EA 969FA8 959EA7 4C555D', True),
    'light': ('สว่าง', 'F6F9FF F2F7FE 4F565A 6B7175 697278 D0D5D8', False),
    'charcoal_pink': ('ถ่านดำ / ชมพู', '1A1A1D 2C2C2F FCE7EF F084AE EC6599 4C4C4F', True),
    'deepsea_cream': ('น้ำเงินทะเล / ครีม', 'FBF9F7 FAF6F3 08153E 596DAD 122E8A B3BCDA', False),
    'vine_purple_tea_green': ('ม่วง / เขียวชา', '574F97 655D9F FEFEFD D7EAB7 D7EAB7 7C76AE', True),
    'offwhite_camellia': ('ขาวนวล / คามีเลีย', 'FAF2F3 F7ECED 681420 A84C59 CE2840 F7BCC4', False),
    'dark_blue_clear_blue': ('น้ำเงินเข้ม / ฟ้าใส', '113056 244164 F2FAFA BBE5E4 91D5D3 455E7B', True),
    'klein_yellow': ('น้ำเงินไคลน์ / เหลือง', '002EA6 143FAD FFFCEE FFF0A6 FFE76F 385CBA', True),
    'mars_green_rose': ('เขียวมาร์ส / กุหลาบ', '01635F 156F6C FFFDFE FBE3EE FAD7E7 398582', True),
    'hermes_orange_navy': ('ส้ม / กรมท่า', '000026 141437 FFEFE2 FFAB6A FF770F 383856', True),
    'tiffany_blue_cheese': ('ฟ้าทิฟฟานี / ครีมชีส', 'FCFBEF FBFAE8 385D59 587774 4A7B76 C3DDDA', False),
    'china_red_yellow': ('แดงจีน / เหลือง', 'FDF7EE FCF3E7 730000 C63B3B E10000 FFADAD', False),
    'vandyke_brown_khaki': ('น้ำตาลแวนไดก์ / กากี', 'F0EAE3 EAE0D6 21140F 6C5C55 492D22 C5BCB8', False),
    'prussian_blue_fog': ('น้ำเงินปรัสเซีย / เทาหมอก', 'F5F2F0 F1ECE9 001625 4B6D84 003153 ADBDC8', False),
    'midnight_blue': ('น้ำเงินเที่ยงคืน', '142240 27344F EBF1FD 99B8F5 6F9BF1 48536A', True),
    'forest_green': ('เขียวป่า', '16332A 29433B EFF9F1 ADDEB6 7BC98A 496059', True),
    'classic': ('คลาสสิก', '111111 242424 FDFCF4 F6EEC8 F1E3A6 454545', True),
}


def mix(first, second, fraction):
    a, b = QColor(first), QColor(second)
    return QColor(*(round(x + (y - x) * fraction)
                    for x, y in zip(a.getRgb()[:3], b.getRgb()[:3]))).name()


def theme_colors(mode):
    _, colors, dark = THEMES[mode]
    window, panel, text, muted, accent, border = ('#' + rgb for rgb in colors.split())
    channel_a, channel_b = ('#7be9d7', '#d0c1ff') if dark else ('#005d57', '#44318c')
    return dict(window=window, panel=panel, text=text, muted=muted, accent=accent, border=border,
                input=mix(window, '#000000' if dark else '#ffffff', .24 if dark else .56),
                button=mix(panel, text, .06), hover=mix(panel, text, .14),
                selection=mix(window, accent, .19), disabled=mix(window, text, .42),
                channel_a=channel_a, channel_b=channel_b, light=not dark,
                channel_a_bg=mix(window, channel_a, .15), channel_b_bg=mix(window, channel_b, .15))


def add_theme_choices(combo):
    combo.addItem('ตามระบบ', 'system')
    for mode, (caption, _, _) in THEMES.items():
        colors = theme_colors(mode)
        swatch = QPixmap(18, 14)
        swatch.fill(Qt.GlobalColor.transparent)
        painter = QPainter(swatch)
        painter.fillRect(0, 1, 18, 12, QColor(colors['border']))
        painter.fillRect(1, 2, 8, 10, QColor(colors['panel']))
        painter.fillRect(9, 2, 8, 10, QColor(colors['accent']))
        painter.end()
        combo.addItem(QIcon(swatch), caption, mode)
    combo.setMaxVisibleItems(combo.count())

def tr(text):
    from ui_strings import translated
    app=QApplication.instance()
    return translated(text) if app and app.property('coyote_language')=='en' else text

def apply_theme(style, preference):
    app=QApplication.instance()
    if preference not in THEMES:
        preference = 'light' if app.styleHints().colorScheme() == Qt.ColorScheme.Light else 'oled_teal'
    colors = theme_colors(preference)
    palette=QPalette()
    for role, token in (
        ('Window','window'), ('WindowText','text'), ('Base','input'), ('AlternateBase','panel'),
        ('Text','text'), ('Button','button'), ('ButtonText','text'), ('Highlight','selection'),
        ('HighlightedText','text'), ('ToolTipBase','panel'), ('ToolTipText','text'),
        ('Mid','border'), ('PlaceholderText','muted'), ('Link','channel_a'), ('LinkVisited','channel_b')):
        palette.setColor(getattr(QPalette.ColorRole, role), QColor(colors[token]))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(colors['disabled']))
    app.setProperty('coyote_light_theme', colors['light'])
    app.setPalette(palette)
    app.setStyleSheet(Template(style).substitute(colors))

def translate_tree(root,language):
    from ui_strings import translated
    def apply(widget,key,read,write):
        current=read()
        if not isinstance(current,str) or not current:return
        state=widget.__dict__.setdefault('_ui_translation',{})
        original,last=state.get(key,(current,current))
        if current!=last:original=current
        result=translated(original) if language=='en' else original
        if result!=current:write(result)
        state[key]=(original,result)

    for widget in root.findChildren(QWidget):
        if isinstance(widget,(QLabel,QAbstractButton)):
            apply(widget,'text',widget.text,widget.setText)
        if isinstance(widget,QListWidget) and widget.objectName()=='navigation':
            for i in range(widget.count()):
                item=widget.item(i);apply(widget,i,item.text,item.setText)
        elif isinstance(widget,QGroupBox):apply(widget,'title',widget.title,widget.setTitle)
        elif isinstance(widget,QComboBox):
            for i in range(widget.count()):
                apply(widget,i,lambda i=i:widget.itemText(i),lambda text,i=i:widget.setItemText(i,text))
        elif isinstance(widget,QTabWidget):
            for i in range(widget.count()):
                apply(widget,i,lambda i=i:widget.tabText(i),lambda text,i=i:widget.setTabText(i,text))
        elif hasattr(widget,'suffix'):apply(widget,'suffix',widget.suffix,widget.setSuffix)
        elif isinstance(widget,QTableWidget):
            for i in range(widget.columnCount()):
                item=widget.horizontalHeaderItem(i)
                if item:apply(widget,i,item.text,item.setText)
