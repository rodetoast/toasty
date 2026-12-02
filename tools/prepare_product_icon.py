"""Convert the approved PNG without redrawing; uses the app's Qt runtime."""
import argparse
import hashlib
from pathlib import Path
import shutil
import struct

from PyQt6.QtCore import QBuffer, QIODevice, Qt
from PyQt6.QtGui import QImage

ROOT = Path(__file__).resolve().parents[1]
SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def prepare(source):
    reference = ROOT / 'docs/design-references/product-identity-20261202'
    output = ROOT / 'assets/product'
    reference.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    original = reference / 'approved-icon.png'
    if original.exists() and original.read_bytes() != source.read_bytes():
        raise ValueError('Approved original already exists with different bytes')
    shutil.copyfile(source, original)
    image = QImage(str(original))
    if image.isNull() or image.width() != image.height() or not image.hasAlphaChannel():
        raise ValueError('Expected square transparent PNG')
    payloads = []
    for size in SIZES:
        scaled = image.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        if not scaled.save(buffer, 'PNG'):
            raise RuntimeError('PNG encoding failed')
        payloads.append(bytes(buffer.data()))
        if size == 256:
            (output / 'launcher-icon.png').write_bytes(payloads[-1])
    offset = 6 + 16 * len(SIZES)
    entries = []
    for size, data in zip(SIZES, payloads):
        entries.append(struct.pack('<BBBBHHII', size % 256, size % 256, 0, 0,
                                   1, 32, len(data), offset))
        offset += len(data)
    (output / 'aseprite-tag-tools.ico').write_bytes(
        struct.pack('<HHH', 0, 1, len(SIZES)) + b''.join(entries) + b''.join(payloads))
    print('original:', image.width(), image.height(), 'alpha:', image.hasAlphaChannel())
    print('SHA256:', hashlib.sha256(original.read_bytes()).hexdigest())
    print('ICO sizes:', SIZES)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    prepare(parser.parse_args().source)
