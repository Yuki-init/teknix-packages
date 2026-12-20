#!/usr/bin/env python3
"""TekNix versions of the theme wallpapers that show Omarchy's wordmark.

Omarchy's themes (package omarchy-themes-backgrounds) each ship an "omarchy" wallpaper: its wordmark in the theme's
accent colour on the theme's background colour. TekNix's are drawn from scratch the same way: the wordmark
(wordmark.txt) in the accent colour on the background colour, both from the theme's colors.toml, 3840x2160 with the
wordmark 376 px tall in the middle, as Omarchy's are. Lossless WebP.

One wallpaper is a picture rather than a flat colour (PICTURES): there the old wordmark is covered with the
background around it and TekNix's drawn in its place, one colour per letter as in the original. That one is tied to
Omarchy's exact file, so its sha256 is in the list and teknix-rebrand swaps it only while it is unchanged.

Usage: make-backgrounds.py <themes dir>   (a copy of /usr/share/omarchy/themes; needs ImageMagick 7 with WebP)
Writes backgrounds/<theme>/backgrounds/<file>.webp and backgrounds.list next to this script. Commit the outputs.
"""
import hashlib, os, re, subprocess, sys, tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "backgrounds")
SIZE = (3840, 2160)
HEIGHT = 376            # wordmark height, as Omarchy's

# rel path: (x, y, w, h) window holding the old wordmark
PICTURES = {"rose-pine/backgrounds/3-omarchy-plants.webp": (1700, 1400, 1700, 420)}


def magick(*args):
    return subprocess.run(["magick", *args], check=True, capture_output=True, text=True).stdout.strip()


def wordmark():
    """Runs of blocks (x, y, w) in characters, the wordmark's width and height, and each letter's column span."""
    rows = [l.rstrip("\n") for l in open(os.path.join(HERE, "wordmark.txt"), encoding="utf-8")]
    cols = max(len(r) for r in rows)
    runs = [(m.start(), y, m.end() - m.start()) for y, r in enumerate(rows) for m in re.finditer("█+", r)]
    filled = [any(x < len(r) and r[x] == "█" for r in rows) for x in range(cols)] + [False]
    spans, start = [], None
    for x, f in enumerate(filled):
        if f and start is None:
            start = x
        elif not f and start is not None:
            spans.append((start, x)); start = None
    return runs, cols, len(rows), spans


def draw_args(box, colours):
    """ImageMagick -draw arguments for the wordmark filling box (x, y, h; width follows), a colour per letter."""
    runs, cols, rows, spans = wordmark()
    x0, y0, h = box
    cell = h / rows                     # a square block: two characters wide, one row tall
    out = []
    for x, y, w in runs:
        letter = next(i for i, (a, b) in enumerate(spans) if a <= x < b)
        l, t = x0 + x * cell / 2, y0 + y * cell
        out += ["-fill", colours[letter], "-draw", f"rectangle {l:.0f},{t:.0f} {l + w * cell / 2 - 1:.0f},{t + cell - 1:.0f}"]
    return out, cols * cell / 2


def flat(theme_dir):
    c = tomllib.load(open(os.path.join(theme_dir, "colors.toml"), "rb"))
    bg, fg = c["background"], c["accent"]
    _, width = draw_args((0, 0, HEIGHT), [fg] * 6)
    args, _ = draw_args(((SIZE[0] - width) / 2, (SIZE[1] - HEIGHT) / 2, HEIGHT), [fg] * 6)
    return ["-size", f"{SIZE[0]}x{SIZE[1]}", f"xc:{bg}", *args], f"{fg} on {bg}"


def picture(src, window):
    x, y, w, h = window
    out = magick(src, "-crop", f"{w}x{h}+{x}+{y}", "-fuzz", "5%", "-format", "%@", "info:")
    bw, bh, bx, by = map(int, re.match(r"(\d+)x(\d+)\+(\d+)\+(\d+)", out).groups())
    bx += x; by += y
    bg = "#" + magick(src, "-format", f"%[hex:p{{{bx - 20},{by - 20}}}]", "info:")[:6]
    # the original's 7 letter colours, left to right (most common non-background colour in each seventh)
    colours = []
    for i in range(7):
        hist = magick(src, "-crop", f"{bw // 7}x{bh}+{bx + i * bw // 7}+{by}", "+repage", "-format", "%c", "histogram:info:")
        counts = [(int(m.group(1)), "#" + m.group(2)) for m in re.finditer(r"\s*(\d+):.*#([0-9A-Fa-f]{6})", hist)
                  if "#" + m.group(2).upper() != bg.upper()]
        colours.append(max(counts)[1])
    colours = colours[:3] + colours[4:]          # TEKNIX has 6 letters to OMARCHY's 7: drop the middle one
    _, width = draw_args((0, 0, bh), colours)
    args, _ = draw_args((bx + (bw - width) / 2, by, bh), colours)
    cover = ["-fill", bg, "-draw", f"rectangle {bx - 4},{by - 4} {bx + bw + 3},{by + bh + 3}"]
    return [src, *cover, *args], f"letters {' '.join(colours)} on {bg}"


def main():
    themes = sys.argv[1]
    found = sorted(os.path.relpath(os.path.join(r, f), themes) for r, _, fs in os.walk(themes) for f in fs
                   if "omarchy" in f.lower() and f.endswith(".webp"))
    listing = []
    for rel in found:
        if rel in PICTURES:
            src = os.path.join(themes, rel)
            args, what = picture(src, PICTURES[rel])
            listing.append(f"{rel}  {hashlib.sha256(open(src, 'rb').read()).hexdigest()}")
        else:
            args, what = flat(os.path.join(themes, rel.split("/")[0]))
            listing.append(rel)
        dst = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        magick(*args, "-define", "webp:lossless=true", "-strip", dst)
        print(f"{rel}: {what}")
    with open(os.path.join(HERE, "backgrounds.list"), "w") as f:
        f.write("# Wallpapers TekNix replaces: path under /usr/share/omarchy/themes (TekNix's copy: backgrounds/<path>).\n"
                "# Drawn from the theme's colours, so they replace any version of the file; a path followed by a sha256 is\n"
                "# a picture made from Omarchy's file and replaces only that exact file. Made by make-backgrounds.py.\n")
        f.write("\n".join(listing) + "\n")


if __name__ == "__main__":
    main()
