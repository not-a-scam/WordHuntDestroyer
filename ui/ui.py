from overlaybox import OverlayBox
from PySide6.QtWidgets import QApplication


if __name__ == "__main__":
    app = QApplication([])
    box = OverlayBox(w=300, h=200, color="#00ff00", border=5, alpha=0.5, click_through=False)
    app.exec()