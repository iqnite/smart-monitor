from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLayout, QScrollArea, QStackedWidget, QWidget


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


class BaseWidget(QWidget, WidgetEventMixin, WidgetLayoutMixin):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)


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
        if isinstance(self.scroll_widget, WidgetEventMixin):
            self.scroll_widget.on_show()

    def on_hide(self) -> None:
        if isinstance(self.scroll_widget, WidgetEventMixin):
            self.scroll_widget.on_hide()
