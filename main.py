"""THE WORLD - Sunday 29 November 2026 (news-image-20261129).

Copies the pre-rendered entry.png to the output directory after validating
it is a whole PNG: correct magic bytes, an IHDR header for 1024x1024, an
IEND trailer, and at most 1 MiB. Standard library only: hashlib, os,
shutil, struct, sys. The image itself is rendered locally (Pillow) and
committed as entry.png; the grader (Python 3.13, stdlib-only, no network)
only ever runs this copy program.
"""
import hashlib
import os
import shutil
import struct
import sys

MAX_BYTES = 1048576
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def resolve_source():
    """Find entry.png: MAKEFUN_BOT_DIR first, then this file's directory,
    then the current directory (the server may run us from elsewhere)."""
    candidates = []
    bot_dir = os.environ.get("MAKEFUN_BOT_DIR")
    if bot_dir:
        candidates.append(os.path.join(bot_dir, "entry.png"))
    here = os.path.dirname(os.path.abspath(__file__))
    candidates.append(os.path.join(here, "entry.png"))
    candidates.append(os.path.join(os.getcwd(), "entry.png"))
    for path in candidates:
        if os.path.isfile(path):
            return path
    raise SystemExit("entry.png not found next to main.py")


def validate_png(data):
    """Check the bytes are a whole 1024x1024 PNG of at most 1 MiB."""
    if len(data) > MAX_BYTES:
        raise SystemExit("entry.png is over 1 MiB: %d bytes" % len(data))
    if data[:8] != PNG_MAGIC:
        raise SystemExit("entry.png is not a PNG (bad magic bytes)")
    if len(data) < 33:
        raise SystemExit("entry.png is too short to hold an IHDR chunk")
    ihdr_len, ihdr_type = struct.unpack(">I4s", data[8:16])
    if ihdr_type != b"IHDR" or ihdr_len != 13:
        raise SystemExit("entry.png has no valid IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise SystemExit("entry.png is %dx%d, expected 1024x1024"
                         % (width, height))
    # Walk every chunk: each header's declared length must stay inside the
    # file, and the last chunk must be IEND ending exactly at end of file,
    # so a truncated or trailing-garbage PNG cannot pass as whole.
    pos = 8
    while True:
        if pos + 8 > len(data):
            raise SystemExit("entry.png ends in the middle of a chunk")
        chunk_len, chunk_type = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 8 + chunk_len + 4
        if end > len(data):
            raise SystemExit("entry.png chunk %r runs past end of file"
                             % chunk_type)
        if chunk_type == b"IEND":
            if chunk_len != 0 or end != len(data):
                raise SystemExit("entry.png IEND is not the final chunk")
            break
        pos = end
    return hashlib.sha256(data).hexdigest()


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    source = resolve_source()
    with open(source, "rb") as f:
        data = f.read()
    digest = validate_png(data)
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    shutil.copyfile(source, target)
    with open(target, "rb") as f:
        copied = f.read()
    if hashlib.sha256(copied).hexdigest() != digest:
        raise SystemExit("copied entry.png does not match the source")
    print("wrote %s (%d bytes, sha256 %s)" % (target, len(copied), digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
