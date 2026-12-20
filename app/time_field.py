from PySide6.QtCore import QLocale, Signal
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QHBoxLayout, QWidget


class TimeField(QWidget):
    """An exact millisecond value with an independent presentation unit."""

    valueChanged = Signal(object)

    def __init__(self, minimum, maximum, value, *, seconds=False, step=1):
        super().__init__()
        self._minimum = round(minimum * 1000) if seconds else minimum
        self._maximum = round(maximum * 1000) if seconds else maximum
        self._ms = round(value * 1000) if seconds else value
        self._seconds = seconds
        self._step = step
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        self.number = QDoubleSpinBox()
        self.number.setKeyboardTracking(False)
        self.number.setLocale(QLocale.c())
        self.units = QComboBox()
        self.units.addItems(['s', 'ms', 'min'])
        self.units.setProperty('helpKey','เลือกหน่วยเวลา')
        self.units.setCurrentIndex(0 if seconds else 1)
        self.units.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.setFocusProxy(self.number)
        row.addWidget(self.number, 1)
        row.addWidget(self.units)
        self.units.currentIndexChanged.connect(self._render)
        self.number.valueChanged.connect(self._edited)
        self._render()

    def value(self):
        return self._ms/1000 if self._seconds else self._ms

    def minimum(self):
        return self._minimum/1000 if self._seconds else self._minimum

    def maximum(self):
        return self._maximum/1000 if self._seconds else self._maximum

    def setValue(self, value):
        ms = round(value * 1000) if self._seconds else round(value)
        ms = max(self._minimum, min(self._maximum, ms))
        if ms == self._ms:
            return
        self._ms = ms
        self._render()
        self.valueChanged.emit(self.value())

    def _divisor(self):
        return (1000, 1, 60000)[self.units.currentIndex()]

    def _render(self):
        divisor = self._divisor()
        blocked = self.number.blockSignals(True)
        self.number.setDecimals(0 if divisor == 1 else 1)
        self.number.setRange(self._minimum/divisor, self._maximum/divisor)
        self.number.setSingleStep(self._step if divisor == 1 else 0.1)
        self.number.setValue(self._ms/divisor)
        self.number.blockSignals(blocked)

    def _edited(self, display):
        self.setValue(round(display * self._divisor()) / (1000 if self._seconds else 1))


class TimeChoices(QWidget):
    """Keep the original protocol table index when switching display units."""

    currentIndexChanged = Signal(int)

    def __init__(self, values, *, seconds=False):
        super().__init__()
        self.values = tuple(values)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        self.choice = QComboBox()
        self.units = QComboBox()
        self.units.addItems(['s', 'ms'])
        self.units.setProperty('helpKey','เลือกหน่วยเวลา')
        self.units.setCurrentIndex(0 if seconds else 1)
        row.addWidget(self.choice, 1)
        row.addWidget(self.units)
        self.units.currentIndexChanged.connect(self._render)
        self.choice.currentIndexChanged.connect(self.currentIndexChanged)
        self._render()

    def _render(self):
        index = self.choice.currentIndex()
        seconds = self.units.currentIndex() == 0
        blocked = self.choice.blockSignals(True)
        self.choice.clear()
        self.choice.addItems([f'{value/1000:g}' if seconds else str(value) for value in self.values])
        self.choice.setCurrentIndex(max(0,index))
        self.choice.blockSignals(blocked)

    def currentIndex(self):
        return self.choice.currentIndex()

    def setCurrentIndex(self, index):
        self.choice.setCurrentIndex(index)
