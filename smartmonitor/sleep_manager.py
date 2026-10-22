import glob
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
    def set_screen_power(cls, on: bool):
        path = cls._find_bl_power_path()
        if path and path.exists():
            try:
                # 0 = screen on, 1 = screen power off / standby
                path.write_text("0\n" if on else "1\n")
                return
            except PermissionError:
                pass

        # Fallback for Wayland (wlroots / labwc / Wayfire) on Bookworm+
        # os.system(f"wlr-randr --output DSI-1 {'--on' if on else '--off'}")


class SleepManager(QObject):
    """Monitors user activity, controls screen power, and pauses widget background polling."""

    def __init__(
        self, main_window: "SmartMonitorWindow", timeout_ms: int = 300_000
    ):  # 5 min = 300,000 ms
        super().__init__(main_window)
        self.main_window = main_window
        self.is_asleep = False

        # Inactivity countdown timer
        self.idle_timer = QTimer(self)
        self.idle_timer.setInterval(timeout_ms)
        self.idle_timer.timeout.connect(self.go_to_sleep)
        self.idle_timer.start()

    def reset_timer(self):
        if not self.is_asleep:
            self.idle_timer.start()

    def go_to_sleep(self):
        if self.main_window.navigation.is_pinned:
            self.reset_timer()
            return
        if self.is_asleep:
            return
        self.is_asleep = True
        self.idle_timer.stop()

        # 1. Turn off physical backlight
        ScreenController.set_screen_power(False)

        # 2. Pause the active tab's polling timers
        current_page = self.main_window.navigation.stack.currentWidget()
        if isinstance(current_page, WidgetEventMixin):
            current_page.on_hide()

    def wake_up(self):
        if not self.is_asleep:
            return
        self.is_asleep = False

        # 1. Turn on physical backlight
        ScreenController.set_screen_power(True)

        # 2. Resume polling and immediately refresh
        current_page = self.main_window.navigation.stack.currentWidget()
        if isinstance(current_page, WidgetEventMixin):
            current_page.on_show()

        # 3. Restart the idle countdown
        self.idle_timer.start()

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
