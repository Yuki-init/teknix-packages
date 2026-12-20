#!/usr/bin/env python3
"""Generates the TekNix ASCII art. Run it after changing a glyph; the outputs are committed.
  wordmark.txt   TEKNIX, 7 rows: source for the others
  logo.txt       the wordmark doubled (94x14): screensaver, omarchy-show-logo
  icon.txt       a handheld with TX on its screen (44x19): the About box
  logo.svg       the same path as an SVG file, in place of Omarchy's logo.svg
  wordmark.path  the wordmark as an SVG path, one 15x30 rectangle per character cell (a cell is twice as tall as
                 wide), with its size on the first line: the desktop's startup screen (splash/ui/Logo.qml)
"""
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))

G = {
    'T': ["██████", "  ██  ", "  ██  ", "  ██  ", "  ██  ", "  ██  ", "  ██  "],
    'E': ["██████", "██    ", "██    ", "█████ ", "██    ", "██    ", "██████"],
    'K': ["██  ██", "██ ██ ", "████  ", "███   ", "████  ", "██ ██ ", "██  ██"],
    'N': ["██   ██", "███  ██", "████ ██", "██ ████", "██  ███", "██   ██", "██   ██"],
    'I': ["██████", "  ██  ", "  ██  ", "  ██  ", "  ██  ", "  ██  ", "██████"],
    'X': ["██  ██", "██  ██", " ████ ", "  ██  ", " ████ ", "██  ██", "██  ██"],
}


def word(w, gap=2):
    return [(" " * gap).join(G[c][r] for c in w) for r in range(7)]


def write(name, rows):
    with open(name, "w") as f:
        f.write("\n".join(r.rstrip() for r in rows) + "\n")


wm = word("TEKNIX")
write("wordmark.txt", wm)
write("logo.txt", ["".join(ch * 2 for ch in row) for row in wm for _ in (0, 1)])

W = 44
tx = word("TX")
frame = lambda inner: "██" + inner + "██"
sw = W - 8                      # screen frame width
icon = [" ▄" + "█" * (W - 4) + "▄ ", frame(" " * (W - 4)), frame("  " + "█" * sw + "  ")]
for r in [""] + tx + [""]:
    icon.append(frame("  ██" + r.center(sw - 4) + "██  "))
icon += [frame("  " + "█" * sw + "  "), frame(" " * (W - 4))]
for d, b in zip(["  ██  ", "██████", "  ██  "], ["  ██  ", "██  ██", "  ██  "]):
    icon.append(frame("    " + d + " " * (W - 4 - 8 - len(d) - len(b)) + b + "    "))
icon += [frame(" " * (W - 4)), " ▀" + "█" * (W - 4) + "▀ "]
assert all(len(r) == W for r in icon)
write("icon.txt", icon)

cw, ch = 15, 30
parts = []
for y, row in enumerate(wm):
    x = 0
    while x < len(row):
        if row[x] == "█":
            e = x
            while e < len(row) and row[e] == "█":
                e += 1
            parts.append(f"M{x*cw} {y*ch}h{(e-x)*cw}v{ch}h-{(e-x)*cw}z")
            x = e
        else:
            x += 1
with open("wordmark.path", "w") as f:
    f.write(f"{len(wm[0])*cw} {len(wm)*ch}\n{''.join(parts)}\n")
with open("logo.svg", "w") as f:
    f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {len(wm[0])*cw} {len(wm)*ch}">'
            f'<path fill="currentColor" d="{"".join(parts)}"/></svg>\n')
