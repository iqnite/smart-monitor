import random
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QHideEvent, QShowEvent
from PySide6.QtWidgets import QLabel, QVBoxLayout

from smartmonitor.widgets.base import BaseWidget

if TYPE_CHECKING:
    from smartmonitor.main import SmartMonitorWindow


class ClockWidget(BaseWidget):
    def __init__(self, main_window: "SmartMonitorWindow"):
        super().__init__(main_window)
        self.main_window = main_window
        self.setGeometry(main_window.rect())
        self.widget_layout = QVBoxLayout(self)

        self.time_label = QLabel(self)
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_label.setObjectName("fullscreenTimeLabel")
        self.widget_layout.addWidget(self.time_label)

        self.date_label = QLabel(self)
        self.date_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.date_label.setObjectName("fullscreenDateLabel")
        self.widget_layout.addWidget(self.date_label)

        self.next_event_label = QLabel(self)
        self.next_event_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.next_event_label.setObjectName("fullscreenNextEventLabel")
        self.widget_layout.addWidget(self.next_event_label)

        self.timer = QTimer(self, interval=20000)
        self.timer.timeout.connect(self.update_time)

    def showEvent(self, event: QShowEvent) -> None:
        self.timer.start()
        self.update_time()
        return super().showEvent(event)

    def hideEvent(self, event: QHideEvent) -> None:
        self.timer.stop()
        return super().hideEvent(event)

    def update_time(self):
        time_str, date_str = (
            datetime.now()
            .strftime(self.main_window.texts("screensaver_datetime_format"))
            .split(";")
        )
        self.time_label.setText(time_str)
        self.date_label.setText(date_str)
        self.next_event_label.setText("")
        for event in self.main_window.agenda_events:
            if event.dt > datetime.now().astimezone():
                display_time = (
                    event.dt.strftime(self.main_window.texts("agenda_time_format"))
                    if event.dt.date() == datetime.now().date()
                    else (
                        self.main_window.texts("agenda_tomorrow")
                        if event.dt.date()
                        == (datetime.now().date() + timedelta(days=1))
                        else event.dt.strftime(
                            self.main_window.texts("screensaver_event_date")
                        )
                    )
                )
                self.next_event_label.setText(
                    self.next_event_label.fontMetrics().elidedText(
                        f"{display_time} - {event.title}",
                        Qt.TextElideMode.ElideRight,
                        self.next_event_label.width() - 20,
                    )
                )
                break
        dx = random.randint(-15, 15)
        dy = random.randint(-15, 15)
        self.widget_layout.setContentsMargins(20 + dx, 20 + dy, 20 - dx, 20 - dy)
