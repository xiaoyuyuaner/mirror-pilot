"""简洁清爽的现代浅色桌面主题（还原参考图视觉层次）."""

LIGHT_THEME_QSS = """
QMainWindow, QDialog {
    background-color: #F7F9FC;
    color: #1F2937;
    font-family: "Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC", "Segoe UI", sans-serif;
    font-size: 13px;
}

QWidget#TopBar, QWidget#StatusCard, QWidget#TableCard, QWidget#FooterBar {
    background-color: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 8px;
}

QLabel#SectionTitle {
    font-size: 15px;
    font-weight: 700;
    color: #111827;
}

QLabel#SubHint {
    font-size: 12px;
    color: #6B7280;
}

QLabel#CurrentUrl {
    font-size: 13px;
    font-weight: 600;
    color: #1D4ED8;
}

/* 分段导航按钮（生态 / 工具） */
QPushButton[segment="true"] {
    background-color: #F3F4F6;
    color: #374151;
    border: 1px solid #E5E7EB;
    border-radius: 6px;
    padding: 5px 12px;
    font-weight: 500;
}

QPushButton[segment="true"]:hover {
    background-color: #E5E7EB;
}

QPushButton[segment="true"][active="true"] {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #2563EB;
    font-weight: 600;
}

/* 主 CTA 按钮 */
QPushButton#PrimaryBtn {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 7px 16px;
    font-weight: 600;
}

QPushButton#PrimaryBtn:hover {
    background-color: #1D4ED8;
}

QPushButton#PrimaryBtn:disabled {
    background-color: #93C5FD;
}

/* 次要按钮 */
QPushButton#SecondaryBtn {
    background-color: #FFFFFF;
    color: #1F2937;
    border: 1px solid #D1D5DB;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 500;
}

QPushButton#SecondaryBtn:hover {
    background-color: #F3F4F6;
    border-color: #9CA3AF;
}

QPushButton#SecondaryBtn:disabled {
    color: #9CA3AF;
    background-color: #F9FAFB;
}

/* 特色快捷按钮（镜像拉取 / GitHub 加速） */
QPushButton#AccentBtn {
    background-color: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton#AccentBtn:hover {
    background-color: #DBEAFE;
}

QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    border-radius: 6px;
    padding: 5px 10px;
    min-height: 20px;
}

QComboBox:hover {
    border-color: #2563EB;
}

QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox {
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    border-radius: 6px;
    padding: 6px 8px;
}

QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QSpinBox:focus {
    border-color: #2563EB;
}

/* 测速表格 */
QTableWidget {
    background-color: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 6px;
    gridline-color: #F3F4F6;
    selection-background-color: #E0EDFF;
    selection-color: #111827;
    outline: none;
}

QTableWidget::item {
    padding: 6px 8px;
}

QHeaderView::section {
    background-color: #F9FAFB;
    color: #4B5563;
    font-weight: 600;
    border: none;
    border-bottom: 1px solid #E5E7EB;
    padding: 8px 8px;
}

QProgressBar {
    border: none;
    background-color: #E5E7EB;
    border-radius: 3px;
    height: 5px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #2563EB;
    border-radius: 3px;
}
"""
