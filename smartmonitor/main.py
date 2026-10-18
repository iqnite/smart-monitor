import sys

from PySide6 import QtWidgets

from smartmonitor import Texts, WebWidget, load_config


class SmartMonitorWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = load_config()
        self.texts = Texts()
        self.setWindowTitle(self.texts("title"))
        self.showFullScreen()
        self.main_widget = QtWidgets.QStackedWidget(self)
        self.setCentralWidget(self.main_widget)
        self.generate_widgets()

    def generate_widgets(self):
        for widget_config in self.config.widgets:
            if widget_config.type == "web":
                web_config = self.config.web.get(widget_config.name)
                if web_config:
                    widget = WebWidget(web_config.url)
                    self.main_widget.addWidget(widget)
                else:
                    print(f"[ERROR] Web config for '{widget_config.name}' not found.")


def main():
    app = QtWidgets.QApplication(sys.argv)
    window = SmartMonitorWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
