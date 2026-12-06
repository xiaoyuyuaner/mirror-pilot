from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from src.ui.icons import get_app_icon
from src.ui.main_window import MainWindow
from src.ui.theme import LIGHT_THEME_QSS


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("MirrorPilot")
    app.setWindowIcon(get_app_icon())
    app.setStyleSheet(LIGHT_THEME_QSS)

    win = MainWindow()
    win.setWindowIcon(get_app_icon())
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
