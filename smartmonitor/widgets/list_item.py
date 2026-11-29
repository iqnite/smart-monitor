from PySide6 import QtWidgets
from PySide6.QtCore import Qt

from smartmonitor.widgets.base import BaseWidget


class ListItemWidget(BaseWidget):
    def __init__(
        self,
        parent,
        *items: str,
        title_item_index: int | None = None,
        badge_text: str | None = None,
        color: str | None = None,
    ):
        super().__init__(parent)
        self.widget_layout = QtWidgets.QHBoxLayout(self)
        self.items = items
        self.title_item_index = title_item_index
        if badge_text is not None:
            self.setProperty("itemType", badge_text)
            self.badge_label = QtWidgets.QLabel(badge_text, self)
            self.badge_label.setObjectName("listItemBadge")
            self.widget_layout.addWidget(self.badge_label)
        if title_item_index is not None and 0 <= title_item_index < len(items):
            self.title_label = QtWidgets.QLabel(items[title_item_index], self)
            self.title_label.setObjectName("listItemTitle")
            self.title_label.setSizePolicy(
                QtWidgets.QSizePolicy.Policy.Ignored,
                QtWidgets.QSizePolicy.Policy.Preferred,
            )
        if color is not None:
            raw_color = color.lstrip("#")
            self.setStyleSheet(
                f"ListItemWidget {{ border-left: 4px solid #{raw_color}; }}"
                f"QLabel#listItemBadge {{ border: 4px solid #{raw_color}; }}"
            )
        for i, item in enumerate(items):
            if i == title_item_index:
                self.widget_layout.addWidget(self.title_label, stretch=1)
            else:
                widget = QtWidgets.QLabel(item, self)
                widget.setObjectName("listItemText")
                self.widget_layout.addWidget(widget)
        self._update_elided_title()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided_title()

    def _update_elided_title(self):
        if self.title_item_index is None or not (0 <= self.title_item_index < len(self.items)):
            return
        available_width = self.title_label.width()
        if available_width <= 0:
            self.title_label.setText(self.items[self.title_item_index])
            return
        self.title_label.setText(
            self.title_label.fontMetrics().elidedText(
                self.items[self.title_item_index],
                Qt.TextElideMode.ElideRight,
                available_width,
            )
        )
