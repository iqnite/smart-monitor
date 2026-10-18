from PySide6.QtWidgets import QBoxLayout, QWidget


class WidgetLayoutMixin:
    @property
    def widget_layout(self) -> QBoxLayout:
        layout = getattr(self, "layout")()
        if not isinstance(layout, QBoxLayout):
            raise TypeError("The widget layout is not a QBoxLayout.")
        return layout

    @widget_layout.setter
    def widget_layout(self, layout: QBoxLayout) -> None:
        if not isinstance(layout, QBoxLayout):
            raise TypeError("The widget layout is not a QBoxLayout.")
        getattr(self, "setLayout")(layout)


class WidgetEventInterface:
    def on_show(self) -> None: ...


class BaseWidget(QWidget, WidgetEventInterface, WidgetLayoutMixin): ...
