from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import List, Tuple

import webuntis
from PySide6 import QtWidgets
from PySide6.QtCore import Qt, QTimer, Slot
from webuntis.objects import PeriodList

from smartmonitor.config import UntisConfig
from smartmonitor.widgets.base import BaseWidget
from smartmonitor.widgets.list_item import ListItemWidget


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
                    subject_str = ", ".join(sub.long_name for sub in period.subjects)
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
        self.timer = QTimer(self, interval=config.refresh_interval * 1000)
        self.timer.timeout.connect(self.update_timetable)
        self.widget_layout = QtWidgets.QVBoxLayout(self)
        self.status_label = QtWidgets.QLabel(
            self.main_window.texts("loading_timetable"), self
        )
        self.status_label.setWordWrap(True)
        self.label = self.status_label
        self.widget_layout.addWidget(self.status_label)
        self.lesson_widgets: List[ListItemWidget] = []

    def on_show(self):
        self.update_timetable()
        self.timer.start()

    def on_hide(self):
        self.timer.stop()
        self.cancel_worker()

    def update_timetable(self):
        self.status_label.setText(self.main_window.texts("loading_timetable"))
        self.start_worker(
            self.fetch_timetable,
            self.update_display,
            self.handle_error,
        )

    def fetch_timetable(self) -> Timetable:
        if (
            datetime.now().time()
            > datetime.strptime(self.config.end_of_day, "%H:%M").time()
        ):
            day = (datetime.now() + timedelta(days=1)).date()
        else:
            day = datetime.now().date()
        if day.weekday() >= 5:
            # If it's the weekend, move to the next Monday
            day += timedelta(days=(7 - day.weekday()))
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
            self.status_label.setVisible(True)
            self.status_label.setText(self.main_window.texts("untis_no_timetable"))
            return
        visible_lessons = [
            lesson
            for lesson in timetable.lessons
            if lesson.subject not in self.config.hidden_subjects
        ]
        if not visible_lessons:
            self.status_label.setVisible(True)
            self.status_label.setText(self.main_window.texts("untis_no_timetable"))
            return
        self.status_label.setVisible(False)
        prev_lesson = None
        for lesson in visible_lessons:
            if (
                prev_lesson
                and prev_lesson.subject == lesson.subject
                and prev_lesson.start == lesson.start
                and prev_lesson.end == lesson.end
            ):
                continue
            lesson_widget = ListItemWidget(
                self,
                lesson.subject,
                lesson.start.strftime(self.main_window.texts("agenda_time_format"))
                + " - "
                + lesson.end.strftime(self.main_window.texts("agenda_time_format")),
                title_item_index=0,
                badge_text=(
                    "X"
                    if lesson.is_cancelled
                    else "/" if lesson.is_substitute else None
                ),
                color=(
                    "#ef4444"
                    if lesson.is_cancelled
                    else "#facc15" if lesson.is_substitute else None
                ),
            )
            self.lesson_widgets.append(lesson_widget)
            self.widget_layout.addWidget(lesson_widget)
            prev_lesson = lesson

    @Slot(str)
    def handle_error(self, error_message: str):
        self.status_label.setText(f"Error fetching timetable: {error_message}")
        self.status_label.setVisible(True)
