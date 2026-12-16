"""IDE side of the debugger."""
import json
import secrets
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QHostAddress, QTcpServer
from PySide6.QtWidgets import (QHBoxLayout, QLineEdit, QListWidget, QPushButton,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

RUNNER = str(Path(__file__).with_name("debug_runner.py"))


class DebugSession(QObject):
    paused = Signal(list, object)  # stack, error message or None
    running = Signal()
    evaluated = Signal(str, str)

    def __init__(self, breakpoints):
        super().__init__()
        self.breakpoints = breakpoints
        self.token = secrets.token_hex(16)
        self.socket = None
        self.buffer = b""
        self.pending = []
        self.server = QTcpServer(self)
        if not self.server.listen(QHostAddress.LocalHost):
            raise OSError(self.server.errorString())
        self.server.newConnection.connect(self._connected)

    def command(self, python, script, args=()):
        return [python, "-u", RUNNER, str(self.server.serverPort()), str(script), *args]

    def _connected(self):
        while self.server.hasPendingConnections():
            connection = self.server.nextPendingConnection()
            self.pending.append(connection)
            connection.readyRead.connect(lambda c=connection: self._read(c))

    def _read(self, connection):
        if self.socket not in (None, connection):
            return
        if self.socket is None:
            if not connection.canReadLine():
                return
            hello = json.loads(bytes(connection.readLine()))
            if hello.get("token") != self.token:
                connection.abort()
                return
            self.socket = connection
            self.send("start", breakpoints=self.breakpoints)
        self.buffer += bytes(connection.readAll())
        *lines, self.buffer = self.buffer.split(b"\n")
        for line in lines:
            message = json.loads(line)
            if message["event"] == "paused":
                self.paused.emit(message["stack"], message["error"])
            elif message["event"] == "running":
                self.running.emit()
            elif message["event"] == "eval":
                self.evaluated.emit(message["expr"], message["result"])

    def send(self, cmd, **data):
        if self.socket:
            self.socket.write((json.dumps({"cmd": cmd, **data}) + "\n").encode())

    def set_breakpoints(self, breakpoints):
        self.breakpoints = breakpoints
        self.send("breakpoints", breakpoints=breakpoints)

    def close(self):
        self.server.close()
        if self.socket:
            self.socket.abort()


class DebugPanel(QWidget):
    frame_selected = Signal(str, int)

    def __init__(self):
        super().__init__()
        self.session = None
        self.frames = []
        layout = QVBoxLayout(self)
        buttons = QHBoxLayout()
        self.buttons = []
        for text, command in (("Continue", "continue"), ("Over", "next"),
                              ("Into", "step"), ("Out", "return")):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, c=command: self.send(c))
            buttons.addWidget(button)
            self.buttons.append(button)
        layout.addLayout(buttons)
        self.stack = QListWidget()
        self.stack.currentRowChanged.connect(self._show_frame)
        self.variables = QTreeWidget()
        self.variables.setHeaderLabels(["Name", "Value"])
        self.expression = QLineEdit(placeholderText="Evaluate an expression while paused")
        self.expression.returnPressed.connect(self._evaluate)
        layout.addWidget(self.stack, 1)
        layout.addWidget(self.variables, 2)
        layout.addWidget(self.expression)
        self.set_paused(False)

    def attach(self, session):
        self.session = session
        session.paused.connect(self._paused)
        session.running.connect(lambda: self.set_paused(False))
        session.evaluated.connect(
            lambda expr, result: QTreeWidgetItem(self.variables, ["> " + expr, result]))

    def detach(self):
        self.session = None
        self.set_paused(False)

    def set_paused(self, paused):
        self.is_paused = paused
        for widget in [*self.buttons, self.expression]:
            widget.setEnabled(paused)
        if not paused:
            self.frames = []
            self.stack.clear()
            self.variables.clear()

    def send(self, command):
        if self.session and self.is_paused:
            self.session.send(command)
            self.set_paused(False)

    def _paused(self, stack, error):
        self.set_paused(True)
        self.frames = stack
        for frame in stack:
            self.stack.addItem(f"{frame['function']}  ({Path(frame['file']).name}:{frame['line']})")
        self.stack.setCurrentRow(0)
        if error:
            QTreeWidgetItem(self.variables, ["Uncaught exception", error])

    def _show_frame(self, row):
        if 0 <= row < len(self.frames):
            frame = self.frames[row]
            self.variables.clear()
            for name, value in frame["locals"].items():
                QTreeWidgetItem(self.variables, [name, value])
            self.frame_selected.emit(frame["file"], frame["line"])

    def _evaluate(self):
        if self.session and self.expression.text():
            self.session.send("eval", expr=self.expression.text(), frame=max(self.stack.currentRow(), 0))
            self.expression.clear()
