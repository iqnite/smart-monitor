from PySide6.QtCore import QUrl
from PySide6.QtWebEngineWidgets import QWebEngineView

from smartmonitor.widgets.base import WidgetEventMixin


class WebWidget(QWebEngineView, WidgetEventMixin):
    def __init__(self, url: str, parent=None):
        super().__init__(parent)
        self.setUrl(QUrl(url))
