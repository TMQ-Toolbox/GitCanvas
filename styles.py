
STYLE = """
QMainWindow, QWidget#Root {
    background: #D5EAF5;
}

QWidget {
    font-family: Tahoma;
    font-size: 11px;
    color: #23465D;
}

QLabel {
    background: transparent;
}

QMenuBar {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #F7FCFF,
        stop:1 #C6E1F1
    );
    border-bottom: 1px solid #94B9D2;
    padding: 3px;
}

QMenuBar::item {
    padding: 5px 10px;
    background: transparent;
}

QMenuBar::item:selected, QMenu::item:selected {
    background: #A5D6F4;
    border-radius: 3px;
}

QMenu {
    background: #F4FAFF;
    border: 1px solid #7FA8C4;
    padding: 4px;
}

QMenu::item {
    padding: 6px 24px;
}

QFrame#AccountBar {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #F6FCFF,
        stop:0.48 #D7EDFA,
        stop:0.5 #B9DDF3,
        stop:1 #D6EDF9
    );
    border: 1px solid #86B4D0;
    border-radius: 9px;
}

QGroupBox {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #F4FAFF,
        stop:1 #DDEEF8
    );
    border: 1px solid #94B9D0;
    border-radius: 9px;
    margin-top: 13px;
    padding: 12px 9px 8px 9px;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 5px;
    color: #175C8B;
    background: #E6F2FA;
}

QTabWidget::pane {
    border: 1px solid #82AAC6;
    border-radius: 8px;
    background: #E6F2FA;
    top: -1px;
}

QTabBar::tab {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #EAF6FF,
        stop:1 #A9CDE5
    );
    border: 1px solid #82AAC6;
    border-top-left-radius: 7px;
    border-top-right-radius: 7px;
    padding: 7px 20px;
    margin-right: 2px;
}

QTabBar::tab:selected {
    background: #E6F2FA;
    border-bottom-color: #E6F2FA;
    font-weight: bold;
}

QLineEdit, QDateEdit, QSpinBox {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #EAF4FC,
        stop:0.22 #FFFFFF,
        stop:1 #FFFFFF
    );
    border: 1px solid #80A9C7;
    border-radius: 5px;
    padding: 4px 7px;
    selection-background-color: #3399FF;
    selection-color: white;
}

QLineEdit:focus, QDateEdit:focus, QSpinBox:focus {
    border: 1px solid #168DD2;
}

QPushButton {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #FFFFFF,
        stop:0.48 #E3F3FE,
        stop:0.5 #B6D9F0,
        stop:1 #D7EBFA
    );
    border: 1px solid #729FC0;
    border-radius: 6px;
    padding: 5px 12px;
    color: #23465D;
}

QPushButton:hover {
    border-color: #168DD2;
    background: #E4F6FF;
}

QPushButton:pressed {
    background: #A7CCE5;
}

QPushButton#Red {
    color: white;
    font-weight: bold;
    font-size: 12px;
    border: 1px solid #A51D12;
    border-radius: 16px;
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #FFB3AB,
        stop:0.12 #FF8170,
        stop:0.46 #FF5140,
        stop:0.48 #D50D0D,
        stop:1 #F0442E
    );
}

QPushButton#Yellow {
    color: #634500;
    font-weight: bold;
    font-size: 12px;
    border: 1px solid #B18A05;
    border-radius: 16px;
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #FFFFBB,
        stop:0.12 #FFF48C,
        stop:0.46 #FFE64D,
        stop:0.48 #E9A600,
        stop:1 #FFCB16
    );
}

QPushButton#Green {
    color: white;
    font-weight: bold;
    font-size: 12px;
    border: 1px solid #237E16;
    border-radius: 16px;
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #D7FFA9,
        stop:0.12 #A6F46C,
        stop:0.46 #91E94C,
        stop:0.48 #299F16,
        stop:1 #60CB2C
    );
}

QPushButton#Red:hover {
    background: #FF5544;
}

QPushButton#Yellow:hover {
    background: #FFDA36;
}

QPushButton#Green:hover {
    background: #4DC52A;
}

QPushButton#Red:pressed {
    background: #B92118;
}

QPushButton#Yellow:pressed {
    background: #D6A000;
}

QPushButton#Green:pressed {
    background: #258C15;
}

QPushButton:disabled {
    background: #C7D5DE;
    color: #8395A3;
    border-color: #A6B7C4;
}

QPlainTextEdit {
    background: #FFFFFF;
    border: 1px solid #94B9D0;
    border-radius: 5px;
    font-family: Consolas;
    font-size: 11px;
    padding: 5px;
}

QProgressBar {
    background: #F1F8FC;
    border: 1px solid #8AAFC9;
    border-radius: 5px;
    text-align: center;
}

QProgressBar::chunk {
    border-radius: 4px;
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #B7F582,
        stop:0.5 #42B62C,
        stop:1 #79D34A
    );
}

QStatusBar {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 #EAF6FE,
        stop:1 #BCD9EC
    );
    border-top: 1px solid #94B9D0;
}

QStatusBar::item {
    border: none;
}

QCheckBox {
    spacing: 6px;
}

QToolTip {
    background: #FFFFE1;
    color: #222222;
    border: 1px solid #888888;
    padding: 4px;
}
"""
