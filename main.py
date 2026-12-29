
import sys
import random
from pathlib import Path
from PySide6.QtGui import QIcon

from datetime import date, datetime, timedelta

from PySide6.QtCore import Qt, QDate, QTime, QRectF
from PySide6.QtGui import (
    QColor,
    QPainter,
    QLinearGradient,
    QFont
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
    QTimeEdit
)

from styles import STYLE
from git_engine import GitEngine, TaskWorker
from scheduler import Scheduler


APP_NAME = "GitCanvas"
APP_VERSION = "0.3.0"


class ContributionGraph(QWidget):

    COLORS = [
        ("#F0F3F5", "#DDE5EA"),
        ("#D5F7B7", "#8CC95C"),
        ("#B0EC8C", "#5BAD36"),
        ("#79D94C", "#298E19"),
        ("#49B735", "#146D13")
    ]

    def __init__(self):

        super().__init__()

        self.year = date.today().year
        self.data = {}

        self.setMinimumWidth(490)
        self.setFixedHeight(112)

    def set_data(self, year, data):

        self.year = year
        self.data = dict(data)

        self.update()

    def paintEvent(self, event):

        p = QPainter(self)

        p.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        p.fillRect(
            self.rect(),
            QColor("#FFFFFF")
        )

        first = date(self.year, 1, 1)
        last = date(self.year, 12, 31)

        offset = (first.weekday() + 1) % 7

        start = first - timedelta(days=offset)

        weeks = (last - start).days // 7 + 1

        cell = min(
            11.5,
            (self.width() - 30) / weeks
        )

        size = cell - 2

        ox = (
            self.width() - weeks * cell
        ) / 2

        oy = 22

        p.setFont(QFont("Tahoma", 7))

        maximum = max(
            self.data.values(),
            default=1
        )

        current = first

        while current <= last:

            index = (current - start).days

            x = ox + (index // 7) * cell
            y = oy + (index % 7) * cell

            count = self.data.get(current, 0)

            level = (
                0 if count == 0
                else min(
                    4,
                    1 + (count - 1) * 4 // maximum
                )
            )

            top, bottom = self.COLORS[level]

            gradient = QLinearGradient(
                x, y, x, y + size
            )

            gradient.setColorAt(
                0, QColor(top)
            )

            gradient.setColorAt(
                1, QColor(bottom)
            )

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(gradient)

            p.drawRoundedRect(
                QRectF(x, y, size, size),
                1.5, 1.5
            )

            if current.day == 1:

                p.setPen(QColor("#52748C"))

                p.drawText(
                    int(x),
                    14,
                    current.strftime("%b")
                )

            current += timedelta(days=1)

        p.end()


class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.username = ""
        self.preview_data = {}
        self.preview_config = None
        self.worker = None

        self.setWindowTitle(
            f"{APP_NAME} - Contribution Utility"
        )

        self.resize(640, 690)
        self.setMinimumWidth(590)

        self.build_menu()
        self.build_ui()
        self.connect_settings()
        self.check_account()

    def build_menu(self):

        menu = self.menuBar()

        file_menu = menu.addMenu("&File")

        file_menu.addAction(
            "Reset",
            self.reset
        )

        file_menu.addSeparator()

        file_menu.addAction(
            "Exit",
            self.close
        )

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

        help_menu.addAction(
            "About GitCanvas",
            self.about
        )

    def build_ui(self):

        root = QWidget()

        root.setObjectName("Root")

        self.setCentralWidget(root)

        layout = QVBoxLayout(root)

        layout.setContentsMargins(
            9, 8, 9, 8
        )

        layout.setSpacing(8)

        # Account

        account = QFrame()

        account.setObjectName("AccountBar")

        account_layout = QHBoxLayout(account)

        icon = QLabel()

        pixmap = self.style().standardIcon(
            QStyle.StandardPixmap.SP_ComputerIcon
        )

        icon.setPixmap(
            pixmap.pixmap(32, 32)
        )

        account_layout.addWidget(icon)

        account_info = QVBoxLayout()

        self.account_label = QLabel(
            "GitHub account"
        )

        self.account_label.setStyleSheet(
            "font-weight: bold; font-size: 12px;"
        )

        self.connection_label = QLabel(
            "Not connected"
        )

        account_info.addWidget(
            self.account_label
        )

        account_info.addWidget(
            self.connection_label
        )

        account_layout.addLayout(account_info)
        account_layout.addStretch()

        self.refresh_button = QPushButton(
            "Refresh"
        )

        self.refresh_button.clicked.connect(
            self.check_account
        )

        account_layout.addWidget(
            self.refresh_button
        )

        layout.addWidget(account)

        # Tabs

        self.tabs = QTabWidget()

        self.general_tab = QWidget()
        self.scheduler_tab = QWidget()

        self.tabs.addTab(
            self.general_tab,
            "General"
        )

        self.tabs.addTab(
            self.scheduler_tab,
            "Scheduler"
        )

        self.build_general()
        self.build_scheduler()

        layout.addWidget(self.tabs, 1)

        # Shared logs

        self.details_button = QPushButton(
            "+ Show details"
        )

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
        self.logs.setFixedHeight(100)
        self.logs.setMaximumBlockCount(2000)
        self.logs.hide()

        layout.addWidget(self.logs)

        # Status bar

        self.progress = QProgressBar()

        self.progress.setRange(0, 100)
        self.progress.setFixedSize(115, 16)
        self.progress.hide()

        self.statusBar().addPermanentWidget(
            self.progress
        )

        self.statusBar().addPermanentWidget(
            QLabel(
                f"TMQ-Toolbox | v{APP_VERSION}"
            )
        )

        self.log("GitCanvas initialized.")

    def build_general(self):

        layout = QVBoxLayout(self.general_tab)

        layout.setContentsMargins(
            10, 5, 10, 10
        )

        layout.setSpacing(7)

        # Repository

        group = QGroupBox("Repository")

        grid = QGridLayout(group)

        self.repo_input = QLineEdit(
            "gitcanvas-activity"
        )

        self.email_input = QLineEdit()

        self.email_input.setPlaceholderText(
            "GitHub commit email"
        )

        grid.addWidget(
            QLabel("Name:"), 0, 0
        )

        grid.addWidget(
            self.repo_input, 0, 1
        )

        grid.addWidget(
            QLabel("Commit email:"), 1, 0
        )

        grid.addWidget(
            self.email_input, 1, 1
        )

        self.private_checkbox = QCheckBox(
            "Use a dedicated private repository"
        )

        self.private_checkbox.setChecked(True)
        self.private_checkbox.setEnabled(False)

        grid.addWidget(
            self.private_checkbox, 2, 0, 1, 2
        )

        layout.addWidget(group)

        # Generation options

        group = QGroupBox("Generation options")

        grid = QGridLayout(group)

        today = QDate.currentDate()

        self.start_date = QDateEdit(
            QDate(today.year(), 1, 1)
        )

        self.end_date = QDateEdit(today)

        for widget in (
            self.start_date,
            self.end_date
        ):

            widget.setCalendarPopup(True)
            widget.setMaximumDate(today)
            widget.setDisplayFormat("dd/MM/yyyy")
            widget.setFixedHeight(28)

        self.min_commits = self.spin(1, 50, 1)
        self.max_commits = self.spin(1, 50, 8)

        self.coverage = self.spin(1, 100, 100)
        self.coverage.setSuffix("%")

        grid.addWidget(
            QLabel("From:"), 0, 0
        )

        grid.addWidget(
            self.start_date, 0, 1
        )

        grid.addWidget(
            QLabel("To:"), 0, 2
        )

        grid.addWidget(
            self.end_date, 0, 3
        )

        grid.addWidget(
            QLabel("Min. commits:"), 1, 0
        )

        grid.addWidget(
            self.min_commits, 1, 1
        )

        grid.addWidget(
            QLabel("Max. commits:"), 1, 2
        )

        grid.addWidget(
            self.max_commits, 1, 3
        )

        grid.addWidget(
            QLabel("Coverage:"), 2, 0
        )

        grid.addWidget(
            self.coverage, 2, 1
        )

        self.random_checkbox = QCheckBox(
            "Randomize daily commit count"
        )

        self.random_checkbox.setChecked(True)

        grid.addWidget(
            self.random_checkbox, 3, 0, 1, 4
        )

        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)

        layout.addWidget(group)

        # Preview

        group = QGroupBox(
            "Contribution preview"
        )

        preview_layout = QVBoxLayout(group)

        self.graph = ContributionGraph()

        preview_layout.addWidget(self.graph)

        self.stats_label = QLabel(
            "0 days / 0 commits"
        )

        preview_layout.addWidget(
            self.stats_label
        )

        layout.addWidget(group)

        # Buttons

        actions = QHBoxLayout()

        self.reset_button = self.button(
            "Reset", "Red", self.reset
        )

        self.preview_button = self.button(
            "Preview",
            "Yellow",
            self.generate_preview
        )

        self.generate_button = self.button(
            "Generate",
            "Green",
            self.generate
        )

        for button in (
            self.reset_button,
            self.preview_button,
            self.generate_button
        ):

            actions.addWidget(button)

        layout.addLayout(actions)
        layout.addStretch()

    def build_scheduler(self):

        layout = QVBoxLayout(
            self.scheduler_tab
        )

        group = QGroupBox("Daily automation")

        grid = QGridLayout(group)

        self.automation_checkbox = QCheckBox(
            "Enable automatic daily commits"
        )

        grid.addWidget(
            self.automation_checkbox,
            0, 0, 1, 2
        )

        self.daily_min = self.spin(1, 20, 1)
        self.daily_max = self.spin(1, 20, 5)

        self.daily_time = QTimeEdit(
            QTime(12, 20)
        )

        self.daily_time.setDisplayFormat(
            "HH:mm"
        )

        grid.addWidget(
            QLabel("Minimum commits:"), 1, 0
        )

        grid.addWidget(
            self.daily_min, 1, 1
        )

        grid.addWidget(
            QLabel("Maximum commits:"), 2, 0
        )

        grid.addWidget(
            self.daily_max, 2, 1
        )

        grid.addWidget(
            QLabel("Schedule time (UTC):"), 3, 0
        )

        grid.addWidget(
            self.daily_time, 3, 1
        )

        layout.addWidget(group)

        self.schedule_target = QLabel()

        layout.addWidget(self.schedule_target)

        info = QLabel(
            "GitHub Actions runs on the server.\n"
            "Your computer can be switched off.\n\n"
            "Use the repository selected in General.\n"
            "Uncheck automation and apply to remove "
            "the workflow.\n\n"
            "12:20 UTC = 19:20 Vietnam time."
        )

        info.setWordWrap(True)

        layout.addWidget(info)

        self.scheduler_button = self.button(
            "Apply schedule",
            "Green",
            self.apply_schedule
        )

        layout.addWidget(
            self.scheduler_button
        )

        self.schedule_status = QLabel(
            "Remote status: not checked"
        )

        layout.addWidget(
            self.schedule_status
        )

        layout.addStretch()

        self.update_schedule_target()

    def spin(self, minimum, maximum, value):

        widget = QSpinBox()

        widget.setRange(minimum, maximum)
        widget.setValue(value)
        widget.setFixedHeight(28)

        return widget

    def button(self, text, style, callback):

        button = QPushButton(text)

        button.setObjectName(style)
        button.setFixedHeight(36)

        button.clicked.connect(callback)

        return button

    def connect_settings(self):

        signals = [
            self.repo_input.textChanged,
            self.email_input.textChanged,
            self.start_date.dateChanged,
            self.end_date.dateChanged,
            self.min_commits.valueChanged,
            self.max_commits.valueChanged,
            self.coverage.valueChanged,
            self.random_checkbox.toggled
        ]

        for signal in signals:

            signal.connect(
                self.invalidate_preview
            )

        self.repo_input.textChanged.connect(
            self.update_schedule_target
        )

    def update_schedule_target(self, *args):

        self.schedule_target.setText(
            f"Repository: "
            f"{self.username or '(not connected)'}/"
            f"{self.repo_input.text().strip()}"
        )

        self.schedule_status.setText(
            "Remote status: not checked"
        ) if hasattr(self, "schedule_status") else None

    def get_config(self):

        return (
            self.username,
            self.repo_input.text().strip(),
            self.email_input.text().strip(),
            self.start_date.date().toPython(),
            self.end_date.date().toPython(),
            self.min_commits.value(),
            self.max_commits.value(),
            self.coverage.value(),
            self.random_checkbox.isChecked()
        )

    def invalidate_preview(self, *args):

        if self.preview_config is None:

            return

        self.preview_data = {}
        self.preview_config = None

        self.graph.set_data(
            self.start_date.date().year(),
            {}
        )

        self.stats_label.setText(
            "Settings changed. Generate a new preview."
        )

    def log(self, message):

        timestamp = datetime.now().strftime(
            "%H:%M:%S"
        )

        self.logs.appendPlainText(
            f"[{timestamp}] {message}"
        )

        self.statusBar().showMessage(
            message
        )

    def toggle_details(self, checked):

        self.logs.setVisible(checked)

        self.details_button.setText(
            "- Hide details"
            if checked
            else "+ Show details"
        )

        if checked:

            self.resize(
                self.width(),
                self.height() + 105
            )

        else:

            self.resize(
                self.width(),
                max(690, self.height() - 105)
            )

    def check_account(self):

        previous = self.username

        try:

            identity = GitEngine().identity()

            self.username = identity["username"]

            if (
                previous != self.username
                or not self.email_input.text()
            ):

                self.email_input.setText(
                    identity["email"]
                )

            self.account_label.setText(
                self.username
            )

            self.connection_label.setText(
                "Connected to GitHub"
            )

            self.connection_label.setStyleSheet(
                "color: #258A20;"
            )

            self.log(
                f"Connected as {self.username}"
            )

        except Exception as error:

            self.username = ""

            self.account_label.setText(
                "GitHub account"
            )

            self.connection_label.setText(
                "Not connected"
            )

            self.connection_label.setStyleSheet(
                "color: #C52B22;"
            )

            self.log(str(error))

        if previous != self.username:

            self.invalidate_preview()

        self.update_schedule_target()

    def generate_preview(self):

        start = self.start_date.date().toPython()
        end = self.end_date.date().toPython()

        minimum = self.min_commits.value()
        maximum = self.max_commits.value()

        if start > end or start.year != end.year:

            self.warning(
                "Select a valid range within one year."
            )

            return

        if minimum > maximum:

            self.warning(
                "Minimum cannot exceed maximum."
            )

            return

        days = [
            start + timedelta(days=i)
            for i in range((end - start).days + 1)
        ]

        active_count = max(
            1,
            round(
                len(days)
                * self.coverage.value() / 100
            )
        )

        selected = random.sample(
            days,
            active_count
        )

        self.preview_data = {
            day: (
                random.randint(minimum, maximum)
                if self.random_checkbox.isChecked()
                else minimum
            )
            for day in selected
        }

        self.preview_config = self.get_config()

        self.graph.set_data(
            start.year,
            self.preview_data
        )

        total = sum(
            self.preview_data.values()
        )

        self.stats_label.setText(
            f"{active_count} days / "
            f"{total:,} target commits"
        )

        self.log(
            f"Preview: {active_count} days, "
            f"{total:,} target commits."
        )

    def warning(self, message):

        QMessageBox.warning(
            self, APP_NAME, message
        )

    def confirm(self, message):

        return QMessageBox.question(
            self,
            APP_NAME,
            message,
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        ) == QMessageBox.StandardButton.Yes

    def generate(self):

        if not self.username:

            self.warning(
                "Connect to GitHub first."
            )

            return

        if (
            not self.preview_data
            or self.preview_config != self.get_config()
        ):

            self.warning(
                "Generate a new preview first."
            )

            return

        username = self.username
        repo = self.repo_input.text().strip()
        email = self.email_input.text().strip()

        data = dict(self.preview_data)

        if not self.confirm(
            f"Repository: {username}/{repo}\n"
            f"Visibility: Private\n"
            f"Email: {email}\n"
            f"Days: {len(data)}\n"
            f"Target commits: {sum(data.values()):,}\n\n"
            "Generate and push dated activity art?\n"
            "These are synthetic, not records of actual work."
        ):

            return

        def task(log, progress):

            engine = GitEngine(log, progress)

            return engine.generate(
                repo,
                username,
                email,
                data
            )

        self.start_task(task)

    def apply_schedule(self):

        if not self.username:

            self.warning(
                "Connect to GitHub first."
            )

            return

        username = self.username
        repo = self.repo_input.text().strip()
        email = self.email_input.text().strip()

        enabled = self.automation_checkbox.isChecked()

        minimum = self.daily_min.value()
        maximum = self.daily_max.value()

        schedule_time = self.daily_time.time()

        hour = schedule_time.hour()
        minute = schedule_time.minute()

        if enabled and minimum > maximum:

            self.warning(
                "Minimum cannot exceed maximum."
            )

            return

        operation = (
            "Enable" if enabled
            else "Disable"
        )

        if not self.confirm(
            f"{operation} daily automation?\n\n"
            f"Repository: {username}/{repo}\n"
            f"Schedule: {hour:02d}:{minute:02d} UTC\n"
            f"Commits: {minimum} - {maximum}\n\n"
            "Apply changes to GitHub Actions?"
        ):

            return

        def task(log, progress):

            scheduler = Scheduler(log, progress)

            return scheduler.apply(
                repo,
                username,
                email,
                enabled,
                minimum,
                maximum,
                hour,
                minute
            )

        self.start_task(task)

    def start_task(self, task):

        if self.worker is not None:

            return

        self.set_busy(True)

        self.progress.setValue(0)
        self.progress.show()

        self.details_button.setChecked(True)

        self.worker = TaskWorker(
            task,
            self
        )

        self.worker.log_message.connect(
            self.log
        )

        self.worker.progress_changed.connect(
            self.progress.setValue
        )

        self.worker.completed.connect(
            self.task_completed
        )

        self.worker.failed.connect(
            self.task_failed
        )

        self.worker.finished.connect(
            self.worker_finished
        )

        self.log("Starting task...")

        self.worker.start()

    def set_busy(self, busy):

        widgets = [
            self.repo_input,
            self.email_input,
            self.start_date,
            self.end_date,
            self.min_commits,
            self.max_commits,
            self.coverage,
            self.random_checkbox,
            self.reset_button,
            self.preview_button,
            self.generate_button,
            self.refresh_button,
            self.automation_checkbox,
            self.daily_min,
            self.daily_max,
            self.daily_time,
            self.scheduler_button
        ]

        for widget in widgets:

            widget.setEnabled(not busy)

        self.menuBar().setEnabled(not busy)

    def task_completed(self, result):

        self.progress.setValue(100)

        if "status" in result:

            status = result["status"]

            self.schedule_status.setText(
                f"Last applied: {status}"
            )

            message = (
                f"Scheduler: {status}\n\n"
                f"{result['url']}"
            )

        else:

            message = (
                f"Repository: {result['repository']}\n"
                f"Days: {result['days']}\n"
                f"New commits: {result['commits']}\n"
                f"Existing entries: {result['skipped']}\n\n"
                f"{result['url']}"
            )

            self.stats_label.setText(
                f"Created {result['commits']} new commits; "
                f"{result['skipped']} already present."
            )

        self.log("Task completed successfully.")

        QMessageBox.information(
            self,
            APP_NAME,
            message
        )

    def task_failed(self, error):

        self.log(
            f"ERROR: {error}"
        )

        self.progress.setValue(0)

        QMessageBox.critical(
            self,
            APP_NAME,
            error
        )

    def worker_finished(self):

        self.set_busy(False)

        if self.worker:

            self.worker.deleteLater()
            self.worker = None

    def reset(self):

        if self.worker is not None:

            return

        today = QDate.currentDate()

        self.preview_data = {}
        self.preview_config = None

        self.repo_input.setText(
            "gitcanvas-activity"
        )

        self.start_date.setDate(
            QDate(today.year(), 1, 1)
        )

        self.end_date.setDate(today)

        self.min_commits.setValue(1)
        self.max_commits.setValue(8)
        self.coverage.setValue(100)

        self.random_checkbox.setChecked(True)

        self.automation_checkbox.setChecked(False)

        self.daily_min.setValue(1)
        self.daily_max.setValue(5)

        self.daily_time.setTime(
            QTime(12, 20)
        )

        self.graph.set_data(
            today.year(), {}
        )

        self.stats_label.setText(
            "0 days / 0 commits"
        )

        self.progress.setValue(0)
        self.progress.hide()

        self.log("Settings reset.")

    def about(self):

        QMessageBox.about(
            self,
            "About GitCanvas",
            f"GitCanvas v{APP_VERSION}\n\n"
            "Nostalgia Edition\n"
            "Contribution Art Utility\n\n"
            "TMQ-Toolbox © 2026"
        )

    def closeEvent(self, event):

        if self.worker is not None:

            self.warning(
                "Please wait until the task finishes."
            )

            event.ignore()

        else:

            event.accept()


if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setApplicationName(APP_NAME)

    app.setApplicationVersion(
        APP_VERSION
    )

    app.setOrganizationName(
        "TMQ-Toolbox"
    )

    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)

    base_path = Path(
        getattr(
            sys,
            "_MEIPASS",
            Path(__file__).resolve().parent
        )
    )

    app.setWindowIcon(
        QIcon(str(base_path / "assets" / "icon.ico"))
    )

    window = MainWindow()

    window.show()

    sys.exit(app.exec())
