from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from src.ui.main_window import MainWindow
from src.ui.theme import LIGHT_THEME_QSS


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("MirrorPilot")
    app.setStyleSheet(LIGHT_THEME_QSS)

    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
