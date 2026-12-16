"""Small helpers so helper programs do not flash console windows on Windows."""
import os
import sys

NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW


def run_kwargs():
    """Extra keyword arguments for subprocess.run / Popen."""
    return {"creationflags": NO_WINDOW} if os.name == "nt" else {}


def hide_console(process):
    """Stop a QProcess from opening a console window (Windows only)."""
    if sys.platform != "win32":
        return

    def modify(arguments):
        try:
            arguments.flags |= NO_WINDOW
        except (AttributeError, TypeError):
            pass

    try:
        process.setCreateProcessArgumentsModifier(modify)
    except (AttributeError, TypeError):
        pass
