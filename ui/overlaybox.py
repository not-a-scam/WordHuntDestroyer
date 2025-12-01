from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QColor, QPen

class OverlayBox(QWidget):
    def __init__(self, w: int = 219, h: int = 219, x: int | None = None, y: int | None = None,
                 color: str = "#ff0000", border: int = 3, alpha: float = 0.8, click_through: bool = True):
        super().__init__(None)
        self.w = w
        self.h = h
        self.color = QColor(color)
        self.border = border
        self.alpha = alpha

        flags = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        # Qt.Tool keeps the window on top of normal windows on some platforms
        flags |= Qt.Tool
        self.setWindowFlags(flags)

        # Allow transparent background
        self.setAttribute(Qt.WA_TranslucentBackground)

        # Optionally ignore mouse events so the overlay is click-through
        if click_through:
            self.setAttribute(Qt.WA_TransparentForMouseEvents)

        self.setFixedSize(self.w, self.h)

        # Position the window
        if x is None or y is None:
            screen = QApplication.primaryScreen()
            geo = screen.geometry()
            cx = geo.x() + (geo.width() - self.w) // 2
            cy = geo.y() + (geo.height() - self.h) // 2
            self.move(cx if x is None else x, cy if y is None else y)
        else:
            self.move(x, y)

        # Show without focus
        self.setWindowFlag(Qt.WindowDoesNotAcceptFocus)

        self.show()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        c = QColor(self.color)
        c.setAlphaF(self.alpha)

        pen = QPen(c)
        pen.setWidth(self.border)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)

        rect = self.rect().adjusted(self.border // 2, self.border // 2, -self.border // 2, -self.border // 2)
        painter.drawRect(rect)