"""生成 assets/icon.png、assets/icon.ico（多尺寸）、assets/icon.icns（macOS）."""
from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtWidgets import QApplication

from src.ui.icons import render_app_pixmap

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"


def _pixmap_to_png_bytes(size: int) -> bytes:
    pm = render_app_pixmap(size)
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    pm.save(buf, "PNG")
    return bytes(buf.data())


def write_ico(path: Path, sizes: tuple[int, ...] = (16, 24, 32, 48, 64, 128, 256)) -> None:
    """用 PNG-in-ICO 标准格式写入高清多分辨率 Windows .ico 文件."""
    images = [(sz, _pixmap_to_png_bytes(sz)) for sz in sizes]
    header = struct.pack("<HHH", 0, 1, len(images))
    entries = bytearray()
    offset = 6 + 16 * len(images)
    blobs = bytearray()
    for sz, data in images:
        w = 0 if sz >= 256 else sz
        h = 0 if sz >= 256 else sz
        entries.extend(struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
        blobs.extend(data)
    path.write_bytes(header + bytes(entries) + bytes(blobs))


def write_icns(path: Path) -> None:
    """写入标准 macOS .icns 文件（内嵌 128/256/512 PNG 块）."""
    blocks = bytearray()
    for ostype, sz in ((b"ic07", 128), (b"ic08", 256), (b"ic09", 512)):
        data = _pixmap_to_png_bytes(sz)
        blocks.extend(ostype)
        blocks.extend(struct.pack(">I", len(data) + 8))
        blocks.extend(data)
    total_len = len(blocks) + 8
    path.write_bytes(b"icns" + struct.pack(">I", total_len) + bytes(blocks))


def main() -> int:
    _app = QApplication(sys.argv)
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "icon.png").write_bytes(_pixmap_to_png_bytes(512))
    write_ico(ASSETS / "icon.ico")
    write_icns(ASSETS / "icon.icns")
    print("Generated icons in", ASSETS)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
