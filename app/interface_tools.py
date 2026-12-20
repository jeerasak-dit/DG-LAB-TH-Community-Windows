from appearance import tr
from PySide6.QtCore import Qt,QPointF,Signal
from PySide6.QtGui import QPainter,QPen,QPolygonF
from PySide6.QtWidgets import QApplication
from PySide6.QtWidgets import (QDialog,QDialogButtonBox,QVBoxLayout,QListWidget,
    QListWidgetItem,QLineEdit,QLabel,QWidget,QHBoxLayout,QPushButton)

def choose_tags(parent, existing, selected):
    dialog=QDialog(parent)
    dialog.setWindowTitle(tr('จัดแท็กคลื่น'))
    dialog.resize(430,440)
    layout=QVBoxLayout(dialog)
    layout.addWidget(QLabel(tr('ติ๊กเลือกได้หลายแท็ก หรือพิมพ์แท็กใหม่')))
    listing=QListWidget()
    listing.setProperty('helpKey','แท็กคลื่น')
    listing.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    listing.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    listing.setMinimumHeight(244)
    layout.addWidget(listing)
    from paging import Pages
    def show_page(start,end):
        for i in range(listing.count()):
            listing.item(i).setHidden(not start<=i<end)
    pages=Pages(7,show_page)
    layout.addWidget(pages)
    def add(tag,checked):
        for i in range(listing.count()):
            item=listing.item(i)
            if item.text()==tag:
                if checked:item.setCheckState(Qt.Checked)
                return
        item=QListWidgetItem(tag,listing)
        item.setCheckState(Qt.Checked if checked else Qt.Unchecked)
    for tag in sorted(set(existing)|set(selected),key=str.casefold):
        add(tag,tag in selected)
    pages.update_total(listing.count())
    entry=QLineEdit()
    entry.setPlaceholderText(tr('แท็กใหม่ คั่นด้วยจุลภาคได้'))
    row=QHBoxLayout()
    row.addWidget(entry,1)
    def consume():
        for tag in entry.text().split(','):
            if tag.strip():add(tag.strip(),True)
        entry.clear()
        pages.update_total(listing.count(),max(0,listing.count()-1))
    plus=QPushButton(tr('เพิ่ม'));plus.clicked.connect(consume);row.addWidget(plus)
    entry.returnPressed.connect(consume);layout.addLayout(row)
    buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
    buttons.button(QDialogButtonBox.Ok).setText(tr('บันทึก'))
    buttons.button(QDialogButtonBox.Cancel).setText(tr('ยกเลิก'))
    buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);layout.addWidget(buttons)
    if not dialog.exec():return None
    consume()
    return tuple(listing.item(i).text() for i in range(listing.count()) if listing.item(i).checkState()==Qt.Checked)

class PointGraph(QWidget):
    edited=Signal(int,int)
    def __init__(self):
        super().__init__()
        self.values=[]
        self.drag_index=None
        self.setMinimumHeight(140)
        self.setAccessibleName('กราฟจุดระดับพัลส์ของช่วง')

    def set_values(self, values):
        self.values=values
        self.update()

    def area(self):
        return self.rect().adjusted(22,16,-22,-23)

    def paintEvent(self,event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        palette = self.palette()
        painter.fillRect(self.rect(), palette.base())
        area=self.area()
        painter.setPen(palette.mid().color())
        for i in range(5):
            y=area.top()+area.height()*i//4
            painter.drawLine(area.left(),y,area.right(),y)
        points=[QPointF(area.left()+area.width()*i/max(1,len(self.values)-1),
                        area.bottom()-area.height()*value/100) for i,value in enumerate(self.values)]
        if points:
            painter.setPen(QPen(palette.link(),2))
            painter.drawPolyline(QPolygonF(points))
            painter.setBrush(palette.link())
            for point in points:painter.drawEllipse(point,4,4)
        painter.setPen(palette.text().color())
        painter.drawText(22,self.height()-6,tr('ลากจุดขึ้นลง • ระดับพัลส์ 0–100'))

    def mousePressEvent(self,event):
        if event.button()!=Qt.LeftButton or not self.values:return
        area=self.area()
        fraction=(event.position().x()-area.left())/max(1,area.width())
        self.drag_index=max(0,min(len(self.values)-1,round(fraction*(len(self.values)-1))))
        self.change(event.position().y())

    def mouseMoveEvent(self,event):
        if self.drag_index is not None:self.change(event.position().y())

    def mouseReleaseEvent(self,event):
        self.drag_index=None

    def change(self,y):
        area=self.area()
        value=round(100*(area.bottom()-y)/max(1,area.height()))
        self.edited.emit(self.drag_index,max(0,min(100,value)))
