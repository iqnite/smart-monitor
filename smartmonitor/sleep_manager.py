import subprocess

from datetime import datetime, time
from enum import Enum, auto
from typing import TYPE_CHECKING, List, Tuple

from PySide6.QtCore import QEvent, QObject, QTimer

from smartmonitor.widgets.base import WidgetEventMixin
from smartmonitor.widgets.clock import ClockWidget

if TYPE_CHECKING:
    from smartmonitor.main import SmartMonitorWindow


class ScreenState(Enum):
    AWAKE = auto()
    SCREENSAVER = auto()
    STANDBY = auto()


class ScreenController:
    """Controls physical screen power via DDC/CI."""

    @classmethod
    def set_screen_power(cls, on: bool):
        state = "01" if on else "05"
        try:
            subprocess.run(
                ["ddcutil", "setvcp", "d6", state],
                check=True,
                capture_output=True,
                timeout=4,
            )
        except Exception as e:
            print(f"Failed to toggle HDMI power via ddcutil: {e}")


class SleepManager(QObject):
    """Manages inactivity timeouts, standby hardware power-down, and scheduled wake windows."""

    def __init__(self, main_window: "SmartMonitorWindow", timeout_ms: int = 300_000):
        super().__init__(main_window)
        self.main_window = main_window
        self.state = ScreenState.AWAKE

        self.wake_ranges: List[Tuple[time, time]] = [
            (
                datetime.strptime(w.strip(), "%H:%M").time(),
                datetime.strptime(s.strip(), "%H:%M").time(),
            )
            for w, s in (
                tr.split("-") for tr in main_window.config.general.wakeup_times
            )
        ]
        self.standby_ranges: List[Tuple[time, time]] = [
            (
                datetime.strptime(s_start.strip(), "%H:%M").time(),
                datetime.strptime(s_end.strip(), "%H:%M").time(),
            )
            for s_start, s_end in (
                tr.split("-") for tr in main_window.config.general.standby_times
            )
        ]

        self.clock_overlay = ClockWidget(main_window)
        self.clock_overlay.hide()

        # Inactivity countdown: tracks user interactions while AWAKE
        self.idle_timer = QTimer(self)
        self.idle_timer.setInterval(timeout_ms)
        self.idle_timer.timeout.connect(self.handle_inactivity)
        self.idle_timer.start()

        # Periodic schedule checker: evaluates time boundary transitions every 10s
        self.schedule_timer = QTimer(self)
        self.schedule_timer.setInterval(10_000)
        self.schedule_timer.timeout.connect(self.check_schedule)
        self.schedule_timer.start()

    def is_in_wake_range(self, t: time) -> bool:
        return any(is_time_in_range(s, e, t) for s, e in self.wake_ranges)

    def is_in_standby_range(self, t: time) -> bool:
        return any(is_time_in_range(s, e, t) for s, e in self.standby_ranges)

    def enter_awake(self):
        """Wakes up the dashboard to full interactive content."""
        if self.state == ScreenState.STANDBY:
            ScreenController.set_screen_power(True)

        self.state = ScreenState.AWAKE
        self.clock_overlay.hide()
        self.main_window.navigation.wake_up()

        # Resume background updates
        current_page = self.main_window.navigation.stack.currentWidget()
        if isinstance(current_page, WidgetEventMixin):
            current_page.on_show()

        self.idle_timer.start()

    def enter_screensaver(self):
        """Shows the clock screensaver and pauses data fetching."""
        if self.state == ScreenState.STANDBY:
            ScreenController.set_screen_power(True)

        self.state = ScreenState.SCREENSAVER
        self.idle_timer.stop()

        self.clock_overlay.setGeometry(self.main_window.rect())
        self.clock_overlay.show()
        self.clock_overlay.raise_()

        self.main_window.navigation.go_to_sleep()
        current_page = self.main_window.navigation.stack.currentWidget()
        if isinstance(current_page, WidgetEventMixin):
            current_page.on_hide()

    def enter_standby(self):
        """Cuts monitor power completely via DDC/CI."""
        self.state = ScreenState.STANDBY
        self.idle_timer.stop()
        self.clock_overlay.hide()

        self.main_window.navigation.go_to_sleep()
        current_page = self.main_window.navigation.stack.currentWidget()
        if isinstance(current_page, WidgetEventMixin):
            current_page.on_hide()

        ScreenController.set_screen_power(False)

    def handle_inactivity(self):
        if self.state != ScreenState.AWAKE or self.main_window.navigation.is_pinned:
            return
        now = datetime.now().time()
        if self.is_in_wake_range(now):
            self.idle_timer.start()
            return
        if self.is_in_standby_range(now):
            self.enter_standby()
            return
        self.enter_screensaver()

    def check_schedule(self):
        now = datetime.now().time()
        if self.is_in_wake_range(now):
            if self.state != ScreenState.AWAKE:
                self.enter_awake()
            return
        if self.state == ScreenState.STANDBY:
            if not self.is_in_standby_range(now):
                self.enter_screensaver()
            return
        if self.state == ScreenState.SCREENSAVER and self.is_in_standby_range(now):
            self.enter_standby()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() in (
            QEvent.Type.MouseButtonPress,
            QEvent.Type.TouchBegin,
            QEvent.Type.MouseMove,
            QEvent.Type.KeyPress,
        ):
            if self.state != ScreenState.AWAKE:
                self.enter_awake()
                # Absorb the wake-up tap so it doesn't click underlying UI controls
                return True
            self.idle_timer.start()
        return super().eventFilter(watched, event)


def is_time_in_range(start: time, end: time, current: time) -> bool:
    if start <= end:
        return start <= current <= end
    else:  # Over midnight
        return current >= start or current <= end
