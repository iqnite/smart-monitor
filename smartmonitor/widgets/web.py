from PySide6.QtCore import QUrl
from PySide6.QtWebEngineWidgets import QWebEngineView


class WebWidget(QWebEngineView):
    def __init__(self, url: str, parent=None):
        super().__init__(parent)
        self.setUrl(QUrl(url))
