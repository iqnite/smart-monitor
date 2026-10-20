from dataclasses import dataclass
from typing import List

import requests
from PySide6 import QtWidgets
from PySide6.QtCore import QThreadPool, QTimer, Slot

from smartmonitor.config import IVBConfig
from smartmonitor.widgets.base import BaseWidget
from smartmonitor.worker import ApiWorker


@dataclass
class Departure:
    route: str
    direction: str
    time: str
    platform: str


class IVBWidget(BaseWidget):
    def __init__(self, parent, config: IVBConfig):
        super().__init__(parent)
        self.config = config
        self.thread_pool = QThreadPool.globalInstance()
        self.timer = QTimer(self, interval=config.refresh_interval * 10000)
        self.timer.timeout.connect(self.update_departures)

        self.widget_layout = QtWidgets.QVBoxLayout(self)
        self.status_label = QtWidgets.QLabel("Loading departures...", self)
        self.widget_layout.addWidget(self.status_label)
        self.row_widgets: List[QtWidgets.QWidget] = []

    def on_show(self):
        self.update_departures()
        self.timer.start()

    def on_hide(self):
        self.timer.stop()

    def update_departures(self):
        worker = ApiWorker(self.fetch_departures)
        worker.signals.finished.connect(self.update_display)
        worker.signals.error.connect(self.handle_error)
        self.thread_pool.start(worker)

    def fetch_departures(self) -> List[Departure]:
        response = requests.get(
            self.config.url, params={"stopID": self.config.stopID}, timeout=10
        )
        response.raise_for_status()

        departures: List[Departure] = []
        for item in response.json():
            info = item.get("smartinfo")
            if not info:
                continue
            departures.append(
                Departure(
                    route=info.get("route", ""),
                    direction=info.get("direction", ""),
                    time=(
                        "sofort"
                        if info.get("time") == "0 min"
                        else info.get("time", "")
                    ),
                    platform=info.get("plabel", ""),
                )
            )
        return departures

    @Slot(list)
    def update_display(self, departures: List[Departure]):
        for w in self.row_widgets:
            self.widget_layout.removeWidget(w)
            w.deleteLater()
        self.row_widgets.clear()

        if not departures:
            self.status_label.setVisible(True)
            self.status_label.setText("No upcoming departures.")
            return

        self.status_label.setVisible(False)
        for dep in departures[:8]:
            row = DepartureWidget(self, dep, self.config)
            self.widget_layout.addWidget(row)
            self.row_widgets.append(row)

    @Slot(str)
    def handle_error(self, error_message: str):
        self.status_label.setVisible(True)
        self.status_label.setText(f"Error: {error_message}")


class DepartureWidget(BaseWidget):
    def __init__(self, parent, departure: Departure, config: IVBConfig):
        super().__init__(parent)
        self.config = config
        self.departure = departure
        raw_color = self.config.colors.get(departure.route, "FFFFFF").lstrip("#")
        self.setStyleSheet(f"DepartureWidget {{ border: 5px solid #{raw_color}; }}")
        self.widget_layout = QtWidgets.QHBoxLayout(self)
        self.route_label = QtWidgets.QLabel(departure.route, self)
        self.direction_label = QtWidgets.QLabel(departure.direction, self)
        self.platform_label = QtWidgets.QLabel(departure.platform, self)
        self.time_label = QtWidgets.QLabel(departure.time, self)
        self.route_label.setObjectName("routeLabel")
        self.direction_label.setObjectName("directionLabel")
        self.platform_label.setObjectName("platformLabel")
        self.time_label.setObjectName("timeLabel")
        self.widget_layout.addWidget(self.platform_label)
        self.widget_layout.addWidget(self.route_label)
        self.widget_layout.addWidget(self.direction_label)
        self.widget_layout.addWidget(self.time_label)
