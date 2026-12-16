import os
from pathlib import Path

from PySide6.QtCore import QDir, QSettings, Qt
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import (QApplication, QDockWidget, QFileDialog, QFileSystemModel,
                               QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem,
                               QMainWindow, QMenu, QMessageBox, QPushButton, QStackedWidget,
                               QTabWidget, QToolBar, QTreeView, QVBoxLayout, QWidget)

from . import __version__, build, envs, themes
from .console import Console
from .debugger import DebugPanel, DebugSession
from .editor import CodeEditor
from .git_panel import GitPanel
from .help_dialog import HelpDialog
from .packages import PackageDialog


class Welcome(QWidget):
    """Shown when no file is open, so a new user knows where to start."""

    def __init__(self, window):
        super().__init__()
        label = QLabel(
            "<h2>Welcome to PyIDE</h2>"
            "<p>1. Create a file: <b>File &gt; New file</b> (Ctrl+N)<br>"
            "2. Type your code<br>"
            "3. Press <b>F5</b> to run it - the output appears in the Console below<br>"
            "4. Press <b>F1</b> any time for help</p>")
        label.setTextFormat(Qt.RichText)
        label.setAlignment(Qt.AlignCenter)
        row = QHBoxLayout()
        row.addStretch()
        for text, slot in (("New file", window.new_file), ("Open folder", window.choose_project),
                           ("Help", window.show_help)):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, s=slot: s())
            row.addWidget(button)
        row.addStretch()
        layout = QVBoxLayout(self)
        layout.addStretch()
        layout.addWidget(label)
        layout.addLayout(row)
        layout.addStretch()


class MainWindow(QMainWindow):
    def __init__(self, project=None):
        super().__init__()
        self.resize(1400, 900)
        self.theme_name = themes.load_name()
        themes.apply(QApplication.instance(), self.theme_name)
        self.project = str(Path(project or os.getcwd()).resolve())
        self.python = envs.find_interpreter(self.project)
        self.session = None
        self._help = None

        self.tabs = QTabWidget(tabsClosable=True, movable=True, documentMode=True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(lambda _: self.show_problems())
        self.stack = QStackedWidget()
        self.stack.addWidget(Welcome(self))
        self.stack.addWidget(self.tabs)
        self.setCentralWidget(self.stack)

        self.model = QFileSystemModel(self)
        self.model.setFilter(QDir.AllEntries | QDir.NoDotAndDotDot | QDir.Hidden)
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setHeaderHidden(True)
        for column in (1, 2, 3):
            self.tree.hideColumn(column)
        self.tree.doubleClicked.connect(self._tree_open)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._tree_menu)
        self.console = Console()
        self.console.view.location_clicked.connect(self.open_at)
        self.console.running_changed.connect(self._running_changed)
        self.problems = QListWidget()
        self.problems.itemActivated.connect(lambda i: self.current().goto_line(i.data(Qt.UserRole)))
        self.debug_panel = DebugPanel()
        self.debug_panel.frame_selected.connect(self.show_debug_line)
        self.git_panel = GitPanel(lambda: self.project, self.console)

        def dock(title, widget, area):
            panel = QDockWidget(title, self)
            panel.setObjectName(title)
            panel.setWidget(widget)
            self.addDockWidget(area, panel)
            return panel

        # One dock per area with its own tabs: Qt's tabified docks can leave a
        # duplicate tab bar behind.
        self.bottom_tabs, self.side_tabs = QTabWidget(), QTabWidget()
        self.bottom_tabs.addTab(self.console, "Console")
        self.bottom_tabs.addTab(self.problems, "Problems")
        self.side_tabs.addTab(self.debug_panel, "Debugger")
        self.side_tabs.addTab(self.git_panel, "Git")
        self.files_dock = dock("Files", self.tree, Qt.LeftDockWidgetArea)
        self.output_dock = dock("Output", self.bottom_tabs, Qt.BottomDockWidgetArea)
        self.tools_dock = dock("Tools", self.side_tabs, Qt.RightDockWidgetArea)
        self.resizeDocks([self.files_dock, self.tools_dock], [240, 340], Qt.Horizontal)
        self.resizeDocks([self.output_dock], [260], Qt.Vertical)

        self._build_menus()
        self.interpreter_label = QLabel()
        self.statusBar().addPermanentWidget(self.interpreter_label)
        self.open_project(self.project)

    def _build_menus(self):
        toolbar = QToolBar("Main")
        toolbar.setObjectName("Main")
        toolbar.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.addToolBar(toolbar)
        toolbar_text = {"Run": "\u25b6 Run", "Stop": "\u25a0 Stop"}  # visible in both themes
        menus = {
            "File": [("New file...", "Ctrl+N", self.new_file, False),
                     ("New folder...", "", self.new_folder, False),
                     ("New unsaved file", "Ctrl+Shift+N", self.new_scratch_file, False),
                     ("Open file...", QKeySequence.Open, self.choose_file, False),
                     ("Open folder...", "Ctrl+Shift+O", self.choose_project, False),
                     ("Save", QKeySequence.Save, self.save, False),
                     ("Find", QKeySequence.Find, self.find, False),
                     ("Quit", QKeySequence.Quit, self.close, False)],
            "Run": [("Run", "F5", self.run, True),
                    ("Debug", "F6", self.debug_or_continue, True),
                    ("Stop", "Shift+F5", self.console.stop, True),
                    ("Toggle breakpoint", "F9", self.toggle_breakpoint, False),
                    ("Step over", "F10", lambda: self.debug_panel.send("next"), False),
                    ("Step into", "F11", lambda: self.debug_panel.send("step"), False),
                    ("Step out", "Shift+F11", lambda: self.debug_panel.send("return"), False)],
            "Test": [("Test all", "Ctrl+Shift+T", self.test_all, True),
                     ("Test this file", "Ctrl+T", self.test_file, False)],
            "Build": [("Build...", "Ctrl+B", self.build, True)],
            "Tools": [("Packages...", "Ctrl+Shift+P", self.packages, True)],
        }
        for title, entries in menus.items():
            menu = self.menuBar().addMenu(title)
            for text, shortcut, slot, on_toolbar in entries:
                action = QAction(text, self)
                if shortcut:
                    action.setShortcut(QKeySequence(shortcut))
                if text in toolbar_text:
                    action.setIconText(toolbar_text[text])
                action.triggered.connect(lambda _=False, s=slot: s())
                menu.addAction(action)
                if on_toolbar:
                    toolbar.addAction(action)

        view = self.menuBar().addMenu("View")
        theme_menu = view.addMenu("Theme")
        group = QActionGroup(self)
        self.theme_actions = {}
        for name, label in (("light", "Light mode"), ("dark", "Dark mode")):
            action = QAction(label, self, checkable=True)
            action.setChecked(name == self.theme_name)
            action.triggered.connect(lambda _=False, n=name: self.set_theme(n))
            group.addAction(action)
            theme_menu.addAction(action)
            self.theme_actions[name] = action
        view.addSeparator()
        for panel in (self.files_dock, self.output_dock, self.tools_dock):
            view.addAction(panel.toggleViewAction())
        toggle = QAction("Theme", self)
        toggle.setToolTip("Switch between light and dark mode")
        toggle.triggered.connect(
            lambda: self.set_theme("light" if self.theme_name == "dark" else "dark"))
        toolbar.addSeparator()
        toolbar.addAction(toggle)

        help_menu = self.menuBar().addMenu("Help")
        for text, shortcut, anchor in (("How to use PyIDE", "F1", "start"),
                                       ("Running code and seeing output", "", "run"),
                                       ("Creating a package or installer", "", "build"),
                                       ("Keyboard shortcuts", "", "keys")):
            action = QAction(text, self)
            if shortcut:
                action.setShortcut(QKeySequence(shortcut))
            action.triggered.connect(lambda _=False, a=anchor: self.show_help(a))
            help_menu.addAction(action)
        help_menu.addSeparator()
        about = QAction("About PyIDE", self)
        about.triggered.connect(lambda: QMessageBox.about(
            self, "About PyIDE",
            f"PyIDE {__version__}\nA small IDE to run, debug, test and build Python programs."))
        help_menu.addAction(about)

    # Look and help
    def set_theme(self, name):
        self.theme_name = name
        themes.apply(QApplication.instance(), name)
        themes.save_name(name)
        self.theme_actions[name].setChecked(True)
        for editor in self.editors():
            editor.apply_theme(themes.THEMES[name])

    def show_help(self, anchor="start"):
        if not self._help:
            self._help = HelpDialog(self)
        self._help.show_section(anchor)
        self._help.show()
        self._help.raise_()

    def show_first_run_help(self):
        settings = QSettings("PyIDE", "PyIDE")
        if not settings.value("help_seen", False, type=bool):
            settings.setValue("help_seen", True)
            self.show_help("start")

    def show_output(self, tab=None):
        self.output_dock.show()
        self.output_dock.raise_()
        self.bottom_tabs.setCurrentWidget(tab or self.console)

    # Project and files
    def choose_project(self):
        path = QFileDialog.getExistingDirectory(self, "Open folder", self.project)
        if path and self.maybe_save_all():
            while self.tabs.count():
                self.tabs.removeTab(0)
            self._update_welcome()
            self.open_project(path)

    def open_project(self, path):
        self.project = str(Path(path).resolve())
        self.model.setRootPath(self.project)
        self.tree.setRootIndex(self.model.index(self.project))
        self.setWindowTitle(f"PyIDE - {self.project}")
        self.refresh_interpreter(create=True)
        self.git_panel.refresh()

    def refresh_interpreter(self, create=False):
        if create and not envs.find_interpreter(self.project).startswith(self.project):
            # First use: set up the per-user environment where your code will run.
            self.statusBar().showMessage("Setting up your Python workspace (first time only)...")
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                self.python = envs.find_interpreter(self.project, create=True)
            finally:
                QApplication.restoreOverrideCursor()
                self.statusBar().clearMessage()
        else:
            self.python = envs.find_interpreter(self.project)
        self.interpreter_label.setText(f"Python: {self.python}")
        for editor in self.editors():
            editor.python, editor._jedi_env = self.python, None

    def editors(self):
        return [self.tabs.widget(i) for i in range(self.tabs.count())]

    def current(self):
        return self.tabs.currentWidget()

    def _update_welcome(self):
        self.stack.setCurrentIndex(1 if self.tabs.count() else 0)

    def _tree_open(self, index):
        if not self.model.isDir(index):
            self.open_file(self.model.filePath(index))

    def _tree_menu(self, pos):
        index = self.tree.indexAt(pos)
        folder = Path(self.project)
        if index.isValid():
            path = Path(self.model.filePath(index))
            folder = path if path.is_dir() else path.parent
        menu = QMenu(self)
        new_file = menu.addAction("New file here...")
        new_file.triggered.connect(lambda: self.new_file(folder))
        new_folder = menu.addAction("New folder here...")
        new_folder.triggered.connect(lambda: self.new_folder(folder))
        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def add_editor(self, editor):
        index = self.tabs.addTab(editor, editor.path.name if editor.path else "untitled")
        editor.document().modificationChanged.connect(lambda _, e=editor: self._title(e))
        editor.breakpoints_changed.connect(self._breakpoints_changed)
        editor.problems_changed.connect(self.show_problems)
        self.tabs.setCurrentIndex(index)
        self._update_welcome()
        editor.setFocus()
        return editor

    def _new_editor(self, path):
        return CodeEditor(path, self.python, themes.THEMES[self.theme_name])

    def open_file(self, path):
        path = Path(path)
        if not path.is_absolute():
            path = Path(self.project, path)
        path = path.resolve()
        for editor in self.editors():
            if editor.path == path:
                self.tabs.setCurrentWidget(editor)
                return editor
        try:
            editor = self._new_editor(path)
        except (OSError, UnicodeDecodeError) as exc:
            QMessageBox.warning(self, "Open", f"Cannot open {path.name}: {exc}")
            return None
        return self.add_editor(editor)

    def open_at(self, path, line):
        if Path(self.project, path).is_file() and (editor := self.open_file(path)):
            editor.goto_line(line)

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open file", self.project)
        if path:
            self.open_file(path)

    def _inside_project(self, path):
        if Path(path).resolve().is_relative_to(Path(self.project).resolve()):
            return True
        QMessageBox.warning(self, "PyIDE", "Create files and folders inside the project folder.")
        return False

    def new_file(self, folder=None):
        folder = Path(folder or self.project)
        name, ok = QInputDialog.getText(
            self, "New file", f"File name (it will be created in\n{folder}):", text="main.py")
        if ok and name.strip():
            self.create_file(folder / name.strip())

    def create_file(self, path):
        path = Path(path)
        if not path.suffix:
            path = path.with_suffix(".py")
        if not self._inside_project(path):
            return None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.write_text("", encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "New file", str(exc))
            return None
        return self.open_file(path)

    def new_folder(self, folder=None):
        folder = Path(folder or self.project)
        name, ok = QInputDialog.getText(self, "New folder", f"Folder name (it will be created in\n{folder}):")
        if ok and name.strip():
            self.create_folder(folder / name.strip())

    def create_folder(self, path):
        if self._inside_project(path):
            try:
                Path(path).mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                QMessageBox.warning(self, "New folder", str(exc))

    def new_scratch_file(self):
        self.add_editor(self._new_editor(None))

    def _title(self, editor):
        name = editor.path.name if editor.path else "untitled"
        mark = " *" if editor.document().isModified() else ""
        self.tabs.setTabText(self.tabs.indexOf(editor), name + mark)

    def save(self, editor=None):
        editor = editor or self.current()
        if not editor:
            return False
        if not editor.path:
            path, _ = QFileDialog.getSaveFileName(self, "Save", self.project, "Python (*.py);;All files (*)")
            if not path:
                return False
            editor.path = Path(path).resolve()
        try:
            editor.save()
        except OSError as exc:
            QMessageBox.warning(self, "Save", str(exc))
            return False
        self._title(editor)
        self.git_panel.refresh()
        return True

    def save_all(self):
        return all([self.save(e) for e in self.editors() if e.path and e.document().isModified()])

    def _confirm(self, editor):
        if not editor.document().isModified():
            return True
        answer = QMessageBox.question(
            self, "Unsaved changes", f"Save {editor.path.name if editor.path else 'untitled'}?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        if answer == QMessageBox.Save:
            return self.save(editor)
        return answer == QMessageBox.Discard

    def maybe_save_all(self):
        return all(self._confirm(e) for e in self.editors())

    def close_tab(self, index):
        editor = self.tabs.widget(index)
        if self._confirm(editor):
            self.tabs.removeTab(index)
            editor.deleteLater()
            self._update_welcome()

    def closeEvent(self, event):
        if self.maybe_save_all():
            self.console.stop()
            event.accept()
        else:
            event.ignore()

    def find(self):
        editor = self.current()
        if not editor:
            return
        text, ok = QInputDialog.getText(self, "Find", "Text")
        if ok and text and not editor.find(text):
            editor.goto_line(1)  # wrap around
            editor.find(text)

    def show_problems(self):
        self.problems.clear()
        editor = self.current()
        for problem in editor.problems if editor else []:
            item = QListWidgetItem(f"Line {problem['line']}: {problem['message']}")
            item.setData(Qt.UserRole, problem["line"])
            self.problems.addItem(item)

    # Run, debug, test, build
    def _script(self):
        editor = self.current()
        if not editor:
            QMessageBox.information(
                self, "Run", "There is no file to run yet.\n\nCreate one with File > New file (Ctrl+N), "
                "type some code, then press F5.")
            return None
        if not editor.is_python():
            QMessageBox.information(self, "Run", "Only Python files (.py) can be run.")
            return None
        if not self.save(editor):
            return None
        self.save_all()
        return editor.path

    def run(self):
        script = self._script()
        if script:
            self.show_output()
            self.console.run([[self.python, "-u", str(script)]], self.project)

    def all_breakpoints(self):
        return {str(e.path): e.breakpoints() for e in self.editors() if e.path and e.breakpoints()}

    def toggle_breakpoint(self):
        if self.current():
            self.current().toggle_breakpoint(self.current().textCursor().blockNumber() + 1)

    def _breakpoints_changed(self):
        if self.session:
            self.session.set_breakpoints(self.all_breakpoints())

    def debug_or_continue(self):
        if self.session:
            self.debug_panel.send("continue")
            return
        script = self._script()
        if not script or self.console.is_running():
            return
        self.session = DebugSession(self.all_breakpoints())
        self.debug_panel.attach(self.session)
        self.session.running.connect(self.clear_debug_line)
        self.tools_dock.show()
        self.side_tabs.setCurrentWidget(self.debug_panel)
        self.console.run([self.session.command(self.python, script)], self.project,
                         env={"PYIDE_TOKEN": self.session.token})

    def show_debug_line(self, path, line):
        self.clear_debug_line()
        editor = self.open_file(path)
        if editor:
            editor.goto_line(line)
            editor.debug_line = line
            editor.refresh_highlights()

    def clear_debug_line(self):
        for editor in self.editors():
            editor.debug_line = None
            editor.refresh_highlights()

    def _running_changed(self, running):
        if running:
            self.show_output()  # whatever runs, the person can see its output
        elif self.session:
            self.session.close()
            self.session = None
            self.debug_panel.detach()
            self.clear_debug_line()

    def ensure_module(self, module, then):
        """Run `then` commands, first offering to download a missing tool."""
        if envs.has_module(self.python, module):
            self.console.run(then, self.project, on_done=lambda _: self.git_panel.refresh())
            return
        package = module.lower()
        if QMessageBox.question(
                self, "Download needed",
                f"{package} is needed for this and is not installed yet.\n\n"
                f"Download and install it now into:\n{self.python}?") == QMessageBox.Yes:
            self.console.run([[self.python, "-m", "pip", "install", package], *then], self.project)

    def test_all(self):
        self.save_all()
        self.ensure_module("pytest", [[self.python, "-m", "pytest", "-v", "--tb=short"]])

    def test_file(self):
        script = self._script()
        if script:
            self.ensure_module("pytest", [[self.python, "-m", "pytest", "-v", "--tb=short", str(script)]])

    def build(self):
        self.save_all()
        editor = self.current()
        entry = editor.path if editor and editor.path and editor.is_python() else ""
        dialog = build.BuildDialog(self.project, entry, self)
        dialog.help_requested.connect(lambda: self.show_help("build"))
        if not dialog.exec():
            return
        options = dialog.values()
        if options["kind"] == build.PACKAGE:
            pyproject = Path(self.project, "pyproject.toml")
            if not pyproject.exists() and not Path(self.project, "setup.py").exists():
                if QMessageBox.question(self, "Build", "No pyproject.toml found. Create a basic one?") \
                        != QMessageBox.Yes:
                    return
                pyproject.write_text(build.PYPROJECT.format(**options), encoding="utf-8")
        elif not Path(self.project, options["entry"]).is_file():
            QMessageBox.warning(self, "Build", "Choose an entry script.")
            return
        self.ensure_module(build.required_module(options["kind"]),
                           build.build_commands(self.python, **options))

    def packages(self):
        PackageDialog(self).exec()
        self.refresh_interpreter()
