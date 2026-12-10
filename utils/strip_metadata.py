"""Remove metadata from PNG and GIF images.

Image editors and export tools leave hidden records in pictures: text notes,
software names, timestamps, EXIF data, comments and other embedded records.
This removes them. Everything that affects how a picture looks is kept and
copied byte for byte, so the pictures look exactly the same.

  PNG  keeps the image data, palette, transparency, color settings, pixel
       size and animation frames; drops every other chunk (tEXt, iTXt, zTXt,
       eXIf, tIME and any other embedded record)
  GIF  keeps the frames, timing, looping and color profile; drops comments
       and every other application block

Run it from this folder (standard library only; use python3 on macOS/Linux):

    python strip_metadata.py                          # list what would change
    python strip_metadata.py --apply                  # change the files
    python strip_metadata.py ../images --apply        # just one folder
    python strip_metadata.py path/to/game --apply     # another project

With no folder it checks the whole project this utils/ folder is in.
"""

import struct
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent if SCRIPT_DIR.name == "utils" else SCRIPT_DIR
SKIP_DIRS = {".git", ".quarto", "__pycache__", "node_modules", ".venv", "venv"}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
# Optional PNG chunks that change how the picture looks. Required chunks
# (IHDR, PLTE, IDAT, IEND: first letter uppercase) are always kept.
PNG_KEEP = {
    b"tRNS", b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"sBIT", b"cICP", b"mDCv", b"cLLi",
    b"bKGD", b"pHYs", b"acTL", b"fcTL", b"fdAT",
}
# GIF application blocks that change how the picture plays or looks.
GIF_KEEP_APPS = (b"NETSCAPE2.0", b"ANIMEXTS1.0", b"ICCRGBG1012")


def strip_png(data):
    """Return (new bytes, names of the chunks dropped)."""
    out, dropped, pos = [PNG_SIGNATURE], [], 8
    while pos + 12 <= len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind = data[pos + 4 : pos + 8]
        end = pos + 12 + length
        if kind[:1].isupper() or kind in PNG_KEEP:
            out.append(data[pos:end])
        else:
            dropped.append(kind.decode("latin-1"))
        pos = end
        if kind == b"IEND":
            break
    return b"".join(out), dropped  # anything after the end of the image is dropped too


def skip_sub_blocks(data, pos):
    """GIF data comes in sub-blocks: a size byte, then that many bytes; 0 ends."""
    while data[pos]:
        pos += data[pos] + 1
    return pos + 1


def strip_gif(data):
    """Return (new bytes, names of the blocks dropped)."""
    pos = 13
    if data[10] & 0x80:  # global color table
        pos += 3 * 2 ** ((data[10] & 7) + 1)
    out, dropped = [data[:pos]], []
    while pos < len(data):
        intro = data[pos]
        if intro == 0x3B:  # end of file
            out.append(b"\x3b")
            break
        if intro == 0x21:  # extension block
            label = data[pos + 1]
            end = skip_sub_blocks(data, pos + 2)
            if label == 0xFE:
                dropped.append("comment")
            elif label == 0xFF and data[pos + 3 : pos + 14] not in GIF_KEEP_APPS:
                dropped.append(data[pos + 3 : pos + 11].decode("latin-1").strip() or "application")
            else:  # frame timing (0xF9), plain text (0x01), looping, color profile
                out.append(data[pos:end])
            pos = end
        elif intro == 0x2C:  # one frame
            start, flags = pos, data[pos + 9]
            pos += 10
            if flags & 0x80:  # local color table
                pos += 3 * 2 ** ((flags & 7) + 1)
            pos = skip_sub_blocks(data, pos + 1)
            out.append(data[start:pos])
        else:
            raise ValueError(f"unexpected byte 0x{intro:02X} at {pos}")
    return b"".join(out), dropped


def images(folder):
    for path in sorted(folder.rglob("*")):
        if path.suffix.lower() in (".png", ".gif") and not SKIP_DIRS & set(path.relative_to(folder).parts):
            yield path


def main():
    args = sys.argv[1:]
    apply = "--apply" in args
    folders = [Path(a).resolve() for a in args if a != "--apply"] or [ROOT]
    changed = skipped = 0
    for folder in folders:
        for path in images(folder):
            data = path.read_bytes()
            name = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
            try:
                if data.startswith(PNG_SIGNATURE):
                    new, dropped = strip_png(data)
                elif data[:6] in (b"GIF87a", b"GIF89a"):
                    new, dropped = strip_gif(data)
                else:
                    print(f"skipped {name}  (not a real PNG or GIF)")
                    skipped += 1
                    continue
            except (ValueError, IndexError, struct.error) as e:
                print(f"skipped {name}  (could not read it: {e})")
                skipped += 1
                continue
            if new == data:
                continue
            changed += 1
            what = ", ".join(sorted(set(dropped))) or "extra bytes after the image"
            print(f"{'stripped' if apply else 'would strip'} {name}  ({len(data) - len(new):,} bytes: {what})")
            if apply:
                tmp = path.with_name(path.name + ".tmp")
                tmp.write_bytes(new)
                tmp.replace(path)
    verb = "changed" if apply else "to change"
    print(f"\n{changed} image(s) {verb}, {skipped} skipped.")
    if changed and not apply:
        print("Run again with --apply to change them.")


if __name__ == "__main__":
    main()
