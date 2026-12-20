from appearance import tr
from PySide6.QtGui import QKeySequence,QShortcut
from PySide6.QtWidgets import (QDialog,QDialogButtonBox,QVBoxLayout,QFormLayout,
                                QLineEdit,QDoubleSpinBox,QComboBox,QLabel)
from playback_view import PlaybackPlot

class ClipDialog(QDialog):
    def __init__(self,parent,snapshot):
        super().__init__(parent)
        self.snapshot=snapshot
        self.setWindowTitle(tr('บันทึกคลื่นย้อนหลัง'))
        self.resize(740,340)
        layout=QVBoxLayout(self)
        self.plot=PlaybackPlot(window_seconds=120)
        self.plot.feed_rows(snapshot.frames)
        layout.addWidget(self.plot)
        form=QFormLayout();layout.addLayout(form)
        self.start=QDoubleSpinBox();self.end=QDoubleSpinBox()
        for widget in (self.start,self.end):
            widget.setDecimals(1);widget.setSingleStep(.1)
            widget.setRange(snapshot.first/10,snapshot.end/10)
            widget.setSuffix(' s')
        self.start.setValue(snapshot.first/10);self.end.setValue(snapshot.end/10)
        form.addRow(tr('เริ่มช่วง'),self.start);form.addRow(tr('จบช่วง'),self.end)
        self.channel=QComboBox()
        self.channel.addItems(['A + B','A','B'])
        form.addRow(tr('ช่องที่บันทึก'),self.channel)
        self.name=QLineEdit(tr('คลื่นย้อนหลัง'));self.name.setMaxLength(78)
        form.addRow(tr('ชื่อคลื่น'),self.name)
        self.description=QLabel(tr('บันทึกรูปคลื่นและช่วงเงียบ ไม่เก็บระดับเป้าหมายของเครื่อง'))
        self.description.setWordWrap(True);layout.addWidget(self.description)
        self.buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.accept);self.buttons.rejected.connect(self.reject);layout.addWidget(self.buttons)
        self.emergency=QShortcut(QKeySequence('Escape'),self)
        self.emergency.activated.connect(lambda:parent.stop() if parent.playing else self.reject())
        self.start.valueChanged.connect(self.update_selection);self.end.valueChanged.connect(self.update_selection)
        self.name.textChanged.connect(self.update_selection)
        self.update_selection()

    def update_selection(self,*_):
        start,end=self.bounds()
        self.buttons.button(QDialogButtonBox.Save).setEnabled(start<end and bool(self.name.text().strip()))
        origin=self.snapshot.first
        count=len(self.snapshot.frames)
        self.plot.highlight=((start-origin)/count,(end-origin)/count) if start<end else None
        self.plot.update()

    def bounds(self):
        return round(self.start.value()*10),round(self.end.value()*10)

    def waves(self):
        channels=((0,1),(0,),(1,))[self.channel.currentIndex()]
        return self.snapshot.make_waves(self.name.text().strip(),channels,*self.bounds())
