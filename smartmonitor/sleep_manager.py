import glob
import subprocess

from datetime import datetime, time
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QObject, QTimer

from smartmonitor.widgets.base import WidgetEventMixin

if TYPE_CHECKING:
    from smartmonitor.main import SmartMonitorWindow


class ScreenController:
    """Controls physical screen power via Linux sysfs backlight."""

    @staticmethod
    def _find_bl_power_path() -> Path | None:
        matches = glob.glob("/sys/class/backlight/*/bl_power")
        return Path(matches[0]) if matches else None

    @classmethod
    def set_screen_power(cls, on: bool, port: str):
        state = "--on" if on else "--off"
        try:
            subprocess.run(
                ["wlr-randr", "--output", port, state],
                check=True,
                capture_output=True,
            )
        except Exception as e:
            print(f"Failed to toggle HDMI power via wlr-randr: {e}")


class SleepManager(QObject):
    """Monitors user activity, controls screen power, and pauses widget background polling."""

    def __init__(
        self, main_window: "SmartMonitorWindow", timeout_ms: int = 300_000
    ):  # 5 min = 300,000 ms
        super().__init__(main_window)
        self.main_window = main_window
        self.is_asleep = False
        self.wake_ranges = [
            (
                datetime.strptime(wakeup_time.strip(), "%H:%M").time(),
                datetime.strptime(sleep_time.strip(), "%H:%M").time(),
            )
            for wakeup_time, sleep_time in (
                time_range.split("-")
                for time_range in main_window.config.general.wakeup_times
            )
        ]

        # Inactivity countdown timer
        self.idle_timer = QTimer(self)
        self.idle_timer.setInterval(timeout_ms)
        self.idle_timer.timeout.connect(self.check_time)
        self.idle_timer.start()

    def reset_timer(self):
        if not self.is_asleep:
            self.idle_timer.start()

    def check_time(self):
        if any(
            is_time_in_range(start, end, datetime.now().time())
            for start, end in self.wake_ranges
        ):
            self.reset_timer()
            if self.is_asleep:
                self.wake_up()
            else:
                return
        if self.main_window.navigation.is_pinned:
            self.reset_timer()
            return
        self.go_to_sleep()

    def go_to_sleep(self):
        if self.is_asleep:
            return
        self.is_asleep = True

        # 1. Turn off physical backlight
        ScreenController.set_screen_power(
            False, self.main_window.config.general.screen_control_port
        )

        # 2. Pause the active tab's polling timers
        current_page = self.main_window.navigation.stack.currentWidget()
        if isinstance(current_page, WidgetEventMixin):
            current_page.on_hide()

    def wake_up(self):
        if not self.is_asleep:
            return
        self.is_asleep = False

        # 1. Turn on physical backlight
        ScreenController.set_screen_power(
            True, self.main_window.config.general.screen_control_port
        )

        # 2. Resume polling and immediately refresh
        current_page = self.main_window.navigation.stack.currentWidget()
        if isinstance(current_page, WidgetEventMixin):
            current_page.on_show()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        # Detect any touch or mouse interaction
        if event.type() in (
            QEvent.Type.MouseButtonPress,
            QEvent.Type.TouchBegin,
            QEvent.Type.MouseMove,
            QEvent.Type.KeyPress,
        ):
            if self.is_asleep:
                self.wake_up()
                # Absorb the wake-up tap so it doesn't trigger UI actions
                return True

            self.reset_timer()

        return super().eventFilter(watched, event)


def is_time_in_range(start: time, end: time, current: time) -> bool:
    if start <= end:
        return start <= current <= end
    else:  # Over midnight
        return current >= start or current <= end
