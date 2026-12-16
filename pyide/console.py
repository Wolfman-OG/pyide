"""Output console that runs a queue of commands without blocking the UI."""
import codecs
import re
import subprocess

from PySide6.QtCore import QProcess, QProcessEnvironment, Signal
from PySide6.QtGui import QFontDatabase, QTextCursor
from PySide6.QtWidgets import (QHBoxLayout, QLineEdit, QPlainTextEdit, QPushButton,
                               QVBoxLayout, QWidget)

from . import procutil

# Matches 'File "x.py", line 3' (tracebacks) and 'x.py:3:' (pytest, ruff).
LOCATION = re.compile(r'File "([^"]+)", line (\d+)|^((?:[A-Za-z]:)?[^:\n]+\.py):(\d+)')


class OutputView(QPlainTextEdit):
    location_clicked = Signal(str, int)

    def mouseDoubleClickEvent(self, event):
        match = LOCATION.search(self.cursorForPosition(event.position().toPoint()).block().text())
        if match:
            path = match.group(1) or match.group(3)
            self.location_clicked.emit(path, int(match.group(2) or match.group(4)))
        else:
            super().mouseDoubleClickEvent(event)


class Console(QWidget):
    running_changed = Signal(bool)

    def __init__(self):
        super().__init__()
        self.view = OutputView()
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(10000)
        self.view.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.input = QLineEdit(placeholderText="Type input for the running program, then press Enter")
        self.input.returnPressed.connect(self.send_input)
        self.stop_button = QPushButton("Stop", enabled=False)
        self.stop_button.clicked.connect(self.stop)
        clear = QPushButton("Clear")
        clear.clicked.connect(self.view.clear)
        row = QHBoxLayout()
        row.addWidget(self.input)
        row.addWidget(self.stop_button)
        row.addWidget(clear)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)
        layout.addLayout(row)
        self.process = None
        self.queue = []
        self.on_done = None

    def is_running(self):
        return self.process is not None

    def write(self, text):
        cursor = self.view.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(text)
        self.view.setTextCursor(cursor)
        self.view.ensureCursorVisible()

    def run(self, commands, cwd, env=None, on_done=None):
        """Run argv lists one after another, stopping at the first failure."""
        if self.is_running():
            self.write("A task is already running. Stop it first.\n")
            return False
        self.queue = list(commands)
        self.cwd, self.env, self.on_done = str(cwd), env or {}, on_done
        self.stop_button.setEnabled(True)
        self._next()
        self.running_changed.emit(True)
        return True

    def _next(self):
        argv = self.queue.pop(0)
        self.write(f"\n$ {subprocess.list2cmdline(argv)}\n")
        process = QProcess(self)
        procutil.hide_console(process)
        environment = QProcessEnvironment.systemEnvironment()
        for key, value in {"PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8",
                           "GIT_TERMINAL_PROMPT": "0", **self.env}.items():
            environment.insert(key, value)
        process.setProcessEnvironment(environment)
        process.setWorkingDirectory(self.cwd)
        process.setProcessChannelMode(QProcess.MergedChannels)
        self.decoder = codecs.getincrementaldecoder("utf-8")("replace")
        process.readyReadStandardOutput.connect(self._read)
        process.finished.connect(self._finished)
        process.errorOccurred.connect(self._error)
        self.process = process
        process.start(argv[0], argv[1:])

    def _read(self):
        data = bytes(self.process.readAllStandardOutput())
        self.write(self.decoder.decode(data).replace("\r\n", "\n"))

    def _error(self, error):
        if error == QProcess.FailedToStart:
            self.write(f"Could not start: {self.process.errorString()}\n")
            self._end(-1)

    def _finished(self, code, status):
        self._read()
        if status == QProcess.CrashExit:
            code = -1
        self.write(f"[exit code {code}]\n")
        if code == 0 and self.queue:
            self.process.deleteLater()
            self._next()
        else:
            self._end(code)

    def _end(self, code):
        self.process.deleteLater()
        self.process, self.queue = None, []
        self.stop_button.setEnabled(False)
        self.running_changed.emit(False)
        callback, self.on_done = self.on_done, None
        if callback:
            callback(code)

    def send_input(self):
        if self.process:
            text = self.input.text() + "\n"
            self.process.write(text.encode())
            self.write(text)
            self.input.clear()

    def stop(self):
        self.queue = []
        if self.process:
            self.process.kill()
