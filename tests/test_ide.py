import os
import sys
import time
from pathlib import Path

import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("PYIDE_DEFAULT_ENV", tempfile.mkdtemp(prefix="pyide-env-"))

import pytest
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from pyide import build, themes
from pyide.help_dialog import SECTIONS, HelpDialog
from pyide.git_panel import git, parse_status
from pyide.main_window import MainWindow

APP = QApplication.instance() or QApplication([])


def wait(condition, timeout=60):
    end = time.time() + timeout
    while not condition():
        APP.processEvents()
        time.sleep(0.01)
        assert time.time() < end, "timed out"


@pytest.fixture
def window(tmp_path):
    (tmp_path / "main.py").write_text(
        "def add(a, b):\n    total = a + b\n    return total\n\n\nprint('sum', add(2, 3))\n")
    w = MainWindow(str(tmp_path))
    w.open_file("main.py")
    yield w
    w.console.stop()
    wait(lambda: not w.console.is_running())
    for editor in w.editors():
        editor.document().setModified(False)
    w.close()


def output(w):
    return w.console.view.toPlainText()


def test_run(window):
    window.run()
    wait(lambda: not window.console.is_running())
    assert "sum 5" in output(window) and "[exit code 0]" in output(window)


def test_input(window):
    window.current().setPlainText("print('hi', input())\n")
    window.run()
    window.console.input.setText("there")
    window.console.send_input()
    wait(lambda: not window.console.is_running())
    assert "hi there" in output(window)


def test_debugger(window):
    window.current().toggle_breakpoint(2)
    window.debug_or_continue()
    panel = window.debug_panel
    wait(lambda: panel.is_paused)
    assert panel.frames[0]["line"] == 2
    assert panel.frames[0]["locals"] == {"a": "2", "b": "3"}
    panel.send("next")
    wait(lambda: panel.is_paused)
    assert panel.frames[0]["line"] == 3 and panel.frames[0]["locals"]["total"] == "5"
    results = []
    window.session.evaluated.connect(lambda e, r: results.append(r))
    panel.expression.setText("total * 10")
    panel._evaluate()
    wait(lambda: results)
    assert results == ["50"]
    window.debug_or_continue()
    wait(lambda: window.session is None)
    assert "sum 5" in output(window) and "[exit code 0]" in output(window)


def test_debugger_without_breakpoints_and_exception(window):
    window.debug_or_continue()
    wait(lambda: window.session is None)
    assert "sum 5" in output(window)
    window.current().setPlainText("x = 1\ny = x / 0\n")
    window.debug_or_continue()
    wait(lambda: window.debug_panel.is_paused)
    assert window.debug_panel.frames[0]["line"] == 2
    window.debug_panel.send("continue")
    wait(lambda: window.session is None)
    assert "ZeroDivisionError" in output(window)


def test_breakpoint_follows_text(window):
    editor = window.current()
    editor.toggle_breakpoint(2)
    editor.goto_line(1)
    editor.insertPlainText("# new\n")
    assert editor.breakpoints() == [3]


def test_lint_and_completion(window):
    editor = window.current()
    editor.setPlainText("import os\nprint(missing)\n")
    wait(lambda: any("F821" in p["message"] for p in editor.problems))
    editor.setPlainText("import os\nos.pa")
    cursor = editor.textCursor()
    cursor.movePosition(cursor.MoveOperation.End)
    editor.setTextCursor(cursor)
    assert "path" in editor.completions()


def test_tests_run(window, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Yes)  # download pytest
    Path(window.project, "test_sample.py").write_text("def test_ok():\n    assert 1 + 1 == 2\n")
    window.test_all()
    wait(lambda: not window.console.is_running(), 120)
    assert "1 passed" in output(window)


def test_git(window):
    project = window.project
    window.git_panel.init()
    git(project, "config", "user.email", "t@example.com")
    git(project, "config", "user.name", "Test")
    window.git_panel.stage_all()
    window.git_panel.message.setText("first")
    window.git_panel.commit()
    assert git(project, "log", "--oneline")[1].count("first") == 1
    assert parse_status("R  new.py\0old.py\0?? a b.py\0") == [("R ", "new.py"), ("??", "a b.py")]


@pytest.mark.skipif(not os.environ.get("PYIDE_BUILD_TESTS"), reason="slow; set PYIDE_BUILD_TESTS=1")
@pytest.mark.parametrize("kind", [build.EXECUTABLE, build.PACKAGE, build.INSTALL])
def test_build(window, kind):
    if kind == build.PACKAGE:
        Path(window.project, "pyproject.toml").write_text(
            build.PYPROJECT.format(name="demo", version="1.0.0"))
    commands = build.build_commands(sys.executable, kind, entry="main.py", name="demo")
    window.console.run(commands, window.project)
    wait(lambda: not window.console.is_running(), 400)
    dist = Path(window.project, "dist")
    pattern = {build.EXECUTABLE: "demo*", build.PACKAGE: "*.whl", build.INSTALL: "installer/*"}[kind]
    assert list(dist.glob(pattern)), output(window)


def luminance(color):
    def channel(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * channel(color.red()) + 0.7152 * channel(color.green()) + 0.0722 * channel(color.blue())


def contrast(a, b):
    from PySide6.QtGui import QColor
    la, lb = sorted((luminance(QColor(a)), luminance(QColor(b))), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("name", ["light", "dark"])
def test_text_is_readable_in_theme(name):
    t = themes.THEMES[name]
    # The reported bug: typed text vanished on the highlighted current line.
    for background in ("editor_bg", "current_line", "debug_line"):
        assert contrast(t["editor_fg"], t[background]) >= 7, background
    for colour in t["syntax"].values():
        assert contrast(colour, t["editor_bg"]) >= 3.5, colour
        assert contrast(colour, t["current_line"]) >= 3.0, colour
    assert contrast(t["window_text"], t["window"]) >= 7
    assert contrast(t["text"], t["base"]) >= 7


def test_typing_is_visible_even_with_a_dark_system_palette(window):
    """Typing in an empty editor must give dark-on-light (or light-on-dark) pixels, never white on white."""
    from PySide6.QtGui import QColor
    editor = window.current()
    for name in ("light", "dark"):
        window.set_theme(name)
        editor.setPlainText("")
        editor.setFocus()
        QTest.keyClicks(editor, "print(42)")
        editor.show()
        APP.processEvents()
        image = editor.viewport().grab().toImage()
        background = QColor(themes.THEMES[name]["current_line"])
        far = max(abs(image.pixelColor(x, y).lightness() - background.lightness())
                  for x in range(0, 120) for y in range(0, 24))
        assert far > 80, f"{name}: typed text not distinguishable from the line background"


def test_syntax_highlighting_colours(window):
    editor = window.current()
    editor.setPlainText("def f(self):\n    return len('x') + 1  # note\n")
    window.set_theme("dark")
    syntax = themes.THEMES["dark"]["syntax"]
    used = {f.format.foreground().color().name()
            for n in range(2) for f in editor.document().findBlockByNumber(n).layout().formats()}
    assert {syntax["keyword"], syntax["defname"], syntax["self"], syntax["builtin"],
            syntax["string"], syntax["number"], syntax["comment"]} <= used


def test_switching_theme_updates_editors_and_app(window):
    window.set_theme("dark")
    assert window.current().palette().color(window.current().palette().ColorRole.Base).name() == themes.THEMES["dark"]["editor_bg"]
    window.set_theme("light")
    assert window.current().theme is themes.THEMES["light"]
    assert window.theme_actions["light"].isChecked()


def test_create_file_then_run_without_building(window):
    editor = window.create_file(Path(window.project) / "hello")  # no extension -> .py
    assert editor.path.name == "hello.py" and editor.path.exists()
    QTest.keyClicks(editor, "print('hi from my new file')")
    window.run()
    wait(lambda: not window.console.is_running())
    assert "hi from my new file" in output(window)
    assert window.output_dock.isVisible() or not window.isVisible()
    assert window.bottom_tabs.currentWidget() is window.console


def test_new_file_and_folder_stay_inside_project(window, monkeypatch, tmp_path):
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warned.append(a))
    assert window.create_file(tmp_path.parent / "outside.py") is None and warned
    window.create_folder(tmp_path / "pkg")
    assert (tmp_path / "pkg").is_dir()
    assert window.create_file(tmp_path / "pkg" / "mod.py").path.exists()


def test_run_with_no_file_explains_what_to_do(window, monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: shown.append(a[2]))
    window.tabs.removeTab(0)
    window.run()
    assert shown and "New file" in shown[0]


def test_user_code_runs_in_writable_environment(window):
    from pyide import envs
    assert window.python == envs.find_interpreter(window.project)
    assert window.python.startswith(str(envs.default_env_dir()))


def test_help_covers_every_section_and_build_options():
    dialog = HelpDialog(None, "build")
    text = dialog.browser.toPlainText()
    for _, title in SECTIONS:
        assert title in text, title
    for phrase in ("Standalone executable", "Python package", "Installer", "Entry script", "Single file",
                   "GUI app", "Version", "F5"):
        assert phrase in text, phrase


def test_build_dialog_explains_each_option(window):
    dialog = build.BuildDialog(window.project, "main.py", window)
    seen = set()
    for kind in (build.EXECUTABLE, build.PACKAGE, build.INSTALL):
        dialog.kind.setCurrentText(kind)
        seen.add(dialog.description.text())
    assert len(seen) == 3
    dialog.kind.setCurrentText(build.PACKAGE)
    assert not dialog.windowed.isEnabled()
