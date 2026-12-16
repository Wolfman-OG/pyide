"""Turn a PyInstaller folder build into a native installer. Standard library only.

Usage: installer.py NAME VERSION   (run from the project folder, after PyInstaller)
"""
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


DESKTOP = """[Desktop Entry]
Type=Application
Name={title}
Comment=Run, debug, test and build Python applications
Exec=/usr/bin/{package} %F
Terminal=false
Categories=Development;IDE;
"""


def linux_deb(name, version, dist, out):
    if not shutil.which("dpkg-deb"):
        sys.exit("dpkg-deb not found. .deb installers need a Debian-based system.")
    package = name.lower().replace("_", "-")
    arch = subprocess.check_output(["dpkg", "--print-architecture"], text=True).strip()
    target = out / f"{package}_{version}_{arch}.deb"
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp, "root")
        shutil.copytree(dist / name, root / "opt" / package, symlinks=True)
        (root / "usr/bin").mkdir(parents=True)
        os.symlink(f"/opt/{package}/{name}", root / "usr/bin" / package)
        (root / "usr/share/applications").mkdir(parents=True)
        (root / "usr/share/applications" / f"{package}.desktop").write_text(
            DESKTOP.format(title=os.environ.get("INSTALLER_TITLE", name), package=package))
        (root / "DEBIAN").mkdir()
        (root / "DEBIAN/control").write_text(
            f"Package: {package}\nVersion: {version}\nArchitecture: {arch}\n"
            f"Maintainer: unknown <unknown@example.com>\n"
            f"Depends: {os.environ.get('INSTALLER_DEPENDS', 'libc6')}\n"
            f"Description: {name}\n")
        for folder in [root, *root.rglob("*")]:
            if folder.is_dir() and not folder.is_symlink():
                folder.chmod(0o755)
        subprocess.check_call(["dpkg-deb", "--root-owner-group", "--build", str(root), str(target)])
    return target


def windows_setup(name, version, dist, out):
    compiler = shutil.which("iscc")
    for variable in ("ProgramFiles(x86)", "ProgramFiles"):
        candidate = Path(os.environ.get(variable, ""), "Inno Setup 6", "ISCC.exe")
        if not compiler and candidate.is_file():
            compiler = str(candidate)
    if not compiler:
        sys.exit("Inno Setup 6 not found. Install it from https://jrsoftware.org/isinfo.php")
    script = out / f"{name}.iss"
    script.write_text(f"""[Setup]
AppName={name}
AppVersion={version}
DefaultDirName={{autopf}}\\{name}
DefaultGroupName={name}
OutputDir={out.resolve()}
OutputBaseFilename={name}-{version}-setup
Compression=lzma2
SolidCompression=yes

[Files]
Source: "{(dist / name).resolve()}\\*"; DestDir: "{{app}}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{{group}}\\{name}"; Filename: "{{app}}\\{name}.exe"
""", encoding="utf-8-sig")
    subprocess.check_call([compiler, str(script)])
    return out / f"{name}-{version}-setup.exe"


def mac_pkg(name, version, dist, out):
    target = out / f"{name}-{version}.pkg"
    app = dist / f"{name}.app"
    source = (["--component", str(app), "--install-location", "/Applications"] if app.exists()
              else ["--root", str(dist / name), "--install-location", f"/usr/local/{name}"])
    subprocess.check_call(["pkgbuild", *source, "--identifier", f"local.{name}",
                           "--version", version, str(target)])
    return target


def main():
    name, version = sys.argv[1], sys.argv[2]
    dist, out = Path("dist"), Path("dist", "installer")
    out.mkdir(parents=True, exist_ok=True)
    builder = {"Linux": linux_deb, "Windows": windows_setup, "Darwin": mac_pkg}[platform.system()]
    print("Installer created:", builder(name, version, dist, out))


if __name__ == "__main__":
    main()
