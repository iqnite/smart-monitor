from pathlib import Path
import sys

from PySide6 import QtWidgets

from smartmonitor import (
    Config,
    NavigationWidget,
    SleepManager,
    Texts,
    WidgetLayoutMixin,
    load_config,
)
from smartmonitor.widgets.agenda import AgendaItem


class SmartMonitorWindow(QtWidgets.QMainWindow, WidgetLayoutMixin):
    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.texts = Texts()
        self.agenda_events: list[AgendaItem] = []
        self.setWindowTitle(self.texts("title"))
        self.widget_layout = QtWidgets.QVBoxLayout()
        self.navigation = NavigationWidget(self, self)
        self.setCentralWidget(self.navigation)
        self.navigation.generate_widgets()


def main():
    config = load_config()
    app = QtWidgets.QApplication(sys.argv)
    app.setStyleSheet((Path(__file__).parent / "style.qss").read_text(encoding="utf-8"))
    window = SmartMonitorWindow(config)
    window.showFullScreen()
    if config.general.screen_timeout > 0:
        sleep_manager = SleepManager(window, timeout_ms=config.general.screen_timeout * 1000)
        app.installEventFilter(sleep_manager)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
