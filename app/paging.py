from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QHBoxLayout,QLabel,QPushButton

class Pages(QWidget):
    def __init__(self,page_size,render):
        super().__init__()
        self.page_size=page_size
        self.render=render
        self.total=self.index=0
        layout=QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        self.back=QPushButton('‹')
        self.forward=QPushButton('›')
        self.back.setAccessibleName('Previous page')
        self.forward.setAccessibleName('Next page')
        self.position=QLabel()
        layout.addWidget(self.back);layout.addWidget(self.position);layout.addWidget(self.forward)
        layout.addStretch()
        self.back.clicked.connect(lambda:self.set_page(self.index-1))
        self.forward.clicked.connect(lambda:self.set_page(self.index+1))

    def update_total(self,total,row=None):
        self.total=total
        self.set_page(self.index if row is None else row//self.page_size)

    def set_page(self,index):
        count=max(1,(self.total+self.page_size-1)//self.page_size)
        self.index=max(0,min(index,count-1))
        first=self.index*self.page_size
        self.position.setText(f'{self.index+1} / {count}')
        self.back.setEnabled(self.index>0)
        self.forward.setEnabled(self.index+1<count)
        self.render(first,min(self.total,first+self.page_size))

class TablePages(Pages):
    def __init__(self,table,page_size,row_height):
        self.table=table
        super().__init__(page_size,self.render_rows)
        table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        table.verticalHeader().setDefaultSectionSize(row_height)
        table.setFixedHeight(33+page_size*row_height)

    def render_rows(self,start,end):
        selected=self.table.currentRow()
        if selected>=0 and not start<=selected<end:
            self.table.setCurrentItem(None)
            self.table.clearSelection()
        for i in range(self.table.rowCount()):
            self.table.setRowHidden(i,not start<=i<end)
