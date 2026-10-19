from pathlib import Path
import sys

from PySide6 import QtWidgets

from smartmonitor import (
    IVBWidget,
    NavigationWidget,
    Texts,
    UntisWidget,
    WebWidget,
    WidgetLayoutMixin,
    load_config,
)
from smartmonitor.widgets.base import WidgetEventMixin


class SmartMonitorWindow(QtWidgets.QMainWindow, WidgetLayoutMixin):
    def __init__(self):
        super().__init__()
        self.config = load_config()
        self.texts = Texts()
        self.setWindowTitle(self.texts("title"))
        self.showFullScreen()
        self.widget_layout = QtWidgets.QVBoxLayout()
        self.navigation = NavigationWidget(self)
        self.setCentralWidget(self.navigation)
        self.generate_widgets()

    def generate_widgets(self):
        for widget_config in self.config.widgets:
            widget = None
            if widget_config.type == "web":
                web_config = self.config.web.get(widget_config.name)
                if web_config:
                    widget = WebWidget(web_config.url)
                    self.navigation.add_tab(widget_config.title, widget)
                else:
                    print(f"[ERROR] Web config for '{widget_config.name}' not found.")
            elif widget_config.type == "ivb":
                ivb_config = self.config.ivb.get(widget_config.name)
                if ivb_config:
                    widget = IVBWidget(self, ivb_config)
                    self.navigation.add_tab(widget_config.title, widget)
                else:
                    print(f"[ERROR] IVB config for '{widget_config.name}' not found.")
            elif widget_config.type == "untis":
                untis_config = self.config.untis.get(widget_config.name)
                if untis_config:
                    widget = UntisWidget(self, self, untis_config)
                    self.navigation.add_tab(widget_config.title, widget)
                else:
                    print(f"[ERROR] Untis config for '{widget_config.name}' not found.")
        current_widget = self.navigation.stack.currentWidget()
        if isinstance(current_widget, WidgetEventMixin):
            current_widget.on_show()


def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setStyleSheet((Path(__file__).parent / "style.qss").read_text(encoding="utf-8"))
    window = SmartMonitorWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
