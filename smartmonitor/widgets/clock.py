import random
from datetime import datetime
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QHideEvent, QShowEvent
from PySide6.QtWidgets import QLabel, QVBoxLayout
from smartmonitor.widgets.base import BaseWidget


class ClockWidget(BaseWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setGeometry(parent.rect())
        self.widget_layout = QVBoxLayout(self)

        self.time_label = QLabel(self)
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_label.setObjectName("fullscreenTimeLabel")
        self.widget_layout.addWidget(self.time_label)

        self.date_label = QLabel(self)
        self.date_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.date_label.setObjectName("fullscreenDateLabel")
        self.widget_layout.addWidget(self.date_label)

        self.timer = QTimer(self, interval=10000)
        self.timer.timeout.connect(self.update_time)

    def showEvent(self, event: QShowEvent) -> None:
        self.timer.start()
        self.update_time()
        return super().showEvent(event)

    def hideEvent(self, event: QHideEvent) -> None:
        self.timer.stop()
        return super().hideEvent(event)

    def update_time(self):
        time_str, date_str = datetime.now().strftime("%H:%M;%a, %d %b %Y").split(";")
        self.time_label.setText(time_str)
        self.date_label.setText(date_str)
        dx = random.randint(-15, 15)
        dy = random.randint(-15, 15)
        self.widget_layout.setContentsMargins(20 + dx, 20 + dy, 20 - dx, 20 - dy)
