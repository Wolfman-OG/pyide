import os
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from .main_window import MainWindow


def _log_when_windowless():
    """pythonw.exe has no console: keep error messages in a log file instead."""
    if sys.stdout is None or sys.stderr is None:
        folder = Path(os.environ.get("LOCALAPPDATA") or Path.home(), "pyide")
        folder.mkdir(parents=True, exist_ok=True)
        stream = open(folder / "pyide.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
        sys.stdout = sys.stdout or stream
        sys.stderr = sys.stderr or stream


def main():
    _log_when_windowless()
    app = QApplication(sys.argv)
    app.setApplicationName("PyIDE")
    window = MainWindow(sys.argv[1] if len(sys.argv) > 1 else None)
    window.show()
    QTimer.singleShot(400, window.show_first_run_help)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
