from dataclasses import dataclass
from typing import List

import requests
from PySide6 import QtWidgets
from PySide6.QtCore import QTimer, Slot

from smartmonitor.config import IVBConfig
from smartmonitor.widgets.base import BaseWidget
from smartmonitor.widgets.list_item import ListItemWidget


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
        self.timer = QTimer(self, interval=config.refresh_interval * 1000)
        self.timer.timeout.connect(self.update_departures)

        self.widget_layout = QtWidgets.QVBoxLayout(self)
        self.status_label = QtWidgets.QLabel("Loading departures...", self)
        self.status_label.setWordWrap(True)
        self.widget_layout.addWidget(self.status_label)
        self.row_widgets: List[ListItemWidget] = []

    def on_show(self):
        self.update_departures()
        self.timer.start()

    def on_hide(self):
        self.timer.stop()
        self.cancel_worker()

    def update_departures(self):
        self.start_worker(
            self.fetch_departures,
            self.update_display,
            self.handle_error,
        )

    def fetch_departures(self) -> List[Departure]:
        response = requests.get(
            self.config.url, params={"stopID": self.config.stopID}, timeout=10
        )
        response.raise_for_status()

        departures: List[Departure] = []
        data = response.json()
        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue
                info = item.get("smartinfo")
                if not info or not isinstance(info, dict):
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
            row = ListItemWidget(
                self,
                dep.direction,
                dep.time,
                title_item_index=0,
                badge_text=dep.route,
                color=self.config.colors.get(dep.route, None),
            )
            self.widget_layout.addWidget(row)
            self.row_widgets.append(row)

    @Slot(str)
    def handle_error(self, error_message: str):
        self.status_label.setVisible(True)
        self.status_label.setText(f"Error: {error_message}")
