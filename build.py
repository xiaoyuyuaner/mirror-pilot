from __future__ import annotations

import argparse
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST_DIR = ROOT / "dist"

# 剔除未使用的 PySide6 大体积子模块，显著缩小各平台打包体积
EXCLUDED_MODULES = [
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuickWidgets",
    "PySide6.QtSql",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtNetwork",
    "PySide6.QtPrintSupport",
    "PySide6.QtSvg",
    "PySide6.QtSvgWidgets",
    "PySide6.QtTest",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.Qt3DCore",
    "tkinter",
    "unittest",
    "pytest",
]


def _platform_tag() -> str:
    sys_name = platform.system().lower()
    machine = platform.machine().lower()
    if sys_name == "windows":
        return "win64"
    if sys_name == "darwin":
        arch = "arm64" if machine in ("arm64", "aarch64") else "x86_64"
        return f"macos-{arch}"
    arch = "arm64" if machine in ("arm64", "aarch64") else "x86_64"
    return f"linux-{arch}"


def build(mode: str = "onedir", make_archive: bool = True) -> Path:
    sys_name = platform.system().lower()
    tag = _platform_tag()

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        "MirrorPilot",
        f"--{mode}",
        "--collect-submodules",
        "src",
    ]
    if sys_name == "darwin":
        cmd.extend(["--osx-bundle-identifier", "io.github.mirrorpilot.app"])
        icns = ROOT / "assets" / "icon.icns"
        if icns.exists():
            cmd.extend(["--icon", str(icns)])
    elif sys_name == "windows":
        ico = ROOT / "assets" / "icon.ico"
        if ico.exists():
            cmd.extend(["--icon", str(ico)])
    else:
        png = ROOT / "assets" / "icon.png"
        if png.exists():
            cmd.extend(["--icon", str(png)])

    for mod in EXCLUDED_MODULES:
        cmd.extend(["--exclude-module", mod])
    cmd.append(str(ROOT / "main.py"))

    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)

    if sys_name == "darwin":
        app_bundle = DIST_DIR / "MirrorPilot.app"
        if make_archive and app_bundle.exists():
            zip_path = DIST_DIR / f"MirrorPilot-{tag}.zip"
            if zip_path.exists():
                zip_path.unlink()
            # macOS 使用 ditto 保留 .app 符号链接与可执行权限
            subprocess.run(
                ["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(app_bundle), str(zip_path)],
                check=True,
            )
            print(f"Created macOS bundle archive: {zip_path} ({zip_path.stat().st_size / 1048576:.1f} MB)")
            return zip_path
        return app_bundle

    if sys_name == "linux":
        out_dir = DIST_DIR / "MirrorPilot"
        if mode == "onedir" and make_archive:
            tar_base = DIST_DIR / f"MirrorPilot-{tag}"
            tar_path = Path(shutil.make_archive(str(tar_base), "gztar", root_dir=DIST_DIR, base_dir="MirrorPilot"))
            print(f"Created Linux archive: {tar_path} ({tar_path.stat().st_size / 1048576:.1f} MB)")
            return tar_path
        return out_dir if mode == "onedir" else (DIST_DIR / "MirrorPilot")

    # Windows
    if mode == "onedir":
        out_dir = DIST_DIR / "MirrorPilot"
        if make_archive:
            zip_base = DIST_DIR / f"MirrorPilot-{tag}-portable"
            zip_path = Path(shutil.make_archive(str(zip_base), "zip", root_dir=DIST_DIR, base_dir="MirrorPilot"))
            print(f"Created portable zip: {zip_path} ({zip_path.stat().st_size / 1048576:.1f} MB)")
            return zip_path
        return out_dir

    exe_path = DIST_DIR / "MirrorPilot.exe"
    renamed = DIST_DIR / f"MirrorPilot-{tag}-single.exe"
    if exe_path.exists():
        shutil.copy2(exe_path, renamed)
        print(f"Created single exe: {renamed} ({renamed.stat().st_size / 1048576:.1f} MB)")
        return renamed
    return exe_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build MirrorPilot standalone packages for Windows/macOS/Linux")
    parser.add_argument("--mode", choices=["onedir", "onefile", "both"], default="onedir")
    parser.add_argument("--no-archive", action="store_true")
    args = parser.parse_args()

    if args.mode in ("onedir", "both"):
        build("onedir", make_archive=not args.no_archive)
    if args.mode in ("onefile", "both"):
        build("onefile", make_archive=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
