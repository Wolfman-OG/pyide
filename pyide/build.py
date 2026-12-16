"""Commands for building a project, plus the build options dialog."""
import re
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                               QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget)

INSTALLER = str(Path(__file__).with_name("installer.py"))
EXECUTABLE, PACKAGE, INSTALL = "Standalone executable", "Python package (wheel + sdist)", "Installer"


def safe_name(text):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", text).strip("-_") or "app"


def build_commands(python, kind, entry="", name="app", version="1.0.0",
                   onefile=True, windowed=False):
    if kind == PACKAGE:
        return [[python, "-m", "build"]]
    command = [python, "-m", "PyInstaller", "--noconfirm", "--clean", "--name", name]
    # Installers wrap a folder build, which starts faster than a single file.
    command.append("--onefile" if onefile and kind == EXECUTABLE else "--onedir")
    if windowed:
        command.append("--windowed")
    command.append(entry)
    if kind == INSTALL:
        return [command, [python, INSTALLER, name, version]]
    return [command]


def required_module(kind):
    return "build" if kind == PACKAGE else "PyInstaller"


PYPROJECT = """[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "{name}"
version = "{version}"
"""


DESCRIPTIONS = {
    EXECUTABLE: "One program file that runs on another computer without Python installed. "
                "Result: dist/NAME (NAME.exe on Windows). Made with PyInstaller.",
    PACKAGE: "A .whl and .tar.gz that Python users install with pip, or upload to PyPI. "
             "Uses pyproject.toml. Result: dist/*.whl. Only name and version are used.",
    INSTALL: "An installer for this computer type: .deb (Ubuntu/Debian), -setup.exe (Windows, needs "
             "Inno Setup 6) or .pkg (macOS). Result: dist/installer/.",
}


class BuildDialog(QDialog):
    help_requested = Signal()

    def __init__(self, project, entry, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Build")
        self.project = Path(project)
        self.kind = QComboBox()
        self.kind.addItems([EXECUTABLE, PACKAGE, INSTALL])
        self.entry = QLineEdit(str(entry or ""))
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse)
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.entry)
        layout.addWidget(browse)
        self.name = QLineEdit(safe_name(self.project.name))
        self.version = QLineEdit("1.0.0")
        self.onefile = QCheckBox("Single file", checked=True)
        self.windowed = QCheckBox("GUI app (no console window)")
        self.row = row
        self.description = QLabel(wordWrap=True)
        self.description.setAlignment(Qt.AlignTop)
        self.description.setMinimumHeight(4 * self.fontMetrics().lineSpacing())
        self.entry.setToolTip("The file that starts your program (the one you press Run on).")
        self.name.setToolTip("Name of the finished program. Letters, digits and dashes.")
        self.version.setToolTip("Numbers separated by dots, for example 1.0.0.")
        self.onefile.setToolTip("On: one file, slower start. Off: a folder, faster start.")
        self.windowed.setToolTip("Tick for programs with windows, so no black console opens behind them.")
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.Help)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.helpRequested.connect(self.help_requested)
        form = QFormLayout(self)
        for label, widget in (("Build", self.kind), ("", self.description), ("Entry script", row),
                              ("Name", self.name), ("Version", self.version), ("", self.onefile),
                              ("", self.windowed), ("", buttons)):
            form.addRow(label, widget)
        self.kind.currentTextChanged.connect(self._describe)
        self._describe(self.kind.currentText())
        self.resize(560, 0)

    def _describe(self, kind):
        self.description.setText(DESCRIPTIONS[kind])
        self.row.setEnabled(kind != PACKAGE)
        self.windowed.setEnabled(kind != PACKAGE)
        self.version.setEnabled(kind != EXECUTABLE)
        self.onefile.setEnabled(kind == EXECUTABLE)

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "Entry script", str(self.project), "Python (*.py *.pyw)")
        if path:
            self.entry.setText(path)

    def values(self):
        version = self.version.text().strip()
        return dict(kind=self.kind.currentText(), entry=self.entry.text().strip(),
                    name=safe_name(self.name.text()),
                    version=version if re.fullmatch(r"\d+(\.\d+)*", version) else "1.0.0",
                    onefile=self.onefile.isChecked(), windowed=self.windowed.isChecked())
