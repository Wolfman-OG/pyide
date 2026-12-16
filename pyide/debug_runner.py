"""Runs inside the project interpreter. Standard library only.

Usage: debug_runner.py PORT SCRIPT [args...]   (token in PYIDE_TOKEN)
Talks to the IDE with one JSON object per line over a localhost socket.
"""
import bdb
import json
import os
import queue
import reprlib
import socket
import sys
import threading
import traceback


class Debugger(bdb.Bdb):
    def __init__(self, sock):
        super().__init__(skip=None)
        self.sock = sock
        self.commands = queue.Queue()
        self.started = False
        self.short = reprlib.Repr()
        self.short.maxstring = self.short.maxother = 200
        threading.Thread(target=self._read, daemon=True).start()

    def send(self, **message):
        self.sock.sendall((json.dumps(message) + "\n").encode())

    def _read(self):
        for line in self.sock.makefile(encoding="utf-8"):
            message = json.loads(line)
            if message["cmd"] == "breakpoints":
                self.load_breakpoints(message["breakpoints"])
            else:
                self.commands.put(message)
        self.commands.put({"cmd": "quit"})

    def load_breakpoints(self, breakpoints):
        self.clear_all_breaks()
        for path, lines in breakpoints.items():
            for line in lines:
                self.set_break(path, line)

    def set_continue(self):
        # bdb normally stops tracing when there are no breakpoints, which would
        # ignore any added later. Keep tracing.
        self._set_stopinfo(self.botframe, None, -1)

    def user_line(self, frame):
        if frame.f_code.co_filename.startswith("<"):
            return
        if not self.started:
            self.started = True
            if not self.break_here(frame):
                self.set_continue()
                return
        self.interact(frame)

    def interact(self, frame, error=None):
        frames = []
        current = frame
        while current and current is not self.botframe:
            if not current.f_code.co_filename.startswith("<"):
                frames.append(current)
            current = current.f_back

        def variables(f):
            out = {}
            for name, value in list(f.f_locals.items()):
                if not name.startswith("__"):
                    try:
                        out[name] = self.short.repr(value)
                    except Exception as exc:
                        out[name] = f"<repr failed: {exc!r}>"
            return out

        self.send(event="paused", error=error, stack=[
            {"file": os.path.abspath(f.f_code.co_filename), "line": f.f_lineno,
             "function": f.f_code.co_name, "locals": variables(f)} for f in frames])
        while True:
            message = self.commands.get()
            command = message["cmd"]
            if command == "eval":
                target = frames[message.get("frame", 0)]
                try:
                    result = self.short.repr(eval(message["expr"], target.f_globals, target.f_locals))
                except Exception as exc:
                    result = f"{type(exc).__name__}: {exc}"
                self.send(event="eval", expr=message["expr"], result=result)
                continue
            if command == "step":
                self.set_step()
            elif command == "next":
                self.set_next(frame)
            elif command == "return":
                self.set_return(frame)
            elif command == "continue":
                self.set_continue()
            else:
                self.set_quit()
            self.send(event="running")
            return


def main():
    port, script = int(sys.argv[1]), os.path.abspath(sys.argv[2])
    sock = socket.create_connection(("127.0.0.1", port))
    debugger = Debugger(sock)
    debugger.send(event="hello", token=os.environ.pop("PYIDE_TOKEN", ""))
    first = debugger.commands.get()
    debugger.load_breakpoints(first.get("breakpoints", {}))

    sys.argv = [script] + sys.argv[3:]
    sys.path[0] = os.path.dirname(script)
    namespace = {"__name__": "__main__", "__file__": script, "__builtins__": __builtins__}
    with open(script, "rb") as handle:
        source = handle.read()
    try:
        debugger.run(compile(source, script, "exec"), namespace)
    except SystemExit:
        raise
    except BaseException as exc:
        traceback.print_exc()
        tb = exc.__traceback__
        while tb and tb.tb_next:
            tb = tb.tb_next
        if tb and not isinstance(exc, SyntaxError):
            # Post-mortem: inspect the failing frame; any resume command exits.
            debugger.botframe = None
            debugger.interact(tb.tb_frame, error=f"{type(exc).__name__}: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
