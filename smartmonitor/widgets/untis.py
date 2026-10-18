from datetime import date, datetime, time, timedelta
from typing import List, Tuple

import webuntis
from PySide6 import QtWidgets
from PySide6.QtCore import QThreadPool, Slot
from webuntis.objects import PeriodList

from smartmonitor.config import UntisConfig
from smartmonitor.widgets.base import BaseWidget
from smartmonitor.worker import ApiWorker


class UntisWidget(BaseWidget):
    def __init__(self, parent, config: UntisConfig):
        super().__init__(parent)
        self.config = config
        self.thread_pool = QThreadPool.globalInstance()
        self.widget_layout = QtWidgets.QVBoxLayout(self)
        self.label = QtWidgets.QLabel("Loading timetable...", self)
        self.widget_layout.addWidget(self.label)

    def on_show(self):
        self.update_timetable()

    def update_timetable(self):
        worker = ApiWorker(self.fetch_timetable)
        worker.signals.finished.connect(self.update_label)
        worker.signals.error.connect(self.handle_error)
        self.thread_pool.start(worker)

    def fetch_timetable(self) -> List[Tuple[time, List[Tuple[date, PeriodList]]]]:
        if datetime.now().time() > datetime.strptime("17:00", "%H:%M").time():
            day = (datetime.now() + timedelta(days=1)).date()
        else:
            day = datetime.now().date()
        with webuntis.Session(  # pyright: ignore[reportPrivateImportUsage]
            **self.config.connection.__dict__
        ).login() as s:
            klasse = s.klassen().filter(name="1e")[0]
            return s.timetable_extended(klasse=klasse, start=day, end=day).to_table()

    @Slot(list)
    def update_label(self, timetable: List[Tuple[time, List[Tuple[date, PeriodList]]]]):
        if not timetable:
            self.label.setText("No timetable available.")
            return

        self.label.setText(str(timetable))

    @Slot(str)
    def handle_error(self, error_message: str):
        self.label.setText(f"Error fetching timetable: {error_message}")
