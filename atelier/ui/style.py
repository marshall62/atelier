STYLE = """
#screen { background: #1e1e20; }
#panelbar { background: #1e1e20; border: 1px solid #3a3a40; }
QWidget { color: #e6e6e6; font-size: 16px; }
QLabel, QRadioButton { background: transparent; }
QLabel#title { font-size: 28px; font-weight: 600; }
QLabel#hint, QLabel#path, QLabel#info { color: #8d8d92; font-size: 14px; }
QLabel#cornertimer { color: #b0b0b6; background: rgba(20, 20, 22, 150);
    border-radius: 8px; padding: 4px 12px; font-size: 22px; }
QLabel#timer { color: #9a9aa0; font-size: 26px; }
QListWidget { background: #1e1e20; border: none; outline: none; }
QListWidget::item { background: #2a2a2d; border: 2px solid #2a2a2d;
    border-radius: 10px; padding: 8px; margin: 8px; color: #e6e6e6; }
QListWidget::item:hover { border-color: #55555a; }
QListWidget::item:selected { background: #2f3b52; border-color: #6ea8ff; color: white; }
QRadioButton { spacing: 8px; padding: 4px 10px; }
QRadioButton:disabled { color: #6a6a6f; }
QRadioButton::indicator { width: 16px; height: 16px; border-radius: 9px;
    border: 2px solid #6a6a70; background: #1e1e20; }
QRadioButton::indicator:checked { border-color: #6ea8ff; background: #6ea8ff; }
QComboBox { background: #35353a; border: 1px solid #4a4a50; border-radius: 8px;
    padding: 8px 14px; min-width: 70px; }
QComboBox QAbstractItemView { background: #2a2a2d; selection-background-color: #3d7be0; }
QPushButton { background: #35353a; border: 1px solid #4a4a50; border-radius: 8px;
    padding: 10px 24px; }
QPushButton:hover { background: #404046; }
QPushButton:pressed { background: #4a4a52; }
QPushButton:disabled { color: #6a6a6f; background: #2a2a2d; border-color: #35353a; }
QPushButton#start { background: #3d7be0; border-color: #3d7be0; color: white; font-weight: 600; }
QPushButton#start:disabled { background: #2a2a2d; border-color: #35353a; color: #6a6a6f; }
QPushButton#panel { padding: 12px 8px; min-height: 28px; }
QPushButton#danger { color: #ff9a9a; }
QMenu { background: #2a2a2d; border: 1px solid #4a4a50; padding: 4px; }
QMenu::item { padding: 8px 28px; }
QMenu::item:selected { background: #3d7be0; }
QMenu::item:disabled { color: #8d8d92; }
"""
