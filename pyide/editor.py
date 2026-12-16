"""Code editor: highlighting, line numbers, breakpoints, lint marks, completion."""
import builtins
import json
import keyword
import re
import sys
from pathlib import Path

from PySide6.QtCore import QProcess, QRect, QSize, QStringListModel, Qt, QTimer, Signal
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QPainter, QPalette, QSyntaxHighlighter,
                           QTextCharFormat, QTextCursor, QTextFormat)
from . import procutil, themes
from PySide6.QtWidgets import QCompleter, QPlainTextEdit, QTextEdit, QToolTip, QWidget


def ruff_command():
    """Ruff executable: bundled next to the app when frozen, else the module."""
    import shutil
    if getattr(sys, "frozen", False):
        bundled = Path(getattr(sys, "_MEIPASS", ""), "ruff.exe" if sys.platform == "win32" else "ruff")
        return [str(bundled)] if bundled.exists() else [shutil.which("ruff") or "ruff"]
    try:
        import ruff.__main__ as ruff_main
        return [ruff_main.find_ruff_bin()]  # run the binary directly: no console, faster
    except (ImportError, FileNotFoundError, OSError):
        return [sys.executable, "-m", "ruff"]


def _format(color, bold=False, italic=False):
    fmt = QTextCharFormat()
    fmt.setForeground(QColor(color))
    fmt.setFontItalic(italic)
    if bold:
        fmt.setFontWeight(QFont.Bold)
    return fmt


BUILTIN_NAMES = frozenset(n for n in dir(builtins) if not n.startswith("_"))


class Highlighter(QSyntaxHighlighter):
    """Colours Python code as it is typed. Colours come from the theme."""

    TOKEN = re.compile(
        r"(?P<comment>\#.*)|(?P<triple>(?:\b[rRbBfFuU]{1,2})?(?:'''|\"\"\"))|"
        r"(?P<string>(?:\b[rRbBfFuU]{1,2})?(?:'(?:\\.|[^'\\])*'?|\"(?:\\.|[^\"\\])*\"?))|"
        r"(?P<decorator>^\s*@[\w.]+)|(?P<defname>(?<=\bdef )\w+|(?<=\bclass )\w+)|"
        r"(?P<word>\b[A-Za-z_]\w*\b)|(?P<number>\b\d[\w.]*)")

    def __init__(self, document, syntax):
        super().__init__(document)
        self.set_syntax(syntax, rehighlight=False)

    def set_syntax(self, syntax, rehighlight=True):
        self.formats = {
            "comment": _format(syntax["comment"], italic=True),
            "string": _format(syntax["string"]),
            "decorator": _format(syntax["decorator"]),
            "number": _format(syntax["number"]),
            "keyword": _format(syntax["keyword"], bold=True),
            "defname": _format(syntax["defname"], bold=True),
            "builtin": _format(syntax["builtin"]),
            "self": _format(syntax["self"], italic=True),
        }
        if rehighlight:
            self.rehighlight()

    def highlightBlock(self, text):
        position = 0
        self.setCurrentBlockState(0)
        if self.previousBlockState() in (1, 2):
            quote = "'''" if self.previousBlockState() == 1 else '"""'
            position = self._triple(text, 0, 0, quote)
        while position is not None:
            match = self.TOKEN.search(text, position)
            if not match:
                break
            kind, start, position = match.lastgroup, match.start(), match.end()
            if kind == "triple":
                position = self._triple(text, start, position, match.group()[-3:])
                continue
            if kind == "word":
                word = match.group()
                if word in keyword.kwlist:
                    kind = "keyword"
                elif word in ("self", "cls"):
                    kind = "self"
                elif word in BUILTIN_NAMES:
                    kind = "builtin"
                else:
                    continue
            self.setFormat(start, position - start, self.formats[kind])

    def _triple(self, text, start, search_from, quote):
        end = text.find(quote, search_from)
        if end < 0:
            self.setCurrentBlockState(1 if quote == "'''" else 2)
            self.setFormat(start, len(text) - start, self.formats["string"])
            return None
        self.setFormat(start, end + 3 - start, self.formats["string"])
        return end + 3


class Gutter(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return QSize(self.editor.gutter_width(), 0)

    def paintEvent(self, event):
        self.editor.paint_gutter(event)

    def mousePressEvent(self, event):
        line = self.editor.cursorForPosition(event.position().toPoint()).blockNumber()
        self.editor.toggle_breakpoint(line + 1)


class CodeEditor(QPlainTextEdit):
    breakpoints_changed = Signal()
    problems_changed = Signal()

    def __init__(self, path=None, python=sys.executable, theme=None):
        super().__init__()
        self.path = Path(path).resolve() if path else None
        self.python = python
        self.problems = []
        self.debug_line = None
        self.theme = theme or themes.THEMES["light"]
        self._marks = []  # cursors, so breakpoints move with the text
        self._jedi_env = None
        font = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        font.setPointSize(11)
        self.setFont(font)
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))
        self.setLineWrapMode(QPlainTextEdit.NoWrap)
        if self.path and self.path.exists():
            self.setPlainText(self.path.read_text(encoding="utf-8"))
        self.document().setModified(False)
        if not self.path or self.is_python():
            self.highlighter = Highlighter(self.document(), self.theme["syntax"])

        self.gutter = Gutter(self)
        self.blockCountChanged.connect(lambda _: self._resize_gutter())
        self.updateRequest.connect(self._scroll_gutter)
        self.cursorPositionChanged.connect(self.refresh_highlights)

        self.completer = QCompleter(self)
        self.completer.setModel(QStringListModel(self.completer))
        self.completer.setWidget(self)
        self.completer.setCompletionMode(QCompleter.PopupCompletion)
        self.completer.activated.connect(self._insert_completion)

        self.lint_process = None
        self.lint_timer = QTimer(self, singleShot=True, interval=600)
        self.lint_timer.timeout.connect(self.lint)
        self.textChanged.connect(self.lint_timer.start)
        self.lint_timer.start()
        self._resize_gutter()
        self.apply_theme(self.theme)

    def is_python(self):
        return self.path is None or self.path.suffix in (".py", ".pyw", ".pyi")

    def apply_theme(self, theme):
        """Set every editor colour explicitly, so text is readable in any system theme."""
        self.theme = theme
        palette = self.palette()
        palette.setColor(QPalette.Base, QColor(theme["editor_bg"]))
        palette.setColor(QPalette.Text, QColor(theme["editor_fg"]))
        palette.setColor(QPalette.Highlight, QColor(theme["selection"]))
        palette.setColor(QPalette.HighlightedText, QColor(theme["editor_fg"]))
        self.setPalette(palette)
        if hasattr(self, "highlighter"):
            self.highlighter.set_syntax(theme["syntax"])
        self.gutter.update()
        self.refresh_highlights()

    def save(self):
        self.path.write_text(self.toPlainText(), encoding="utf-8")
        self.document().setModified(False)

    # Breakpoints
    def breakpoints(self):
        return sorted({mark.blockNumber() + 1 for mark in self._marks})

    def toggle_breakpoint(self, line):
        existing = [m for m in self._marks if m.blockNumber() + 1 == line]
        if existing:
            self._marks = [m for m in self._marks if m not in existing]
        else:
            block = self.document().findBlockByNumber(line - 1)
            if not block.isValid():
                return
            self._marks.append(QTextCursor(block))
        self.gutter.update()
        self.breakpoints_changed.emit()

    # Gutter
    def gutter_width(self):
        return 28 + self.fontMetrics().horizontalAdvance("9") * len(str(self.blockCount()))

    def _resize_gutter(self):
        self.setViewportMargins(self.gutter_width(), 0, 0, 0)

    def _scroll_gutter(self, rect, dy):
        if dy:
            self.gutter.scroll(0, dy)
        else:
            self.gutter.update(0, rect.y(), self.gutter.width(), rect.height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        area = self.contentsRect()
        self.gutter.setGeometry(QRect(area.left(), area.top(), self.gutter_width(), area.height()))

    def paint_gutter(self, event):
        painter = QPainter(self.gutter)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(event.rect(), QColor(self.theme["gutter_bg"]))
        marked = set(self.breakpoints())
        bad = {p["line"] for p in self.problems}
        block = self.firstVisibleBlock()
        height = self.fontMetrics().height()
        while block.isValid():
            top = round(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
            if top > event.rect().bottom():
                break
            line = block.blockNumber() + 1
            if line in marked:
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(self.theme["breakpoint"]))
                painter.drawEllipse(5, top + (height - 10) // 2, 10, 10)
            painter.setPen(QColor(self.theme["gutter_problem" if line in bad else "gutter_fg"]))
            painter.drawText(0, top, self.gutter.width() - 6, height, Qt.AlignRight, str(line))
            block = block.next()

    def refresh_highlights(self):
        selections = []

        def whole_line(line, color):
            block = self.document().findBlockByNumber(line - 1)
            if block.isValid():
                selection = QTextEdit.ExtraSelection()
                selection.format.setBackground(QColor(color))
                selection.format.setProperty(QTextFormat.FullWidthSelection, True)
                selection.cursor = QTextCursor(block)
                selections.append(selection)

        whole_line(self.textCursor().blockNumber() + 1, self.theme["current_line"])
        if self.debug_line:
            whole_line(self.debug_line, self.theme["debug_line"])
        for problem in self.problems:
            block = self.document().findBlockByNumber(problem["line"] - 1)
            if block.isValid():
                selection = QTextEdit.ExtraSelection()
                selection.format.setUnderlineStyle(QTextCharFormat.WaveUnderline)
                selection.format.setUnderlineColor(QColor(self.theme["squiggle"]))
                cursor = QTextCursor(block)
                cursor.setPosition(block.position() + min(problem["column"] - 1, max(block.length() - 2, 0)))
                cursor.movePosition(QTextCursor.EndOfBlock, QTextCursor.KeepAnchor)
                selection.cursor = cursor
                selections.append(selection)
        self.setExtraSelections(selections)

    def goto_line(self, line):
        block = self.document().findBlockByNumber(line - 1)
        if block.isValid():
            self.setTextCursor(QTextCursor(block))
            self.centerCursor()

    # Lint (ruff, run on the unsaved buffer)
    def lint(self):
        if not self.is_python():
            return
        if self.lint_process:
            self.lint_timer.start()
            return
        process = QProcess(self)
        procutil.hide_console(process)
        self.lint_process = process
        process.finished.connect(self._lint_done)
        process.errorOccurred.connect(lambda _: setattr(self, "lint_process", None))
        if self.path:
            process.setWorkingDirectory(str(self.path.parent))
        name = str(self.path or "untitled.py")
        program, *prefix = ruff_command()
        process.start(program, [*prefix, "check", "--output-format=json",
                                "--no-cache", "--stdin-filename", name, "-"])
        process.write(self.toPlainText().encode())
        process.closeWriteChannel()

    def _lint_done(self, *_):
        process, self.lint_process = self.lint_process, None
        if not process:
            return
        try:
            found = json.loads(bytes(process.readAllStandardOutput()) or b"[]")
        except ValueError:
            found = []
        process.deleteLater()
        self.problems = [{"line": p["location"]["row"], "column": p["location"]["column"],
                          "message": f"{p.get('code') or 'syntax'}: {p['message']}"} for p in found]
        self.refresh_highlights()
        self.gutter.update()
        self.problems_changed.emit()

    def event(self, event):
        if event.type() == event.Type.ToolTip:
            line = self.cursorForPosition(self.viewport().mapFrom(self, event.pos())).blockNumber() + 1
            text = "\n".join(p["message"] for p in self.problems if p["line"] == line)
            QToolTip.showText(event.globalPos(), text, self) if text else QToolTip.hideText()
            return True
        return super().event(event)

    # Completion (jedi)
    def _prefix(self):
        cursor = self.textCursor()
        return re.search(r"\w*$", cursor.block().text()[:cursor.positionInBlock()]).group()

    def completions(self):
        import jedi
        if self._jedi_env is None:
            try:
                self._jedi_env = jedi.create_environment(self.python, safe=False)
            except Exception:
                self._jedi_env = jedi.get_default_environment()
        cursor = self.textCursor()
        script = jedi.Script(self.toPlainText(), path=self.path, environment=self._jedi_env)
        found = script.complete(cursor.blockNumber() + 1, cursor.positionInBlock())
        return list(dict.fromkeys(c.name for c in found))[:200]

    def show_completions(self):
        if not self.is_python():
            return
        try:
            names = self.completions()
        except Exception:
            names = []
        if not names:
            self.completer.popup().hide()
            return
        self.completer.model().setStringList(names)
        self.completer.setCompletionPrefix(self._prefix())
        popup = self.completer.popup()
        popup.setCurrentIndex(self.completer.completionModel().index(0, 0))
        rect = self.cursorRect()
        rect.translate(self.gutter_width(), 0)
        rect.setWidth(260)
        self.completer.complete(rect)

    def _insert_completion(self, text):
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.Left, QTextCursor.KeepAnchor, len(self._prefix()))
        cursor.insertText(text)
        self.setTextCursor(cursor)

    def keyPressEvent(self, event):
        key = event.key()
        popup = self.completer.popup()
        if popup.isVisible() and key in (Qt.Key_Enter, Qt.Key_Return, Qt.Key_Tab,
                                         Qt.Key_Escape, Qt.Key_Backtab):
            event.ignore()  # let the completer handle it
            return
        if key == Qt.Key_Space and event.modifiers() & (Qt.ControlModifier | Qt.MetaModifier):
            self.show_completions()
            return
        if key == Qt.Key_Tab:
            self._indent(1)
        elif key == Qt.Key_Backtab:
            self._indent(-1)
        elif key in (Qt.Key_Return, Qt.Key_Enter):
            cursor = self.textCursor()
            before = cursor.block().text()[:cursor.positionInBlock()]
            indent = re.match(r"[ \t]*", before).group()
            if before.rstrip().endswith(":"):
                indent += "    "
            cursor.insertText("\n" + indent)
            self.setTextCursor(cursor)
        else:
            super().keyPressEvent(event)
            if event.text() == "." or (popup.isVisible() and (event.text().isidentifier()
                                                              or key == Qt.Key_Backspace)):
                self.show_completions()

    def _indent(self, direction):
        cursor = self.textCursor()
        if direction > 0 and not cursor.hasSelection():
            cursor.insertText(" " * (4 - cursor.positionInBlock() % 4))
            return
        document = self.document()
        first = document.findBlock(cursor.selectionStart()).blockNumber()
        end = cursor.selectionEnd() - (1 if cursor.hasSelection() else 0)
        last = document.findBlock(max(end, cursor.selectionStart())).blockNumber()
        cursor.beginEditBlock()
        for number in range(first, last + 1):
            line = QTextCursor(document.findBlockByNumber(number))
            if direction > 0:
                line.insertText("    ")
            else:
                text = line.block().text()
                for _ in range(min(4, len(text) - len(text.lstrip(" ")))):
                    line.deleteChar()
        cursor.endEditBlock()
