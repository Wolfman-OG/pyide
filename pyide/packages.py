"""Virtual environment and pip manager dialog."""
import json
import os

from PySide6.QtCore import QProcess
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from . import envs, procutil
from .console import Console


class PackageDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setWindowTitle("Environment and packages")
        self.resize(720, 640)
        layout = QVBoxLayout(self)
        self.interpreter = QLabel(wordWrap=True)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Package", "Version"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.name = QLineEdit(placeholderText="Package name, e.g. requests or flask==3.0.3")
        self.name.returnPressed.connect(self.install)
        self.console = Console()

        def row(*widgets):
            box = QHBoxLayout()
            for widget in widgets:
                if isinstance(widget, tuple):
                    button = QPushButton(widget[0])
                    button.clicked.connect(lambda _=False, s=widget[1]: s())
                    widget = button
                box.addWidget(widget)
            layout.addLayout(box)

        layout.addWidget(self.interpreter)
        row(("Create .venv", self.create_venv), ("Refresh", self.refresh))
        layout.addWidget(self.table, 2)
        row(self.name, ("Install / upgrade", self.install), ("Uninstall selected", self.uninstall))
        row(("Install requirements.txt", self.install_requirements), ("Save requirements.txt", self.freeze))
        layout.addWidget(self.console, 1)
        self.refresh()

    def pip(self, *args):
        self.console.run([[self.window.python, "-m", "pip", *args]], self.window.project,
                         on_done=lambda _: self.refresh())

    def refresh(self):
        self.interpreter.setText(f"Interpreter: {self.window.python}")
        self.table.setRowCount(0)
        process = QProcess(self)
        procutil.hide_console(process)
        process.finished.connect(lambda *_: self._fill(process))
        process.start(self.window.python, ["-m", "pip", "list", "--format=json",
                                           "--disable-pip-version-check"])

    def _fill(self, process):
        try:
            packages = json.loads(bytes(process.readAllStandardOutput()))
        except ValueError:
            return
        self.table.setRowCount(len(packages))
        for index, package in enumerate(packages):
            self.table.setItem(index, 0, QTableWidgetItem(package["name"]))
            self.table.setItem(index, 1, QTableWidgetItem(package["version"]))

    def create_venv(self):
        if os.path.exists(os.path.join(self.window.project, ".venv")):
            QMessageBox.information(self, "Environment", ".venv already exists in this project.")
            return
        base = envs.base_python()

        def done(_):
            self.window.refresh_interpreter()
            self.refresh()

        self.console.run([[base, "-m", "venv", ".venv"]], self.window.project, on_done=done)

    def install(self):
        name = self.name.text().strip()
        if name and not name.startswith("-"):
            self.pip("install", "--upgrade", name)

    def uninstall(self):
        row = self.table.currentRow()
        if row < 0:
            return
        name = self.table.item(row, 0).text()
        if QMessageBox.question(self, "Uninstall", f"Uninstall {name}?") == QMessageBox.Yes:
            self.pip("uninstall", "-y", name)

    def install_requirements(self):
        self.pip("install", "-r", "requirements.txt")

    def freeze(self):
        path = os.path.join(self.window.project, "requirements.txt")
        if os.path.exists(path) and QMessageBox.question(
                self, "Save", "Overwrite requirements.txt?") != QMessageBox.Yes:
            return
        process = QProcess(self)
        procutil.hide_console(process)

        def done(code, _):
            if code == 0:
                with open(path, "wb") as handle:
                    handle.write(bytes(process.readAllStandardOutput()))
                self.console.write(f"Saved {path}\n")

        process.finished.connect(done)
        process.start(self.window.python, ["-m", "pip", "freeze"])
