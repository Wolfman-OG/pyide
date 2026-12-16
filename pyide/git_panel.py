"""Basic Git: status, diff, stage, commit, branches, pull and push."""
import shutil
import subprocess

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton,
                               QVBoxLayout, QWidget)

from . import procutil


def git(cwd, *args):
    """Return (ok, output). Never prompts."""
    if not shutil.which("git"):
        return False, "Git is not installed or not on PATH."
    result = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(cwd),
                            capture_output=True, text=True, encoding="utf-8", errors="replace",
                            **procutil.run_kwargs())
    return result.returncode == 0, result.stdout if result.returncode == 0 else result.stderr


def parse_status(output):
    """Parse `git status --porcelain -z` into (code, path) pairs."""
    parts = iter(output.split("\0"))
    entries = []
    for part in parts:
        if len(part) > 3:
            code, path = part[:2], part[3:]
            if "R" in code or "C" in code:
                next(parts, None)  # skip the original name
            entries.append((code, path))
    return entries


class GitPanel(QWidget):
    def __init__(self, project_getter, console):
        super().__init__()
        self.project, self.console = project_getter, console
        layout = QVBoxLayout(self)
        self.branch = QLabel()
        self.files = QListWidget()
        self.files.currentItemChanged.connect(self._show_diff)
        self.diff = QPlainTextEdit(readOnly=True)
        self.diff.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.diff.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.message = QLineEdit(placeholderText="Commit message")

        def row(*buttons):
            box = QHBoxLayout()
            for text, slot in buttons:
                button = QPushButton(text)
                button.clicked.connect(lambda _=False, s=slot: s())
                box.addWidget(button)
            layout.addLayout(box)

        layout.addWidget(self.branch)
        row(("Refresh", self.refresh), ("Init", self.init), ("Branch", self.switch_branch), ("Log", self.log))
        layout.addWidget(self.files, 1)
        row(("Stage", self.stage), ("Stage all", self.stage_all), ("Unstage", self.unstage))
        layout.addWidget(self.diff, 2)
        layout.addWidget(self.message)
        row(("Commit", self.commit), ("Pull", self.pull), ("Push", self.push))

    def refresh(self):
        self.files.clear()
        self.diff.clear()
        ok, output = git(self.project(), "status", "--porcelain", "-z", "--untracked-files=all")
        if not ok:
            self.branch.setText("Not a Git repository (press Init to create one)")
            return
        _, branch = git(self.project(), "branch", "--show-current")
        self.branch.setText(f"Branch: {branch.strip() or '(detached)'}")
        for code, path in parse_status(output):
            item = QListWidgetItem(f"{code}  {path}")
            item.setData(Qt.UserRole, (code, path))
            self.files.addItem(item)

    def _selected(self):
        item = self.files.currentItem()
        return item.data(Qt.UserRole) if item else None

    def _show_diff(self, *_):
        selected = self._selected()
        if not selected:
            return
        code, path = selected
        if code == "??":
            self.diff.setPlainText("New file (not tracked yet).")
            return
        _, staged = git(self.project(), "diff", "--cached", "--", f":/{path}")
        _, unstaged = git(self.project(), "diff", "--", f":/{path}")
        self.diff.setPlainText(staged + unstaged)

    def _do(self, *args):
        ok, output = git(self.project(), *args)
        if not ok:
            QMessageBox.warning(self, "Git", output or "Git command failed.")
        self.refresh()
        return ok

    def init(self):
        self._do("init")

    def stage(self):
        if self._selected():
            self._do("add", "--", f":/{self._selected()[1]}")

    def stage_all(self):
        self._do("add", "--all")

    def unstage(self):
        if self._selected():
            path = f":/{self._selected()[1]}"
            has_commit, _ = git(self.project(), "rev-parse", "--verify", "HEAD")
            self._do(*(("reset", "-q", "HEAD", "--", path) if has_commit else ("rm", "--cached", "-q", "--", path)))

    def commit(self):
        if not self.message.text().strip():
            QMessageBox.information(self, "Git", "Enter a commit message first.")
        elif self._do("commit", "-m", self.message.text().strip()):
            self.message.clear()

    def switch_branch(self):
        _, output = git(self.project(), "branch", "--format=%(refname:short)")
        name, ok = QInputDialog.getItem(self, "Switch or create branch", "Branch name",
                                        output.split(), 0, True)
        name = name.strip()
        if ok and name and not name.startswith("-"):
            self._do("switch", *([] if name in output.split() else ["-c"]), name)

    def log(self):
        _, output = git(self.project(), "log", "--oneline", "--decorate", "-n", "100")
        self.diff.setPlainText(output)

    def _remote(self, *args):
        if shutil.which("git"):
            self.console.run([["git", *args]], self.project(), on_done=lambda _: self.refresh())

    def pull(self):
        self._remote("pull", "--ff-only")

    def push(self):
        self._remote("push")
