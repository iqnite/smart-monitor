from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLayout, QStackedWidget, QWidget


class WidgetLayoutMixin:
    @property
    def widget_layout(self) -> QLayout:
        layout = getattr(self, "layout")()
        if not isinstance(layout, QLayout):
            raise TypeError("The widget layout is not a QLayout.")
        return layout

    @widget_layout.setter
    def widget_layout(self, layout: QLayout) -> None:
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
