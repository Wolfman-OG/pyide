#!/bin/sh
# Builds dist/PyIDE-<version>-setup.exe. Runs on Linux or macOS; needs NSIS:
#   Ubuntu/Debian: sudo apt install nsis      macOS: brew install makensis
# No internet is needed to build. (The installer itself downloads things when it runs.)
set -e
cd "$(dirname "$0")/../.."
VERSION="${1:-$(python3 -c 'import pyide; print(pyide.__version__)')}"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$STAGE/app" dist
cp -r pyide "$STAGE/app/"
find "$STAGE" -name __pycache__ -prune -exec rm -rf {} +
cp requirements.txt "$STAGE/requirements.txt"
cp packaging/windows/setup.ps1 packaging/windows/hello.py "$STAGE/"
makensis -V2 -DVERSION="$VERSION" -DSTAGE="$STAGE" -DOUTFILE="$(pwd)/dist/PyIDE-$VERSION-setup.exe" \
    packaging/windows/pyide.nsi
echo "Built dist/PyIDE-$VERSION-setup.exe"
