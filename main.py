
import sys
import random
import subprocess

from datetime import date, datetime, timedelta

from PySide6.QtCore import Qt, QDate, QRectF
from PySide6.QtGui import (
    QColor,
    QPainter,
    QLinearGradient,
    QFont,
)
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QLineEdit,
    QSpinBox,
    QDateEdit,
    QCheckBox,
    QPlainTextEdit,
    QProgressBar,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QMessageBox,
    QGroupBox,
    QTabWidget,
    QStyle,
    QTimeEdit,
)

from styles import STYLE


APP_NAME = "GitCanvas"
APP_VERSION = "0.1.0"


class ContributionGraph(QWidget):

    COLORS = [
        ("#F0F3F5", "#DDE5EA"),
        ("#D5F7B7", "#8CC95C"),
        ("#B0EC8C", "#5BAD36"),
        ("#79D94C", "#298E19"),
        ("#49B735", "#146D13"),
    ]

    def __init__(self):
        super().__init__()

        self.year = date.today().year
        self.data = {}

        self.setMinimumWidth(510)
        self.setFixedHeight(112)

    def set_data(self, year, data):
        self.year = year
        self.data = data
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        p.fillRect(self.rect(), QColor("#FFFFFF"))

        first = date(self.year, 1, 1)
        last = date(self.year, 12, 31)

        offset = (first.weekday() + 1) % 7
        calendar_start = first - timedelta(days=offset)

        weeks = ((last - calendar_start).days // 7) + 1

        cell = min(
            11.5,
            (self.width() - 34) / weeks
        )

        size = cell - 2

        ox = (self.width() - weeks * cell) / 2
        oy = 22

        p.setFont(QFont("Tahoma", 7))

        max_count = max(self.data.values(), default=1)

        current = first

        while current <= last:

            index = (current - calendar_start).days
            column = index // 7
            row = index % 7

            x = ox + column * cell
            y = oy + row * cell

            count = self.data.get(current, 0)

            level = (
                0 if count == 0
                else min(4, 1 + (count - 1) * 4 // max_count)
            )

            top, bottom = self.COLORS[level]

            gradient = QLinearGradient(x, y, x, y + size)
            gradient.setColorAt(0, QColor(top))
            gradient.setColorAt(1, QColor(bottom))

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(gradient)

            p.drawRoundedRect(
                QRectF(x, y, size, size),
                1.5,
                1.5,
            )

            if current.day == 1:
                p.setPen(QColor("#52748C"))
                p.drawText(
                    int(x),
                    14,
                    current.strftime("%b"),
                )

            current += timedelta(days=1)

        p.end()


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.username = ""
        self.preview_data = {}

        self.setWindowTitle(
            f"{APP_NAME} - Contribution Utility"
        )

        self.resize(640, 650)
        self.setMinimumWidth(590)

        self.build_menu()
        self.build_ui()
        self.check_account()

    def build_menu(self):

        menu = self.menuBar()

        file_menu = menu.addMenu("&File")
        file_menu.addAction("Reset", self.reset)
        file_menu.addSeparator()
        file_menu.addAction("Exit", self.close)

        tools_menu = menu.addMenu("&Tools")
        tools_menu.addAction(
            "Refresh account",
            self.check_account
        )
        tools_menu.addAction(
            "Generate preview",
            self.generate_preview
        )

        help_menu = menu.addMenu("&Help")
        help_menu.addAction("About GitCanvas", self.about)

    def build_ui(self):

        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)

        layout = QVBoxLayout(root)
        layout.setContentsMargins(9, 8, 9, 8)
        layout.setSpacing(8)

        # Account bar
        account = QFrame()
        account.setObjectName("AccountBar")

        account_layout = QHBoxLayout(account)
        account_layout.setContentsMargins(10, 8, 10, 8)

        account_icon = QLabel()

        icon = self.style().standardIcon(
            QStyle.StandardPixmap.SP_ComputerIcon
        )

        account_icon.setPixmap(icon.pixmap(32, 32))

        account_layout.addWidget(account_icon)

        account_info = QVBoxLayout()
        account_info.setSpacing(2)

        self.account_label = QLabel("GitHub account")
        self.account_label.setStyleSheet(
            "font-weight: bold; font-size: 12px;"
        )

        self.connection_label = QLabel("Checking...")

        account_info.addWidget(self.account_label)
        account_info.addWidget(self.connection_label)

        account_layout.addLayout(account_info)
        account_layout.addStretch()

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(
            self.check_account
        )

        account_layout.addWidget(self.refresh_button)

        layout.addWidget(account)

        # Tabs
        self.tabs = QTabWidget()

        self.general_tab = QWidget()
        self.scheduler_tab = QWidget()

        self.tabs.addTab(self.general_tab, "General")
        self.tabs.addTab(self.scheduler_tab, "Scheduler")

        self.build_general()
        self.build_scheduler()

        layout.addWidget(self.tabs, 1)

        # Status bar
        self.progress = QProgressBar()
        self.progress.setFixedSize(115, 16)
        self.progress.setValue(0)
        self.progress.hide()

        self.statusBar().addPermanentWidget(self.progress)

        self.statusBar().addPermanentWidget(
            QLabel(f"TMQ-Toolbox | v{APP_VERSION}")
        )

        self.statusBar().showMessage("Ready")

    def build_general(self):

        layout = QVBoxLayout(self.general_tab)
        layout.setContentsMargins(10, 5, 10, 10)
        layout.setSpacing(7)

        # Repository
        repo_group = QGroupBox("Repository")
        repo_layout = QVBoxLayout(repo_group)
        repo_layout.setSpacing(5)

        repo_row = QHBoxLayout()

        self.repo_input = QLineEdit("activity-log")
        self.repo_input.setFixedHeight(28)

        repo_row.addWidget(QLabel("Name:"))
        repo_row.addWidget(self.repo_input)

        repo_layout.addLayout(repo_row)

        self.private_checkbox = QCheckBox(
            "Use a dedicated private repository"
        )

        self.private_checkbox.setChecked(True)
        self.private_checkbox.setEnabled(False)

        repo_layout.addWidget(self.private_checkbox)

        layout.addWidget(repo_group)

        # Generation options
        options = QGroupBox("Generation options")
        grid = QGridLayout(options)

        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)

        today = QDate.currentDate()

        self.start_date = QDateEdit(
            QDate(today.year(), 1, 1)
        )

        self.end_date = QDateEdit(today)

        for widget in (self.start_date, self.end_date):
            widget.setCalendarPopup(True)
            widget.setDisplayFormat("dd/MM/yyyy")
            widget.setMaximumDate(today)
            widget.setFixedHeight(28)

        self.min_commits = QSpinBox()
        self.min_commits.setRange(1, 50)
        self.min_commits.setValue(1)

        self.max_commits = QSpinBox()
        self.max_commits.setRange(1, 50)
        self.max_commits.setValue(8)

        self.coverage = QSpinBox()
        self.coverage.setRange(1, 100)
        self.coverage.setValue(100)
        self.coverage.setSuffix("%")

        for widget in (
            self.min_commits,
            self.max_commits,
            self.coverage,
        ):
            widget.setFixedHeight(28)

        grid.addWidget(QLabel("From:"), 0, 0)
        grid.addWidget(self.start_date, 0, 1)

        grid.addWidget(QLabel("To:"), 0, 2)
        grid.addWidget(self.end_date, 0, 3)

        grid.addWidget(QLabel("Min. commits:"), 1, 0)
        grid.addWidget(self.min_commits, 1, 1)

        grid.addWidget(QLabel("Max. commits:"), 1, 2)
        grid.addWidget(self.max_commits, 1, 3)

        grid.addWidget(QLabel("Coverage:"), 2, 0)
        grid.addWidget(self.coverage, 2, 1)

        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)

        self.random_checkbox = QCheckBox(
            "Randomize daily commit count"
        )

        self.random_checkbox.setChecked(True)

        grid.addWidget(
            self.random_checkbox, 3, 0, 1, 4
        )

        layout.addWidget(options)

        # Preview
        preview_group = QGroupBox("Contribution preview")
        preview_layout = QVBoxLayout(preview_group)

        self.graph = ContributionGraph()
        preview_layout.addWidget(self.graph)

        self.stats_label = QLabel(
            "0 days / 0 commits"
        )

        preview_layout.addWidget(self.stats_label)

        layout.addWidget(preview_group)

        # Main buttons
        actions = QHBoxLayout()
        actions.setSpacing(10)

        self.reset_button = QPushButton("Reset")
        self.reset_button.setObjectName("Red")
        self.reset_button.clicked.connect(self.reset)

        self.preview_button = QPushButton("Preview")
        self.preview_button.setObjectName("Yellow")
        self.preview_button.clicked.connect(
            self.generate_preview
        )

        self.generate_button = QPushButton("Generate")
        self.generate_button.setObjectName("Green")
        self.generate_button.clicked.connect(self.generate)

        for button in (
            self.reset_button,
            self.preview_button,
            self.generate_button,
        ):
            button.setFixedHeight(36)
            actions.addWidget(button)

        layout.addLayout(actions)

        # Collapsible logs
        self.details_button = QPushButton("+ Show details")
        self.details_button.setCheckable(True)
        self.details_button.toggled.connect(
            self.toggle_details
        )

        layout.addWidget(
            self.details_button,
            alignment=Qt.AlignmentFlag.AlignLeft
        )

        self.logs = QPlainTextEdit()
        self.logs.setReadOnly(True)
        self.logs.setFixedHeight(90)
        self.logs.hide()

        layout.addWidget(self.logs)
        layout.addStretch()

        self.log("GitCanvas initialized.")

    def build_scheduler(self):

        layout = QVBoxLayout(self.scheduler_tab)
        layout.setContentsMargins(10, 5, 10, 10)

        group = QGroupBox("Daily automation")
        grid = QGridLayout(group)

        self.automation_checkbox = QCheckBox(
            "Enable automatic daily commits"
        )

        grid.addWidget(
            self.automation_checkbox, 0, 0, 1, 2
        )

        self.daily_min = QSpinBox()
        self.daily_min.setRange(1, 20)
        self.daily_min.setValue(1)

        self.daily_max = QSpinBox()
        self.daily_max.setRange(1, 20)
        self.daily_max.setValue(5)

        self.daily_time = QTimeEdit()
        self.daily_time.setDisplayFormat("HH:mm")

        from PySide6.QtCore import QTime
        self.daily_time.setTime(QTime(12, 0))

        grid.addWidget(QLabel("Minimum commits:"), 1, 0)
        grid.addWidget(self.daily_min, 1, 1)

        grid.addWidget(QLabel("Maximum commits:"), 2, 0)
        grid.addWidget(self.daily_max, 2, 1)

        grid.addWidget(QLabel("Schedule time (UTC):"), 3, 0)
        grid.addWidget(self.daily_time, 3, 1)

        layout.addWidget(group)

        info = QLabel(
            "GitHub Actions will run the daily schedule.\n"
            "Your computer does not need to stay online.\n\n"
            "The workflow will be installed in the "
            "dedicated private repository."
        )

        info.setWordWrap(True)
        layout.addWidget(info)

        self.scheduler_button = QPushButton(
            "Apply schedule"
        )

        self.scheduler_button.setObjectName("Green")
        self.scheduler_button.setFixedHeight(36)

        self.scheduler_button.clicked.connect(
            self.apply_schedule
        )

        layout.addWidget(self.scheduler_button)
        layout.addStretch()

    def toggle_details(self, checked):

        self.logs.setVisible(checked)

        self.details_button.setText(
            "- Hide details" if checked
            else "+ Show details"
        )

        if checked:
            self.resize(
                self.width(),
                self.height() + 100
            )
        else:
            self.resize(
                self.width(),
                max(650, self.height() - 100)
            )

    def log(self, message):

        timestamp = datetime.now().strftime("%H:%M:%S")

        self.logs.appendPlainText(
            f"[{timestamp}] {message}"
        )

        self.statusBar().showMessage(message)

    def check_account(self):

        try:

            result = subprocess.run(
                ["gh", "api", "user", "--jq", ".login"],
                capture_output=True,
                text=True,
                timeout=15,
                creationflags=(
                    subprocess.CREATE_NO_WINDOW
                    if sys.platform == "win32"
                    else 0
                ),
            )

            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip())

            self.username = result.stdout.strip()

            self.account_label.setText(self.username)

            self.connection_label.setText(
                "Connected to GitHub"
            )

            self.connection_label.setStyleSheet(
                "color: #258A20;"
            )

            self.log(f"Connected as {self.username}")

        except Exception as error:

            self.username = ""

            self.account_label.setText("GitHub account")

            self.connection_label.setText("Not connected")

            self.connection_label.setStyleSheet(
                "color: #C52B22;"
            )

            self.log(f"Connection error: {error}")

    def generate_preview(self):

        start = self.start_date.date().toPython()
        end = self.end_date.date().toPython()

        minimum = self.min_commits.value()
        maximum = self.max_commits.value()

        if start > end or start.year != end.year:
            QMessageBox.warning(
                self,
                "Invalid dates",
                "Select a valid range within one year."
            )
            return

        if minimum > maximum:
            QMessageBox.warning(
                self,
                "Invalid settings",
                "Minimum cannot exceed maximum."
            )
            return

        total_days = (end - start).days + 1

        days = [
            start + timedelta(days=i)
            for i in range(total_days)
        ]

        active_count = round(
            total_days * self.coverage.value() / 100
        )

        selected_days = random.sample(days, active_count)

        self.preview_data = {
            day: (
                random.randint(minimum, maximum)
                if self.random_checkbox.isChecked()
                else minimum
            )
            for day in selected_days
        }

        self.graph.set_data(
            start.year,
            self.preview_data
        )

        total = sum(self.preview_data.values())

        self.stats_label.setText(
            f"{active_count} days / {total:,} commits"
        )

        self.log("Contribution preview generated.")

    def reset(self):

        today = QDate.currentDate()

        self.start_date.setDate(
            QDate(today.year(), 1, 1)
        )

        self.end_date.setDate(today)

        self.repo_input.setText("activity-log")

        self.min_commits.setValue(1)
        self.max_commits.setValue(8)
        self.coverage.setValue(100)

        self.random_checkbox.setChecked(True)
        self.automation_checkbox.setChecked(False)

        self.preview_data = {}

        self.graph.set_data(today.year(), {})

        self.stats_label.setText("0 days / 0 commits")

        self.progress.setValue(0)

        self.log("Settings reset.")

    def generate(self):

        QMessageBox.information(
            self,
            APP_NAME,
            "Git Engine is not integrated yet."
        )

    def apply_schedule(self):

        QMessageBox.information(
            self,
            APP_NAME,
            "Scheduler Engine is not integrated yet."
        )

    def about(self):

        QMessageBox.about(
            self,
            "About GitCanvas",
            f"GitCanvas v{APP_VERSION}\n\n"
            "GitHub Contribution Utility\n"
            "Nostalgia Edition\n\n"
            "TMQ-Toolbox © 2026"
        )


if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())
