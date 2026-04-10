import sys
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QImage, QPixmap, QPainter, QPen, QColor

class AlignmentUI(QWidget):
    def __init__(self, detector):
        super().__init__()
        self.detector = detector
        self.capture_requested = False
        
        self.setWindowTitle("Align BBox")
        
        import os
        base_dir = os.path.dirname(os.path.abspath(__file__))
        empty_path = os.path.join(base_dir, 'data', 'screenshots', 'empty.png')
        self.overlay_pixmap = QPixmap(empty_path)
        
        # Make the window stay on top. Removed Qt.Tool so it doesn't hide when another app is focused
        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        
        self.live_view_label = QLabel()
        self.live_view_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.live_view_label)
        
        self.capture_button = QPushButton("Capture & Continue")
        # Style button to be very visible
        self.capture_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50; 
                color: white; 
                font-weight: bold; 
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.capture_button.clicked.connect(self.request_capture)
        layout.addWidget(self.capture_button)
        
        self.setLayout(layout)
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_live_view)
        # Update at ~30 FPS
        self.timer.start(33)
        
        # Call once initially to set window size correctly
        self.update_live_view()
        
    def update_live_view(self):
        # Capture screenshot using detector
        img_pil = self.detector.capture_screenshot()
        
        # PIL.ImageQt correctly handles padding and byte alignment internally
        from PIL.ImageQt import toqpixmap
        pixmap = toqpixmap(img_pil)
        
        painter = QPainter(pixmap)
        
        # Draw overlay image if it exists
        if hasattr(self, 'overlay_pixmap') and not self.overlay_pixmap.isNull():
            painter.setOpacity(0.5)
            painter.drawPixmap(0, 0, self.overlay_pixmap)
            painter.setOpacity(1.0)
            
        # Draw grid over the pixmap
        pen = QPen(QColor(0, 255, 0, 200)) # Semi-transparent green
        pen.setWidth(2)
        painter.setPen(pen)
        
        w, h = img_pil.width, img_pil.height
        cols, rows = 4, 4
        left_offset = self.detector.GRID_LEFT_OFFSET
        right_offset = self.detector.GRID_RIGHT_OFFSET
        top_offset = self.detector.GRID_TOP_OFFSET
        bottom_offset = self.detector.GRID_BOTTOM_OFFSET
        gutter = self.detector.GRID_GUTTER
        
        # Prevent division by zero if cols/rows are modified unexpectedly
        if cols > 0 and rows > 0:
            cell_w = (w - left_offset - right_offset - gutter * (cols - 1)) / cols
            cell_h = (h - top_offset - bottom_offset - gutter * (rows - 1)) / rows
            
            for r in range(rows):
                for c in range(cols):
                    left = int(round(left_offset + c * (cell_w + gutter)))
                    upper = int(round(top_offset + r * (cell_h + gutter)))
                    right = int(round(left + cell_w))
                    lower = int(round(upper + cell_h))
                    painter.drawRect(left, upper, right - left, lower - upper)
        
        painter.end()
        
        # Magnify exactly 2x
        magnified = pixmap.scaled(w * 2, h * 2, Qt.KeepAspectRatio, Qt.FastTransformation)
        self.live_view_label.setPixmap(magnified)
        
    def request_capture(self):
        self.capture_requested = True
        self.close()

def run_alignment_ui(detector) -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    
    window = AlignmentUI(detector)
    window.show()
    
    app.exec()
    return app
