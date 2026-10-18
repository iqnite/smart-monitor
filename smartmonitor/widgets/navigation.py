from PySide6 import QtWidgets

from smartmonitor.widgets.base import BaseWidget


class NavigationWidget(BaseWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.widget_layout = QtWidgets.QVBoxLayout(self)
        self.navbar = BaseWidget(self)
        self.navbar.setFixedHeight(50)
        self.navbar.widget_layout = QtWidgets.QHBoxLayout(self.navbar)
        self.widget_layout.addWidget(self.navbar)
        self.stack = QtWidgets.QStackedWidget(self)
        self.widget_layout.addWidget(self.stack)

    def add_tab(self, text: str, widget: QtWidgets.QWidget) -> "NavigationWidget":
        self.stack.addWidget(widget)
        button = QtWidgets.QPushButton(text)
        button.clicked.connect(lambda: self.stack.setCurrentWidget(widget))
        self.navbar.widget_layout.addWidget(button)
        return self
