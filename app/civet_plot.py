from collections import deque

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QApplication, QWidget


class CivetPlot(QWidget):
    def __init__(self):
        super().__init__()
        self.samples = deque(maxlen=180)
        self.thresholds = (15, 17)
        self.setFixedHeight(78)

    def append(self, value):
        if value is None:
            self.samples.clear()
        else:
            self.samples.append(value)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = self.rect().adjusted(8, 9, -8, -9)
        floor = min(0, *self.samples) if self.samples else 0
        ceiling = max(20, *self.thresholds, *self.samples)

        def y(value):
            return area.bottom() - (value-floor)/(ceiling-floor)*area.height()

        light = QApplication.instance().property('coyote_light_theme')
        threshold_colors = ('#165496', '#9e283c') if light else ('#83bbff', '#ff8d97')
        for value, color in zip(self.thresholds, threshold_colors):
            painter.setPen(QPen(QColor(color), 1.5))
            painter.drawLine(QPointF(area.left(), y(value)), QPointF(area.right(), y(value)))
        painter.setPen(QPen(self.palette().link(), 2))
        step = area.width()/max(1, len(self.samples)-1)
        points = QPolygonF([QPointF(area.left()+i*step, y(value)) for i,value in enumerate(self.samples)])
        if len(points)==1:
            painter.drawPoint(points[0])
        else:
            painter.drawPolyline(points)
