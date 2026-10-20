from datetime import datetime

from PySide6 import QtCore, QtWidgets
from PySide6.QtCore import QEvent, QObject, QPoint, QTimer

from smartmonitor.widgets.animated_stack import AnimatedStackedWidget
from smartmonitor.widgets.base import BaseWidget, WidgetEventMixin


class SwipeGestureFilter(QObject):
    def __init__(self, parent: "NavigationWidget", threshold: int = 60):
        super().__init__(parent)
        self.nav = parent
        self.threshold = threshold
        self.start_pos: QPoint | None = None
        self.is_swiping = False

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.MouseButtonPress:
            if (
                event.button()  # pyright: ignore[reportAttributeAccessIssue]
                == QtCore.Qt.MouseButton.LeftButton
            ):  # pyright: ignore[reportAttributeAccessIssue]
                self.start_pos = (
                    event.globalPosition().toPoint()  # pyright: ignore[reportAttributeAccessIssue]
                )
                self.is_swiping = False
        elif event.type() == QEvent.Type.MouseMove:
            if self.start_pos and not self.is_swiping:
                current_pos = (
                    event.globalPosition().toPoint()  # pyright: ignore[reportAttributeAccessIssue]
                )
                dx = current_pos.x() - self.start_pos.x()
                dy = current_pos.y() - self.start_pos.y()
                if abs(dx) > self.threshold and abs(dx) > abs(dy) * 1.5:
                    self.is_swiping = True
        elif event.type() == QEvent.Type.MouseButtonRelease:
            if self.start_pos:
                end_pos = (
                    event.globalPosition().toPoint()  # pyright: ignore[reportAttributeAccessIssue]
                )
                dx = end_pos.x() - self.start_pos.x()
                dy = end_pos.y() - self.start_pos.y()
                self.start_pos = None
                if abs(dx) > self.threshold and abs(dx) > abs(dy) * 1.5:
                    if dx < 0:
                        self.nav.next_page()
                    else:
                        self.nav.previous_page()
                    return True
        return super().eventFilter(watched, event)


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

        self.stack = AnimatedStackedWidget(self, duration=300)
        self.widget_layout.addWidget(self.stack)

        self.swipe_filter = SwipeGestureFilter(self, threshold=50)
        self.installEventFilter(self.swipe_filter)
        self.stack.installEventFilter(self.swipe_filter)

        self.datetime_timer = QTimer(self, interval=5000)
        self.datetime_timer.timeout.connect(self.update_datetime_label)
        self.datetime_timer.start()

    def add_tab(self, text: str, widget: QtWidgets.QWidget) -> "NavigationWidget":
        self.stack.addWidget(widget)
        self._install_filter_recursively(widget)

        button = QtWidgets.QPushButton(text)
        button.setObjectName("navButton")
        button.clicked.connect(lambda: self.stack.slide_to_widget(widget))

        if isinstance(widget, WidgetEventMixin):
            self.stack.currentChanged.connect(
                lambda: widget._on_stack_change(self.stack)
            )
        self.navbar.widget_layout.addWidget(button)
        return self

    def _install_filter_recursively(self, widget: QtWidgets.QWidget):
        widget.installEventFilter(self.swipe_filter)
        for child in widget.findChildren(QtWidgets.QWidget):
            child.installEventFilter(self.swipe_filter)

    def next_page(self):
        count = self.stack.count()
        if count > 1:
            next_idx = (self.stack.currentIndex() + 1) % count
            self.stack.slide_to_index(next_idx, direction="left")

    def previous_page(self):
        count = self.stack.count()
        if count > 1:
            prev_idx = (self.stack.currentIndex() - 1 + count) % count
            self.stack.slide_to_index(prev_idx, direction="right")

    def update_datetime_label(self):
        self.datetime_label.setText(datetime.now().strftime("%H:%M | %d.%m.%Y"))
