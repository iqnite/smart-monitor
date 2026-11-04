from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLayout, QScrollArea, QStackedWidget, QWidget

from smartmonitor.worker import AsyncWorkerMixin


class WidgetLayoutMixin:
    @property
    def widget_layout(self) -> QLayout:
        layout = getattr(self, "layout")()
        if not isinstance(layout, QLayout):
            raise TypeError("The widget layout is not a QLayout.")
        return layout

    @widget_layout.setter
    def widget_layout(self, layout: QLayout):
        if not isinstance(layout, QLayout):
            raise TypeError("The widget layout is not a QLayout.")
        getattr(self, "setLayout")(layout)


class WidgetEventMixin:
    def on_show(self) -> None: ...
    def on_hide(self) -> None: ...

    def _on_stack_change(self, stack: QStackedWidget) -> None:
        if stack.currentWidget() == self:
            self.on_show()
        else:
            self.on_hide()


class BaseWidget(QWidget, WidgetEventMixin, WidgetLayoutMixin, AsyncWorkerMixin):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def on_hide(self) -> None:
        self.cancel_worker()


class ScrollAreaWidget(QScrollArea, WidgetEventMixin, WidgetLayoutMixin):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)

    @property
    def scroll_widget(self) -> QWidget:
        widget = self.widget()
        if not isinstance(widget, QWidget):
            raise TypeError("The scroll area does not contain a QWidget.")
        return widget

    @scroll_widget.setter
    def scroll_widget(self, widget: QWidget):
        self.setWidget(widget)

    def on_show(self) -> None:
        widget = self.widget()
        if isinstance(widget, WidgetEventMixin):
            widget.on_show()

    def on_hide(self) -> None:
        widget = self.widget()
        if isinstance(widget, WidgetEventMixin):
            widget.on_hide()
