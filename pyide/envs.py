"""Find (or create) the Python interpreter used to run a project's code."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import procutil


def venv_python(venv_dir):
    sub = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
    return Path(venv_dir, *sub)


def default_env_dir():
    """Per-user environment for projects without their own .venv (writable, so
    packages can be installed without admin rights)."""
    override = os.environ.get("PYIDE_DEFAULT_ENV")
    if override:
        return Path(override)
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "pyide" / "default-env"


def _console_python(path):
    """pythonw.exe has no output streams; use the python.exe beside it."""
    if os.name == "nt" and str(path).lower().endswith("pythonw.exe"):
        candidate = Path(path).with_name("python.exe")
        if candidate.exists():
            return str(candidate)
    return str(path)


def base_python():
    """The computer's own Python (never the IDE's private environment)."""
    if getattr(sys, "frozen", False):
        for name in (("python", "py") if os.name == "nt" else ("python3", "python")):
            found = shutil.which(name)
            if found and "WindowsApps" not in found:  # skip the Microsoft Store stub
                return found
        return "python"
    return _console_python(getattr(sys, "_base_executable", sys.executable))


def ensure_default_env():
    """Create the per-user environment once. Returns its python, or None."""
    python = venv_python(default_env_dir())
    if python.exists():
        return str(python)
    try:
        subprocess.run([base_python(), "-m", "venv", str(default_env_dir())],
                       check=True, capture_output=True, timeout=180, **procutil.run_kwargs())
    except (OSError, subprocess.SubprocessError):
        shutil.rmtree(default_env_dir(), ignore_errors=True)
        return None
    return str(python) if python.exists() else None


def find_interpreter(project, create=False):
    for name in (".venv", "venv", "env"):
        candidate = venv_python(Path(project, name))
        if candidate.exists():
            return str(candidate)
    python = venv_python(default_env_dir())
    if python.exists():
        return str(python)
    if create:
        made = ensure_default_env()
        if made:
            return made
    return base_python()


def has_module(python, module):
    code = "import importlib.util,sys;sys.exit(0 if importlib.util.find_spec(sys.argv[1]) else 1)"
    # Run from the interpreter's own folder so a project directory such as
    # ./build cannot shadow the real module.
    return subprocess.run([python, "-c", code, module], check=False,
                          cwd=os.path.dirname(python) or None,
                          **procutil.run_kwargs()).returncode == 0
