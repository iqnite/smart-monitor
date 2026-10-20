from pathlib import Path
import sys

from PySide6 import QtWidgets

from smartmonitor import (
    NavigationWidget,
    Texts,
    WidgetLayoutMixin,
    load_config,
)


class SmartMonitorWindow(QtWidgets.QMainWindow, WidgetLayoutMixin):
    def __init__(self):
        super().__init__()
        self.config = load_config()
        self.texts = Texts()
        self.setWindowTitle(self.texts("title"))
        self.showFullScreen()
        self.widget_layout = QtWidgets.QVBoxLayout()
        self.navigation = NavigationWidget(self, self.config)
        self.setCentralWidget(self.navigation)
        self.navigation.generate_widgets()


def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setStyleSheet((Path(__file__).parent / "style.qss").read_text(encoding="utf-8"))
    window = SmartMonitorWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
