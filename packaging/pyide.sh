#!/bin/sh
export PYTHONPATH="/opt/pyide/app${PYTHONPATH:+:$PYTHONPATH}"
exec /opt/pyide/venv/bin/python -m pyide "$@"
