# PyIDE: build guide

## What is in this folder

| Path | Purpose |
|---|---|
| `pyide/` | The IDE source code (Python, PySide6) |
| `tests/test_ide.py` | Automated tests |
| `packaging/` | Files used to build the Linux `.deb` installer |
| `requirements.txt` | Components the IDE needs (PySide6, jedi, ruff) |
| `pyproject.toml` | Python package definition (`pip install .`) |

## 1. Run from source (any OS)

Needs Python 3.10 or newer.

    python3 -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python -m pyide /path/to/your/project   # F1 opens the in-app help

On Linux, Qt may also need: `sudo apt install libxcb-cursor0`

## 2. Run the tests

    pip install pytest pytest-timeout
    python -m pytest -q                      # fast tests
    PYIDE_BUILD_TESTS=1 python -m pytest -q  # also runs real builds (slow, needs internet)

## 3. Build the Linux installer (.deb)

Build on Ubuntu, Debian or any system with `dpkg-deb`. No internet is needed to build.

    packaging/build_deb.sh 0.1.0

The result is `dist/pyide_0.1.0_all.deb`, one small file (about 18 KB).
To release a new version, change the number you pass to the script.

## 4. Install, use, uninstall

    sudo apt install ./pyide_0.1.0_all.deb
    pyide

Use `apt install`, not `dpkg -i`: apt downloads any missing system packages
for you. If you used `dpkg -i` and it complained about dependencies, run
`sudo apt -f install`.

Your own code runs in a per-user environment (`~/.local/share/pyide/default-env`, created
on first start; safe to delete). It is not the private `/opt/pyide` one used by the IDE itself.

Requirements: Ubuntu 22.04 or newer, or Debian 12 or newer (Python 3.10+), and an internet connection during install.

What the installer checks and downloads:

1. **System packages** (apt, before install): python3, python3-venv, git, and
   the Qt display libraries. Anything missing is downloaded and installed.
2. **PyIDE's own components** (during install): it creates a private
   environment in `/opt/pyide/venv` and downloads PySide6, jedi and ruff into it.
   Components that are already present are not downloaded again.
3. If the download fails (no internet), install stops with a message. Fix the
   connection and run `sudo dpkg --configure pyide` to retry.

To repair a broken install: `sudo dpkg-reconfigure pyide`.

Uninstall:

    sudo apt remove pyide

This removes only PyIDE's files (`/opt/pyide`, `/usr/bin/pyide`, the menu entry).
Python, git and the other system packages stay on the computer, and your own
pip packages are not touched. (Do not run `apt autoremove` if you want to
be sure nothing else is cleaned up; apt may offer to remove libraries that only
PyIDE needed, never Python itself.)

## 5. How the installer works (for changing it)

- `packaging/control`: package name, version, and the apt dependency list.
- `packaging/postinst`: runs after files are copied; creates the private
  environment and downloads components with pip.
- `packaging/postrm`: on uninstall, deletes `/opt/pyide` only.
- `packaging/pyide.sh`: becomes `/usr/bin/pyide`; starts the IDE with its private Python.
- `packaging/pyide.desktop`: application menu entry.
- `packaging/build_deb.sh`: assembles the above into the `.deb`.

Apt packages are declared as dependencies instead of being installed by
`postinst`, because apt cannot be started from inside another apt or dpkg run.

## 6. Other installers built from inside the IDE

The IDE's own Build menu builds installers for *your* projects (Windows
`.exe` via Inno Setup, Linux `.deb`, macOS `.pkg`). See README.md.

## 7. Windows and macOS builds with GitHub Actions

PyInstaller cannot build for another operating system, so GitHub builds each one on its own
machines. Nothing here needs a Windows PC or a Mac.

- `.github/workflows/build.yml` builds PyIDE itself: tests, then the Linux `.deb`, the Windows
  `-setup.exe` and the macOS `.pkg`. Pushing a tag such as `v0.2.1` also publishes a release.
- `packaging/pyide.spec` is the PyInstaller recipe those builds use.
- `templates/build-my-program.yml` is the same idea for a program you write with PyIDE:
  copy it into that program's repository as `.github/workflows/build.yml` and edit three lines.

The step-by-step guide to creating your first GitHub repository is "Your first GitHub
repository, step by step" (a separate document delivered with this project).
Not yet run on GitHub's Windows and macOS machines: expect to fix small things on the first run.

## 8. Windows installer (like the Linux .deb)

`packaging/windows/build_windows_installer.sh` builds `dist/PyIDE-<version>-setup.exe`
(about 175 KB) on Linux or macOS with NSIS (`sudo apt install nsis`). No internet is needed to build.

What the installer does when a user runs it (no administrator rights needed):

1. Installs for the current user into `%LOCALAPPDATA%\Programs\PyIDE`.
2. Checks the computer. If 64-bit Python 3.10 to 3.13 is missing, it downloads the official
   installer from python.org (its signature is checked first) and installs it for that user.
3. Creates a private environment and downloads PySide6, jedi and ruff into it.
4. Adds Start menu and desktop shortcuts, and a folder `Documents\PyIDE Projects` with a first example.
5. Writes a log to `%LOCALAPPDATA%\Programs\PyIDE\install.log`. Running the installer again repairs or updates.

Uninstall (Settings > Apps, or the uninstaller in the install folder) removes only PyIDE's own
folder, shortcuts and registry entry. It never removes Python, your `PyIDE Projects`, or the
workspace environment in `%LOCALAPPDATA%\pyide`. Silent install/uninstall: `setup.exe /S`.

The files: `packaging/windows/pyide.nsi` (installer), `setup.ps1` (the checking and downloading),
`hello.py` (first example). The GitHub workflow builds it and then really installs and
uninstalls it on a Windows machine (`windows-test` job).
Not yet run on real Windows when this was written: see the first workflow run.
