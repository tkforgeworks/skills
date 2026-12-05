#!/usr/bin/env python3
"""Build a labelled side-by-side comparison sheet of pixel-art variants.

Each image is scaled up with nearest-neighbour (pixels stay crisp) on a
neutral grey background, with its label under it. The source images are only
read, never changed. Runs locally and costs nothing.

Usage (run with `python3 -I`):
  compare_sheet.py <sheet.png> <img_a.png> "<label a>" [<img_b.png> "<label b>" ...]
                   [--scale N]   (default 4)
                   [--open]      open the sheet in the default image viewer

Always prints the sheet's absolute path, the fallback when no viewer opens.

Exit codes: 0 ok (also when no viewer could be opened), 2 usage or unreadable
input, 3 Pillow is not installed (show the images on their own instead).
"""
import os
import subprocess
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Pillow is not installed; show the variants on their own instead.", file=sys.stderr)
    sys.exit(3)

BG = (128, 128, 128, 255)
TEXT = (255, 255, 255, 255)
PAD = 16
FONT_SIZE = 16
LINE = FONT_SIZE + 4


def usage(msg):
    print(msg, file=sys.stderr)
    print(__doc__.split("Usage")[1].split("Exit")[0].strip(), file=sys.stderr)
    sys.exit(2)


def font():
    try:
        return ImageFont.load_default(size=FONT_SIZE)
    except TypeError:  # Pillow < 10.1 has a fixed-size default font
        return ImageFont.load_default()


def wrap(draw, text, fnt, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and draw.textlength(trial, font=fnt) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


def open_viewer(path):
    """Open path in the desktop's default viewer without waiting; False if there is none."""
    if sys.platform.startswith("win"):
        try:
            os.startfile(path)  # noqa: S606 - Windows only
            return True
        except OSError:
            return False
    if sys.platform == "darwin":
        cmd = ["open", path]
    elif os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        cmd = ["xdg-open", path]
    else:
        return False
    try:
        subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return True
    except OSError:
        return False


def main(argv):
    scale = 4
    want_open = "--open" in argv
    if want_open:
        argv.remove("--open")
    if "--scale" in argv:
        i = argv.index("--scale")
        try:
            scale = int(argv[i + 1])
        except (IndexError, ValueError):
            usage("--scale needs a whole number")
        del argv[i : i + 2]
    if len(argv) < 3 or len(argv) % 2 == 0 or scale < 1:
        usage("need an output path, then image/label pairs")

    out, pairs = argv[0], list(zip(argv[1::2], argv[2::2]))
    tiles = []
    for path, label in pairs:
        try:
            img = Image.open(path).convert("RGBA")
        except OSError as e:
            usage(f"cannot read {path}: {e}")
        tiles.append((img.resize((img.width * scale, img.height * scale), Image.NEAREST), label))

    fnt = font()
    measure = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    cell_w = max(t.width for t, _ in tiles)
    cell_h = max(t.height for t, _ in tiles)
    labels = [wrap(measure, label, fnt, cell_w) for _, label in tiles]
    text_h = max(len(lines) for lines in labels) * LINE

    sheet = Image.new(
        "RGBA",
        (PAD + len(tiles) * (cell_w + PAD), PAD + cell_h + PAD // 2 + text_h + PAD),
        BG,
    )
    draw = ImageDraw.Draw(sheet)
    for n, ((tile, _), lines) in enumerate(zip(tiles, labels)):
        x = PAD + n * (cell_w + PAD)
        sheet.alpha_composite(tile, (x + (cell_w - tile.width) // 2, PAD + (cell_h - tile.height) // 2))
        y = PAD + cell_h + PAD // 2
        for line in lines:
            draw.text((x, y), line, font=fnt, fill=TEXT)
            y += LINE

    sheet.save(out)
    path = os.path.abspath(out)
    print(f"{path}: {len(tiles)} tile(s) at {scale}x, {sheet.width}x{sheet.height} px")
    if want_open:
        if open_viewer(path):
            print("opened in the default image viewer")
        else:
            print(f"no image viewer available here; open {path} yourself")


if __name__ == "__main__":
    main(sys.argv[1:])
