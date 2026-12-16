# PyInstaller recipe for PyIDE itself (Windows, macOS and Linux).
# Run from the project folder:  python -m PyInstaller --noconfirm packaging/pyide.spec
import sys
from pathlib import Path

import ruff.__main__ as ruff_main
from PyInstaller.utils.hooks import collect_all

root = Path(SPECPATH).parent
datas = [(str(root / "pyide" / "debug_runner.py"), "pyide"),
         (str(root / "pyide" / "installer.py"), "pyide")]
binaries = [(ruff_main.find_ruff_bin(), ".")]
hiddenimports = []
for package in ("jedi", "parso"):
    extra_datas, extra_binaries, extra_imports = collect_all(package)
    datas += extra_datas
    binaries += extra_binaries
    hiddenimports += extra_imports

a = Analysis(
    [str(root / "packaging" / "pyide_entry.py")],
    pathex=[str(root)],
    datas=datas,
    binaries=binaries,
    hiddenimports=hiddenimports,
    excludes=["PySide6.QtWebEngineCore", "PySide6.QtQml", "PySide6.Qt3DCore"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="PyIDE", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="PyIDE")
if sys.platform == "darwin":
    app = BUNDLE(coll, name="PyIDE.app", bundle_identifier="local.pyide")
