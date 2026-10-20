from pathlib import Path
import sys

from PySide6 import QtWidgets

from smartmonitor import (
    IVBWidget,
    NavigationWidget,
    Texts,
    UntisWidget,
    WebWidget,
    ScrollAreaWidget,
    WidgetEventMixin,
    WidgetLayoutMixin,
    load_config,
)
from smartmonitor.widgets.agenda import GoogleCalendarWidget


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
            scroll_area = ScrollAreaWidget(self)
            if widget_config.type == "web":
                web_config = self.config.web.get(widget_config.name)
                if web_config:
                    widget = WebWidget(web_config.url)
                    self.navigation.add_tab(widget_config.title, widget)
                else:
                    print(f"[ERROR] Web config for '{widget_config.name}' not found.")
            elif widget_config.type == "agenda":
                google_config = self.config.google.get(widget_config.name)
                if google_config:
                    widget = GoogleCalendarWidget(self, google_config)
                    scroll_area.setWidget(widget)
                    self.navigation.add_tab(widget_config.title, scroll_area)
                else:
                    print(f"[ERROR] Google config for '{widget_config.name}' not found.")
            elif widget_config.type == "ivb":
                ivb_config = self.config.ivb.get(widget_config.name)
                if ivb_config:
                    widget = IVBWidget(scroll_area, ivb_config)
                    scroll_area.setWidget(widget)
                    self.navigation.add_tab(widget_config.title, scroll_area)
                else:
                    print(f"[ERROR] IVB config for '{widget_config.name}' not found.")
            elif widget_config.type == "untis":
                untis_config = self.config.untis.get(widget_config.name)
                if untis_config:
                    widget = UntisWidget(scroll_area, self, untis_config)
                    scroll_area.setWidget(widget)
                    self.navigation.add_tab(widget_config.title, scroll_area)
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
