from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import List, Tuple

import webuntis
from PySide6 import QtWidgets
from PySide6.QtCore import QThreadPool, QTimer, Qt, Slot
from webuntis.objects import PeriodList

from smartmonitor.config import UntisConfig
from smartmonitor.widgets.base import BaseWidget
from smartmonitor.worker import ApiWorker


@dataclass
class Lesson:
    date: date
    start: time
    end: time
    subject: str
    notes: str
    is_cancelled: bool
    is_substitute: bool


class Timetable:
    def __init__(self, timetable: List[Tuple[time, List[Tuple[date, PeriodList]]]]):
        self.data = timetable
        self.lessons: List[Lesson] = []
        for _, row in self.data:
            for lesson_date, periods in row:
                for period in periods:
                    subject_str = ", ".join(sub.name for sub in period.subjects)
                    notes_parts = [
                        getattr(period, "lstext", "") or period._data.get("lstext", ""),
                        getattr(period, "substText", "")
                        or period._data.get("substText", ""),
                    ]
                    notes_str = " | ".join(
                        part.strip() for part in notes_parts if part and part.strip()
                    )
                    is_cancelled = period.code == "cancelled"
                    is_substitute = (
                        period.code == "irregular" or bool(period.original_rooms)
                    ) and not is_cancelled
                    self.lessons.append(
                        Lesson(
                            date=lesson_date,
                            start=period.start.time(),
                            end=period.end.time(),
                            subject=subject_str,
                            notes=notes_str,
                            is_cancelled=is_cancelled,
                            is_substitute=is_substitute,
                        )
                    )
        self.lessons.sort(key=lambda l: (l.date, l.start))


class UntisWidget(BaseWidget):
    def __init__(self, parent, main_window, config: UntisConfig):
        super().__init__(parent)
        self.config = config
        self.main_window = main_window
        self.thread_pool = QThreadPool.globalInstance()
        self.timer = QTimer(self, interval=config.refresh_interval * 1000)
        self.timer.timeout.connect(self.update_timetable)
        self.widget_layout = QtWidgets.QVBoxLayout(self)
        self.label = QtWidgets.QLabel("", self)
        self.widget_layout.addWidget(self.label)
        self.lesson_widgets: List[LessonWidget] = []

    def on_show(self):
        self.update_timetable()
        self.timer.start()

    def on_hide(self):
        self.timer.stop()

    def update_timetable(self):
        self.label.setVisible(True)
        self.label.setText(self.main_window.texts("loading_timetable"))
        worker = ApiWorker(self.fetch_timetable)
        worker.signals.finished.connect(self.update_display)
        worker.signals.error.connect(self.handle_error)
        self.thread_pool.start(worker)

    def fetch_timetable(self) -> Timetable:
        if datetime.now().time() > datetime.strptime("17:00", "%H:%M").time():
            day = (datetime.now() + timedelta(days=1)).date()
        else:
            day = datetime.now().date()
        with webuntis.Session(  # pyright: ignore[reportPrivateImportUsage]
            **self.config.connection.__dict__
        ).login() as s:
            klasse = s.klassen().filter(name="1e")[0]
            table = s.timetable_extended(klasse=klasse, start=day, end=day).to_table()
            return Timetable(table)

    @Slot(Timetable)
    def update_display(self, timetable: Timetable):
        for old_widget in self.lesson_widgets:
            self.widget_layout.removeWidget(old_widget)
            old_widget.deleteLater()
        self.lesson_widgets.clear()
        if not timetable or not timetable.lessons:
            self.label.setVisible(True)
            self.label.setText("No timetable available.")
            return
        self.label.setVisible(False)
        self.lesson_widgets = [
            LessonWidget(self, lesson) for lesson in timetable.lessons
        ]
        for lesson_widget in self.lesson_widgets:
            self.widget_layout.addWidget(
                lesson_widget,
                alignment=Qt.AlignmentFlag.AlignCenter,  # pyright: ignore[reportCallIssue]
            )

    @Slot(str)
    def handle_error(self, error_message: str):
        self.label.setText(f"Error fetching timetable: {error_message}")


class LessonWidget(BaseWidget):
    def __init__(self, parent, lesson: Lesson):
        super().__init__(parent)
        self.lesson = lesson
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        status_state = (
            "cancelled"
            if lesson.is_cancelled
            else "substitute" if lesson.is_substitute else "regular"
        )
        self.setProperty("status", status_state)
        self.widget_layout = QtWidgets.QGridLayout(self)
        self.widget_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.widget_layout.setColumnStretch(0, 1)
        self.widget_layout.setColumnStretch(1, 2)
        self.widget_layout.setColumnStretch(2, 1)
        self.start_label = QtWidgets.QLabel(lesson.start.strftime("%H:%M"), self)
        self.start_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.end_label = QtWidgets.QLabel(lesson.end.strftime("%H:%M"), self)
        self.end_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_text = (
            "X" if lesson.is_cancelled else "/" if lesson.is_substitute else ""
        )
        self.status_label = QtWidgets.QLabel(status_text, self)
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subject_label = QtWidgets.QLabel(lesson.subject, self)
        self.subject_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.notes_label = QtWidgets.QLabel(self)
        self.notes_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.notes_label.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Ignored,
            QtWidgets.QSizePolicy.Policy.Preferred,
        )
        self.widget_layout.addWidget(
            self.start_label, 0, 0, alignment=Qt.AlignmentFlag.AlignCenter
        )
        self.widget_layout.addWidget(
            self.status_label, 0, 2, alignment=Qt.AlignmentFlag.AlignCenter
        )
        self.widget_layout.addWidget(
            self.subject_label, 1, 1, alignment=Qt.AlignmentFlag.AlignCenter
        )
        self.widget_layout.addWidget(
            self.end_label, 2, 0, alignment=Qt.AlignmentFlag.AlignCenter
        )
        self.widget_layout.addWidget(
            self.notes_label, 2, 1, alignment=Qt.AlignmentFlag.AlignCenter
        )
        self._update_elided_notes()
        self.start_label.setObjectName("timeLabel")
        self.end_label.setObjectName("timeLabel")
        self.subject_label.setObjectName("subjectLabel")
        self.status_label.setObjectName("statusLabel")
        self.notes_label.setObjectName("notesLabel")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided_notes()

    def _update_elided_notes(self):
        if not self.lesson.notes:
            self.notes_label.setText("")
            return
        metrics = self.notes_label.fontMetrics()
        available_width = max(self.notes_label.width(), 100)
        elided = metrics.elidedText(
            self.lesson.notes,
            Qt.TextElideMode.ElideRight,
            available_width,
        )
        self.notes_label.setText(elided)
