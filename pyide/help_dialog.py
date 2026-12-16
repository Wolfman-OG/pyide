"""The in-app Help window."""
from PySide6.QtWidgets import QDialog, QHBoxLayout, QListWidget, QTextBrowser

SECTIONS = [
    ("start", "Quick start"),
    ("files", "Files and projects"),
    ("run", "Running code and seeing output"),
    ("test", "Testing with pytest"),
    ("debug", "Debugging"),
    ("env", "Where your code runs, and packages"),
    ("git", "Git"),
    ("build", "Creating a package or installer"),
    ("themes", "Light and dark mode"),
    ("keys", "Keyboard shortcuts"),
    ("trouble", "Troubleshooting"),
]

HTML = """
<h1>PyIDE help</h1>
<p>PyIDE lets you write Python code, run it, test it, debug it and, when you are
ready to share it, turn it into a program or installer.
<b>You do not need to build anything to run or test your code</b> - building is only for the end.</p>

<h2><a name="start"></a>Quick start</h2>
<ol>
<li><b>Create a file:</b> File &gt; New file (Ctrl+N). Type a name such as <code>hello.py</code>.</li>
<li><b>Type your code.</b> It is coloured automatically. A wavy underline marks a
problem; hover over it to read what is wrong.</li>
<li><b>Save:</b> Ctrl+S (running also saves for you).</li>
<li><b>Run:</b> press <b>F5</b> or click <b>Run</b> in the toolbar. The output appears in the
<b>Console</b> panel at the bottom.</li>
<li>If your program asks for typing (<code>input()</code>), type in the box under the console and press Enter.
Press <b>Stop</b> (Shift+F5) to end a program.</li>
</ol>

<h2><a name="files"></a>Files and projects</h2>
<p>A <b>project</b> is simply a folder. PyIDE shows it in the <b>Files</b> panel on the left.
Use File &gt; Open folder to switch projects.</p>
<ul>
<li><b>New file / New folder:</b> File &gt; New file, or right-click in the Files panel.</li>
<li><b>Open a file:</b> double-click it in the Files panel.</li>
<li>A star (*) on a tab means unsaved changes.</li>
<li>Files are only created inside the project folder.</li>
</ul>

<h2><a name="run"></a>Running code and seeing output</h2>
<p>Click <b>Run</b> (F5). PyIDE saves the file, starts it with your project's Python, and shows
everything the program prints in the <b>Console</b>. The Console always comes to the front
when something runs. If you closed it, use the View menu to bring it back.</p>
<ul>
<li>When there is an error, <b>double-click the line</b> that mentions your file (for example
<code>File "hello.py", line 3</code>) to jump to that line.</li>
<li>The <b>Problems</b> tab lists warnings found while you type (spelling of names, unused
imports and similar). Double-click one to go to it.</li>
<li><b>Ctrl+Space</b> shows suggestions for what you are typing. They also appear after a dot.</li>
</ul>

<h2><a name="test"></a>Testing with pytest</h2>
<p>Write test functions whose names start with <code>test_</code>, in files whose names start with
<code>test_</code>:</p>
<pre>def test_add():
    assert 1 + 1 == 2</pre>
<p>Use <b>Test &gt; Test all</b> (Ctrl+Shift+T) or <b>Test this file</b> (Ctrl+T). Results appear in the Console.
The first time, PyIDE asks to download pytest.</p>

<h2><a name="debug"></a>Debugging</h2>
<ol>
<li>Click in the grey margin left of a line number to set a <b>breakpoint</b> (a red dot). Click again to remove it.</li>
<li>Press <b>F6</b> (Debug). The program runs and pauses on that line, which is highlighted.</li>
<li>The <b>Tools</b> panel on the right (Debugger tab) shows the variables. Type an expression in its
box and press Enter to see its value.</li>
<li><b>F10</b> runs one line, <b>F11</b> steps into a function, <b>Shift+F11</b> steps out, <b>F6</b> continues.</li>
</ol>
<p>If your program crashes while debugging, it pauses at the failing line so you can look around.</p>

<h2><a name="env"></a>Where your code runs, and packages</h2>
<p>Your code runs with a Python <b>environment</b>:</p>
<ul>
<li>If the project has a <code>.venv</code> (or <code>venv</code>, <code>env</code>) folder, that is used.</li>
<li>Otherwise PyIDE uses its own workspace environment in your user folder. It is created
automatically the first time. It is separate from the computer's Python, so nothing you install can
break the system.</li>
</ul>
<p>The current Python is shown at the bottom right of the window.</p>
<p><b>Tools &gt; Packages</b> lets you install libraries (for example <code>requests</code>), remove them,
create a <code>.venv</code> for the project, and save/install a <code>requirements.txt</code> list.
If a run says <code>No module named 'xyz'</code>, install <code>xyz</code> there.</p>

<h2><a name="git"></a>Git</h2>
<p>The <b>Git</b> tab (right side) shows changed files. Select a file to see its changes,
<b>Stage</b> the files you want to save, type a message and press <b>Commit</b>.
<b>Init</b> starts a new repository. Pull and Push need your Git login to be set up already.</p>

<h2><a name="build"></a>Creating a package or installer</h2>
<p><b>Only do this when your program is finished and you want to give it to other people.</b>
While you are working, use Run (F5).</p>
<p>Open <b>Build &gt; Build</b> (Ctrl+B). First choose <b>what to build</b>:</p>
<table cellpadding="4">
<tr><td valign="top"><b>Standalone executable</b></td>
<td>One program file that runs on another computer <i>without installing Python</i>.
Made with PyInstaller. Result: <code>dist/NAME</code> (<code>NAME.exe</code> on Windows) in your project folder.
Best for: sending someone a single program.</td></tr>
<tr><td valign="top"><b>Python package</b></td>
<td>A <code>.whl</code> and <code>.tar.gz</code> that other Python users install with <code>pip install</code>.
Uses a <code>pyproject.toml</code> file (PyIDE offers to create a basic one). Result: <code>dist/*.whl</code>.
Best for: libraries and tools for Python users, or uploading to PyPI.</td></tr>
<tr><td valign="top"><b>Installer</b></td>
<td>A normal installer for the computer type you are on: <code>.deb</code> on Ubuntu/Debian,
<code>-setup.exe</code> on Windows (needs <a href="https://jrsoftware.org/isinfo.php">Inno Setup 6</a> installed),
<code>.pkg</code> on macOS. Result: <code>dist/installer/</code>.
Best for: giving ordinary users something to double-click and install.</td></tr>
</table>
<p>Then fill in the options:</p>
<table cellpadding="4">
<tr><td valign="top"><b>Entry script</b></td><td>The file that <i>starts</i> your program - the one you press Run on.
Usually <code>main.py</code>. Other files it imports are included automatically.</td></tr>
<tr><td valign="top"><b>Name</b></td><td>The name of the finished program. Letters, digits and dashes.</td></tr>
<tr><td valign="top"><b>Version</b></td><td>Numbers separated by dots, such as <code>1.0.0</code>. Raise it each release. It appears in
the installer's file name.</td></tr>
<tr><td valign="top"><b>Single file</b></td><td>On: everything is packed into one file (starts a little slower).
Off: a folder with the program and its files (starts faster). Installers always use the folder form.</td></tr>
<tr><td valign="top"><b>GUI app (no console window)</b></td><td>Tick this for programs with windows (Tkinter, PySide...) so no black
text window opens behind them. Leave it off for programs that print text or use <code>input()</code>.</td></tr>
</table>
<h3>Steps</h3>
<ol>
<li>Finish and test your program with Run.</li>
<li>Open the entry script, then Build &gt; Build, choose the type and options, press OK.</li>
<li>If PyInstaller or build is missing, PyIDE asks to download it into your environment.</li>
<li>Watch the Console. When it ends with <code>[exit code 0]</code> it worked. Find the result in the
<code>dist</code> folder inside your project.</li>
<li>Try the result on a computer that does not have your project (ideally without Python).</li>
</ol>
<p><b>Important:</b> a package built on Linux runs on Linux only. To make a Windows program, build on
Windows; for macOS, build on a Mac.</p>
<p>Files created: <code>build/</code> (scratch, safe to delete), <code>dist/</code> (your results) and
<code>NAME.spec</code> (PyInstaller settings).</p>

<h2><a name="themes"></a>Light and dark mode</h2>
<p>Use <b>View &gt; Theme</b> and choose Light or Dark, or click <b>Theme</b> in the toolbar to switch.
PyIDE remembers your choice.</p>

<h2><a name="keys"></a>Keyboard shortcuts</h2>
<table cellpadding="3">
<tr><td><b>Ctrl+N</b></td><td>New file</td></tr>
<tr><td><b>Ctrl+S</b></td><td>Save</td></tr>
<tr><td><b>F5</b></td><td>Run</td></tr>
<tr><td><b>Shift+F5</b></td><td>Stop</td></tr>
<tr><td><b>F6</b></td><td>Debug / continue</td></tr>
<tr><td><b>F9</b></td><td>Breakpoint on current line</td></tr>
<tr><td><b>F10 / F11 / Shift+F11</b></td><td>Step over / into / out</td></tr>
<tr><td><b>Ctrl+Shift+T / Ctrl+T</b></td><td>Test all / test this file</td></tr>
<tr><td><b>Ctrl+B</b></td><td>Build</td></tr>
<tr><td><b>Ctrl+Space</b></td><td>Suggestions</td></tr>
<tr><td><b>Ctrl+F</b></td><td>Find</td></tr>
<tr><td><b>F1</b></td><td>This help</td></tr>
</table>

<h2><a name="trouble"></a>Troubleshooting</h2>
<ul>
<li><b>Nothing happens on Run:</b> open a <code>.py</code> file first (File &gt; New file). Check the Console panel (View menu).</li>
<li><b>"No module named ...":</b> Tools &gt; Packages, type the name, Install.</li>
<li><b>Build fails:</b> read the last lines in the Console. Most often a library your program uses is not installed in the environment, or the entry script is wrong.</li>
<li><b>Antivirus warns about a built .exe:</b> this is common for PyInstaller programs; it is a false alarm you can report to the antivirus vendor.</li>
<li><b>Installer is large:</b> it includes Python itself so users need nothing else.</li>
</ul>
"""


class HelpDialog(QDialog):
    def __init__(self, parent=None, anchor=None):
        super().__init__(parent)
        self.setWindowTitle("PyIDE help")
        self.resize(980, 720)
        self.contents = QListWidget()
        self.contents.setMaximumWidth(260)
        for _, title in SECTIONS:
            self.contents.addItem(title)
        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        self.browser.setHtml(HTML)
        self.contents.currentRowChanged.connect(
            lambda row: self.browser.scrollToAnchor(SECTIONS[row][0]) if row >= 0 else None)
        layout = QHBoxLayout(self)
        layout.addWidget(self.contents)
        layout.addWidget(self.browser, 1)
        if anchor:
            self.show_section(anchor)

    def show_section(self, anchor):
        for row, (name, _) in enumerate(SECTIONS):
            if name == anchor:
                self.contents.setCurrentRow(row)
                self.browser.scrollToAnchor(anchor)
