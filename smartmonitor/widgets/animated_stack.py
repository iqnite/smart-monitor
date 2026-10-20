from PySide6 import QtWidgets
from PySide6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
)


class AnimatedStackedWidget(QtWidgets.QStackedWidget):
    def __init__(self, parent=None, duration: int = 300):
        super().__init__(parent)
        self.duration = duration
        self.easing = QEasingCurve.Type.OutCubic
        self.is_animating = False
        self.anim_group: QParallelAnimationGroup | None = None

    def slide_to_index(self, next_index: int, direction: str | None = None):
        current_index = self.currentIndex()
        if self.is_animating or next_index == current_index:
            return
        if not (0 <= next_index < self.count()):
            return

        current_widget = self.widget(current_index)
        next_widget = self.widget(next_index)
        if not current_widget or not next_widget:
            self.setCurrentIndex(next_index)
            return

        self.is_animating = True
        width = self.frameRect().width()
        height = self.frameRect().height()
        if direction is None:
            direction = "left" if next_index > current_index else "right"
        offset_x = width if direction == "left" else -width
        next_widget.setGeometry(0, 0, width, height)
        next_widget.move(offset_x, 0)
        next_widget.show()
        next_widget.raise_()

        anim_out = QPropertyAnimation(current_widget, b"pos", self)
        anim_out.setDuration(self.duration)
        anim_out.setEasingCurve(self.easing)
        anim_out.setStartValue(QPoint(0, 0))
        anim_out.setEndValue(QPoint(-offset_x, 0))

        anim_in = QPropertyAnimation(next_widget, b"pos", self)
        anim_in.setDuration(self.duration)
        anim_in.setEasingCurve(self.easing)
        anim_in.setStartValue(QPoint(offset_x, 0))
        anim_in.setEndValue(QPoint(0, 0))

        self.anim_group = QParallelAnimationGroup(self)
        self.anim_group.addAnimation(anim_out)
        self.anim_group.addAnimation(anim_in)

        def on_finished():
            self.setCurrentIndex(next_index)
            current_widget.hide()
            current_widget.move(0, 0)
            self.is_animating = False

        self.anim_group.finished.connect(on_finished)
        self.anim_group.start()

    def slide_to_widget(self, widget: QtWidgets.QWidget):
        index = self.indexOf(widget)
        if index != -1:
            self.slide_to_index(index)
