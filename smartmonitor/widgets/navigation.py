from datetime import datetime, time
from typing import TYPE_CHECKING

from PySide6 import QtCore, QtWidgets
from PySide6.QtCore import QEvent, QObject, QPoint, QTimer, Slot
import requests

from smartmonitor.config import Config
from smartmonitor.widgets.agenda import GoogleCalendarWidget
from smartmonitor.widgets.animated_stack import AnimatedStackedWidget
from smartmonitor.widgets.base import BaseWidget, ScrollAreaWidget, WidgetEventMixin
from smartmonitor.widgets.ivb import IVBWidget
from smartmonitor.widgets.untis import UntisWidget
from smartmonitor.widgets.web import WebWidget
from smartmonitor.worker import ApiWorker

if TYPE_CHECKING:
    from smartmonitor.main import SmartMonitorWindow


class SwipeGestureFilter(QObject):
    def __init__(self, parent: "NavigationWidget", threshold: int = 60):
        super().__init__(parent)
        self.nav = parent
        self.threshold = threshold
        self.start_pos: QPoint | None = None
        self.is_swiping = False

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.MouseButtonPress:
            if (
                event.button()  # pyright: ignore[reportAttributeAccessIssue]
                == QtCore.Qt.MouseButton.LeftButton
            ):  # pyright: ignore[reportAttributeAccessIssue]
                self.start_pos = (
                    event.globalPosition().toPoint()  # pyright: ignore[reportAttributeAccessIssue]
                )
                self.is_swiping = False
        elif event.type() == QEvent.Type.MouseMove:
            if self.start_pos and not self.is_swiping:
                current_pos = (
                    event.globalPosition().toPoint()  # pyright: ignore[reportAttributeAccessIssue]
                )
                dx = current_pos.x() - self.start_pos.x()
                dy = current_pos.y() - self.start_pos.y()
                if abs(dx) > self.threshold and abs(dx) > abs(dy) * 1.5:
                    self.is_swiping = True
        elif event.type() == QEvent.Type.MouseButtonRelease:
            if self.start_pos:
                end_pos = (
                    event.globalPosition().toPoint()  # pyright: ignore[reportAttributeAccessIssue]
                )
                dx = end_pos.x() - self.start_pos.x()
                dy = end_pos.y() - self.start_pos.y()
                self.start_pos = None
                if abs(dx) > self.threshold and abs(dx) > abs(dy) * 1.5:
                    if dx < 0:
                        self.nav.next_page()
                    else:
                        self.nav.previous_page()
                    return True
        return super().eventFilter(watched, event)


class InteractionEventFilter(QObject):
    def __init__(self, parent: "NavigationWidget"):
        super().__init__(parent)
        self.nav = parent

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() in (
            QEvent.Type.MouseButtonPress,
            QEvent.Type.KeyPress,
            QEvent.Type.TouchBegin,
        ):
            self.nav.last_user_interaction_time = datetime.now()
        return super().eventFilter(watched, event)


class NavigationWidget(BaseWidget):
    def __init__(self, parent, main_window: "SmartMonitorWindow"):
        super().__init__(parent)
        self.main_window = main_window
        self.config = main_window.config
        self.last_refresh_time = datetime.now()
        self.last_auto_change_time = datetime.now()
        self.last_user_interaction_time = datetime.now()
        self.time_widget_indices: dict[time, int] = {}
        self.widget_titles: list[str] = []
        self.is_pinned = False

        self.widget_layout = QtWidgets.QVBoxLayout(self)
        self.navbar = BaseWidget(self)
        self.navbar.setObjectName("navbar")
        self.navbar.widget_layout = QtWidgets.QHBoxLayout(self.navbar)
        self.datetime_label = QtWidgets.QLabel(self.navbar)
        self.datetime_label.setObjectName("datetimeLabel")
        self.navbar.widget_layout.addWidget(self.datetime_label)
        self.current_widget_label = QtWidgets.QLabel(self.navbar)
        self.current_widget_label.setObjectName("currentWidgetLabel")
        self.navbar.widget_layout.addWidget(
            self.current_widget_label, alignment=QtCore.Qt.AlignmentFlag.AlignRight
        )
        self.widget_layout.addWidget(self.navbar)

        self.stack = AnimatedStackedWidget(self, duration=300)
        self.widget_layout.addWidget(self.stack)

        self.swipe_filter = SwipeGestureFilter(self, threshold=50)
        self.installEventFilter(self.swipe_filter)
        self.stack.installEventFilter(self.swipe_filter)

        self.interaction_filter = InteractionEventFilter(self)
        self.installEventFilter(self.interaction_filter)
        self.stack.installEventFilter(self.interaction_filter)

        self.timer = QTimer(self, interval=5000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.weather_timer = QTimer()
        if self.config.weather.get("_header"):
            self.weather_timer.setInterval(
                self.config.weather["_header"].refresh_interval * 1000
            )
            self.weather_timer.timeout.connect(self.update_temperature)
            self.weather_timer.start()
            self.update_temperature()
        self.refresh()

    def add_tab(
        self, text: str, widget: QtWidgets.QWidget, add_button: bool = False
    ) -> "NavigationWidget":
        self.stack.addWidget(widget)
        self.widget_titles.append(text)
        self._install_filter_recursively(widget)

        if add_button:
            button = QtWidgets.QPushButton(text)
            button.setObjectName("navButton")
            button.clicked.connect(lambda: self.stack.slide_to_widget(widget))
            self.navbar.widget_layout.addWidget(button)

        if isinstance(widget, WidgetEventMixin):
            self.stack.currentChanged.connect(
                lambda: widget._on_stack_change(self.stack)
            )
        return self

    def generate_widgets(self):
        for widget_config in self.config.widgets:
            widget = None
            scroll_area = ScrollAreaWidget(self)
            if widget_config.display_at:
                for display_time in widget_config.display_at:
                    try:
                        time_obj = datetime.strptime(
                            display_time, self.main_window.texts("agenda_time_format")
                        ).time()
                        self.time_widget_indices[time_obj] = self.stack.count()
                    except ValueError:
                        print(
                            f"[ERROR] Invalid time format '{display_time}' for widget '{widget_config.name}'. Expected 'HH:MM'."
                        )
            if widget_config.type == "web":
                web_config = self.config.web.get(widget_config.name)
                if web_config:
                    widget = WebWidget(web_config.url)
                    self.add_tab(widget_config.title, widget)
                else:
                    print(f"[ERROR] Web config for '{widget_config.name}' not found.")
            elif widget_config.type == "agenda":
                google_config = self.config.google.get(widget_config.name)
                if google_config:
                    widget = GoogleCalendarWidget(self, self.main_window, google_config)
                    scroll_area.setWidget(widget)
                    self.add_tab(widget_config.title, scroll_area)
                else:
                    print(
                        f"[ERROR] Google config for '{widget_config.name}' not found."
                    )
            elif widget_config.type == "ivb":
                ivb_config = self.config.ivb.get(widget_config.name)
                if ivb_config:
                    widget = IVBWidget(scroll_area, ivb_config)
                    scroll_area.setWidget(widget)
                    self.add_tab(widget_config.title, scroll_area)
                else:
                    print(f"[ERROR] IVB config for '{widget_config.name}' not found.")
            elif widget_config.type == "untis":
                untis_config = self.config.untis.get(widget_config.name)
                if untis_config:
                    widget = UntisWidget(scroll_area, self.parent(), untis_config)
                    scroll_area.setWidget(widget)
                    self.add_tab(widget_config.title, scroll_area)
                else:
                    print(f"[ERROR] Untis config for '{widget_config.name}' not found.")
        current_widget = self.stack.currentWidget()
        if isinstance(current_widget, WidgetEventMixin):
            current_widget.on_show()

    def _install_filter_recursively(self, widget: QtWidgets.QWidget):
        widget.installEventFilter(self.swipe_filter)
        for child in widget.findChildren(QtWidgets.QWidget):
            child.installEventFilter(self.swipe_filter)

    def next_page(self):
        count = self.stack.count()
        self.update_current_widget_title()
        if count > 1:
            next_idx = (self.stack.currentIndex() + 1) % count
            self.stack.slide_to_index(next_idx, direction="left")

    def update_current_widget_title(self):
        if self.config.weather.get("_header"):
            return
        try:
            title = self.widget_titles[self.stack.currentIndex()]
        except IndexError:
            title = ""
        self.current_widget_label.setText(title)

    def previous_page(self):
        count = self.stack.count()
        self.update_current_widget_title()
        if count > 1:
            prev_idx = (self.stack.currentIndex() - 1 + count) % count
            self.stack.slide_to_index(prev_idx, direction="right")

    @Slot()
    def refresh(self):
        self.datetime_label.setText(
            datetime.now().strftime(self.main_window.texts("header_datetime"))
        )
        self.update_current_widget_title()
        if not self.is_pinned:
            for switch_time, index in self.time_widget_indices.items():
                if (
                    self.stack.currentIndex() != index
                    and datetime.now().time() >= switch_time
                    and self.last_refresh_time
                    < datetime.now().replace(
                        hour=switch_time.hour, minute=switch_time.minute
                    )
                ):
                    self.stack.slide_to_index(index)
            if self.config.general.change_interval:
                if (
                    datetime.now() - self.last_auto_change_time
                ).total_seconds() >= self.config.general.change_interval:
                    if (
                        datetime.now() - self.last_user_interaction_time
                    ).total_seconds() >= self.config.general.change_interval:
                        self.next_page()
                        self.last_auto_change_time = datetime.now()
        self.last_refresh_time = datetime.now()

    @Slot()
    def go_to_sleep(self):
        self.timer.stop()
        if self.config.weather.get("_header"):
            self.weather_timer.stop()

    @Slot()
    def wake_up(self):
        self.timer.start()
        self.refresh()
        if self.config.weather.get("_header"):
            self.weather_timer.start()
            self.update_temperature()

    @Slot()
    def update_temperature(self):
        weather_config = self.config.weather.get("_header")
        if weather_config:
            location = weather_config.location
            worker = ApiWorker(self.fetch_temperature, location)
            worker.signals.finished.connect(self.update_temperature_label)
            worker.run()

    @Slot(str)
    def update_temperature_label(self, temperature: float | None):
        if temperature is not None:
            self.current_widget_label.setText(
                self.main_window.texts("header_temperature", temp=temperature)
            )

    def fetch_temperature(self, location: dict[int, int]) -> float | None:
        weather = requests.get(
            url="https://api.open-meteo.com/v1/forecast",
            params={
                "current": "temperature_2m",
            }
            | location,
            timeout=10,
        )
        weather.raise_for_status()
        data = weather.json()
        current_weather = data.get("current", {})
        temperature = current_weather.get("temperature_2m")
        return temperature
