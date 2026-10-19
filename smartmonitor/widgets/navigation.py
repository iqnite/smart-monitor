from datetime import datetime

from PySide6 import QtWidgets
from PySide6.QtCore import QTimer

from smartmonitor.widgets.base import BaseWidget, WidgetEventMixin


class NavigationWidget(BaseWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.widget_layout = QtWidgets.QVBoxLayout(self)
        self.navbar = BaseWidget(self)
        self.navbar.setObjectName("navbar")
        self.navbar.widget_layout = QtWidgets.QHBoxLayout(self.navbar)
        self.datetime_label = QtWidgets.QLabel(self.navbar)
        self.datetime_label.setObjectName("datetimeLabel")
        self.navbar.widget_layout.addWidget(self.datetime_label)
        self.widget_layout.addWidget(self.navbar)
        self.stack = QtWidgets.QStackedWidget(self)
        self.widget_layout.addWidget(self.stack)
        self.datetime_timer = QTimer(self, interval=5000)
        self.datetime_timer.timeout.connect(self.update_datetime_label)
        self.datetime_timer.start()

    def add_tab(self, text: str, widget: QtWidgets.QWidget) -> "NavigationWidget":
        self.stack.addWidget(widget)
        button = QtWidgets.QPushButton(text)
        button.setObjectName("navButton")
        button.clicked.connect(lambda: self.stack.setCurrentWidget(widget))
        if isinstance(widget, WidgetEventMixin):
            self.stack.currentChanged.connect(
                lambda: widget._on_stack_change(self.stack)
            )
        self.navbar.widget_layout.addWidget(button)
        return self

    def update_datetime_label(self):
        self.datetime_label.setText(datetime.now().strftime("%H:%M | %d/%m/%Y"))
