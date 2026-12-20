from appearance import tr
from playback_history import period_ms
from collections import deque
from PySide6.QtCore import QPointF, QRect
from PySide6.QtGui import QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget
import numpy as np

class PlaybackPlot(QWidget):
    def __init__(self, window_seconds=6):
        super().__init__()
        self.window_seconds=window_seconds
        self.history=[deque(maxlen=window_seconds*40) for _ in range(2)]
        self.periods=[deque(maxlen=window_seconds*40) for _ in range(2)]
        self.mode='level'
        self.highlight=None
        self.setMinimumHeight(105)

    def reset(self):
        for history in self.history+self.periods:history.clear()
        self.update()

    def feed_rows(self, rows):
        for pair in rows:
            for ch,frame in enumerate(pair):
                self.history[ch].extend(frame[4:])
                self.periods[ch].extend(period_ms(code) if amp else 0 for code,amp in zip(frame[:4],frame[4:]))
        self.update()

    def paintEvent(self,event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        palette = self.palette()
        painter.fillRect(self.rect(), palette.base())
        margin=8
        single=getattr(self,"single",None)
        width=(self.width()-3*margin)//2 if single is None else self.width()-2*margin
        scale,unit={
            'level':(100,'0–100'),
            'period':(1000,'0–1000 ms'),
            'frequency':(100,'0–100 Hz'),
            'spectrum':(100,'0–20 Hz'),
        }[self.mode]
        for ch, trace in enumerate((palette.link(), palette.linkVisited())):
            if single is not None and single!=ch:continue
            panel=QRect(margin+(ch if single is None else 0)*(width+margin),5,width,self.height()-10)
            area=panel.adjusted(6,19,-6,-5)
            painter.setPen(palette.text().color())
            axis=tr('เวลา') if self.mode!='spectrum' else 'FFT'
            painter.drawText(panel.left()+7,panel.top()+13,f'{CHR[ch]}  ·  {unit}  ·  {axis}')
            if area.width()<2 or area.height()<2:continue
            if self.highlight:
                start,end=self.highlight
                left=area.left()+int(area.width()*start)
                right=area.left()+int(area.width()*end)
                painter.fillRect(QRect(left,area.top(),max(1,right-left),area.height()),palette.highlight())
            painter.setPen(palette.mid().color())
            for i in range(5):
                y=area.top()+area.height()*i//4
                painter.drawLine(area.left(),y,area.right(),y)
            values=np.array((self.periods if self.mode in ('period','frequency') else self.history)[ch],dtype=float)
            if len(values)<2:continue
            if self.mode=='frequency':
                values=np.divide(1000,values,out=np.zeros_like(values),where=values>0)
            elif self.mode=='spectrum':
                values=np.abs(np.fft.rfft((values-values.mean())*np.hanning(len(values))))*4/len(values)
            painter.setPen(QPen(trace,1.5))
            points=[QPointF(area.left()+area.width()*i/(len(values)-1),area.bottom()-area.height()*min(1,v/scale)) for i,v in enumerate(values)]
            painter.drawPolyline(QPolygonF(points))

CHR='AB'
