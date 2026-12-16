# PyIDE

A small desktop IDE (PySide6) to run, debug, test and build Python applications.

## Start (see BUILD.md for the Linux installer)

    python -m venv .venv
    .venv\Scripts\activate          (Windows)
    source .venv/bin/activate       (Linux, macOS)
    pip install .
    pyide path/to/your/project

Needs Python 3.10+. On some Linux systems Qt also needs `sudo apt install libxcb-cursor0`.

## Keys

| Action | Key |
|---|---|
| New file | Ctrl+N |
| Run current file | F5 |
| Stop | Shift+F5 |
| Debug / continue | F6 |
| Breakpoint (or click the margin) | F9 |
| Step over / into / out | F10 / F11 / Shift+F11 |
| Test all / this file | Ctrl+Shift+T / Ctrl+T |
| Build | Ctrl+B |
| Packages and virtual environment | Ctrl+Shift+P |
| Completion | Ctrl+Space (also after a dot) |
| Help | F1 |

Light and dark mode: View > Theme, or the Theme button on the toolbar.
Help (F1) explains running code and creating packages step by step.

On macOS, Ctrl is Cmd.

## Project interpreter

Your code runs with `.venv`, `venv` or `env` inside the project if present, otherwise with a
per-user workspace environment (created automatically, writable, separate from the system
Python). Create a project `.venv` from Tools > Packages. pytest, PyInstaller and build are
installed into that environment when first needed (you are asked first).

## Building

| Type | Output | Needs |
|---|---|---|
| Executable | `dist/` | PyInstaller |
| Package | `dist/*.whl`, `*.tar.gz` | build |
| Installer, Windows | `dist/installer/*-setup.exe` | Inno Setup 6 |
| Installer, Linux | `dist/installer/*.deb` | dpkg-deb (Debian, Ubuntu) |
| Installer, macOS | `dist/installer/*.pkg` | pkgbuild (included with macOS) |

PyInstaller cannot cross-compile: build each operating system's output on that system.

## Limits of this version

- The debugger follows the main thread only, and runs the current file without arguments.
- Run has no command-line arguments setting.
- Stop ends the main process; child processes it started may keep running.
- Find has no replace. Pull is fast-forward only, and Git credentials must already be set up.

## Tests

    pip install pytest
    python -m pytest
    PYIDE_BUILD_TESTS=1 python -m pytest     (also runs the real builds)
