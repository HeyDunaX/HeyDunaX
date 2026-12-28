"""Draw the hero: the logo, the name and the research keywords, all on a pixel grid.

pip install fonttools pillow, then: python scripts/build_hero.py
The logo is the eight-ray star of a Dong Son drum, curling into one bright core:
many languages, one model. It is also saved alone as logo.svg and logo.png.
"""
import math, random
from collections import defaultdict
from PIL import Image, ImageDraw
from build_figures import BOLD, ROOT, SMALL, text

GROUND, BORDER, UNLIT = "#0f141b", "#212a35", "#1b334e"
SKY, PALE, ICE = "#48b6ea", "#8dcff3", "#f0f8fd"
MUTED = "#9aa7b4"
KEYWORDS = ["Low-resource machine translation", "Morphology  ·  Tokenization  ·  Data augmentation  ·  Ethnic minority languages"]
W, H, PAD = 1280, 376, 36
SIDE = 44  # logo cells per side
random.seed(5)


def box(x, y, cell, gap):
    s, r = cell - gap, cell * .13
    k = s - 2 * r
    return f"M{x+r:.5g} {y:.5g}h{k:.4g}q{r:.3g} 0 {r:.3g} {r:.3g}v{k:.4g}q0 {r:.3g}-{r:.3g} {r:.3g}h-{k:.4g}q-{r:.3g} 0-{r:.3g}-{r:.3g}v-{k:.4g}q0-{r:.3g} {r:.3g}-{r:.3g}z"


# ---------------------------------------------------------------- logo
RAYS, CORE, HOLE, RIM = 8, .07, .122, .44  # radii as a share of the picture width
SHADES = ["#1d3f61", "#2f78b0", SKY, PALE, ICE]


def light(x, y):
    """Brightness (0 to 1) of the mark at a point; the centre is 0, 0."""
    r = math.hypot(x, y)
    if r < CORE:
        return 1
    if not HOLE < r < RIM:
        return 0
    ray = math.cos(RAYS * (math.atan2(y, x) - 1.7 * math.log(r * 6 + .35)))
    return max(.42, 1.12 - r * 1.55) if ray > .02 else 0


def logo_cells(n, fine=8):
    """{(col, row): (brightness, ring)}, averaged over each cell so that edges stay smooth."""
    out = {}
    for row in range(n):
        for col in range(n):
            v = sum(light((col + (a + .5) / fine) / n - .5, (row + (b + .5) / fine) / n - .5)
                    for a in range(fine) for b in range(fine)) / fine ** 2
            v = round(v * 14) / 14
            if v > .07:
                out[col, row] = v, int(math.hypot(col + .5 - n / 2, row + .5 - n / 2) / n / RIM * 11)
    return out


def shade(v):
    """Colour for a brightness, along evenly spaced shades."""
    v = min(v, 1) * (len(SHADES) - 1)
    k = min(int(v), len(SHADES) - 2)
    a, b = ([int(s[i:i + 2], 16) for i in (1, 3, 5)] for s in SHADES[k:k + 2])
    return "#" + "".join(f"{round(p + (q - p) * (v - k)):02x}" for p, q in zip(a, b))


def tile(x, y, cell):
    """A plain square: these cells are too small for round corners to show."""
    s = f"{cell * .86:.3g}"
    return f"M{x:.4g} {y:.4g}h{s}v{s}h-{s}z"


def logo(x0, y0, cell, moving=True):
    lit = logo_cells(SIDE)
    rings, dim = defaultdict(lambda: defaultdict(list)), []
    for r in range(SIDE):
        for c in range(SIDE):
            b = tile(x0 + c * cell, y0 + r * cell, cell)
            dim.append(b)
            if (c, r) in lit:
                v, ring = lit[c, r]
                rings[ring][shade(v)].append(b)
    out = [f'<path fill="{UNLIT}" opacity=".4" d="{"".join(dim)}"/>']
    for ring, tones in sorted(rings.items()):  # light runs inwards, ring by ring
        kind = "p" if ring > 1 else "p c"  # the core stays lit
        style = f' class="{kind}" style="animation-delay:{ring*.05:.2f}s,{-ring*.2-4:.2f}s"' if moving else ""
        out.append(f"<g{style}>" + "".join(f'<path fill="{f}" d="{"".join(d)}"/>' for f, d in tones.items()) + "</g>")
    return "".join(out), "".join(tile(x0 + c * cell, y0 + r * cell, cell) for c, r in sorted(lit))


# ---------------------------------------------------------------- name
# Drawn by hand on a 5 x 7 grid, so every stroke is exactly one cell wide.
GLYPHS = {
    "N": ("#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
}


def name(x0, y0, width):
    lit, pen = set(), 1
    for ch in "NHAN TRAN":
        if ch == " ":
            pen += 2
            continue
        lit |= {(pen + c, 1 + r) for r, row in enumerate(GLYPHS[ch]) for c, bit in enumerate(row) if bit == "#"}
        pen += 6
    cols, rows = pen, 9
    cell = width / cols
    gap = cell * .15
    dim, groups = defaultdict(list), defaultdict(list)
    for c in range(cols):
        for r in range(rows):
            b = box(x0 + c * cell, y0 + r * cell, cell, gap)
            if (c, r) in lit:
                groups[c].append(b)
            else:
                dim[random.choices((.4, .7, 1), (70, 22, 8))[0]].append(b)
    out = [f'<path fill="{UNLIT}" opacity="{o}" d="{"".join(d)}"/>' for o, d in sorted(dim.items())]
    out += [f'<path class="n" fill="{SKY}" style="animation-delay:{.3+c*.022:.2f}s" d="{"".join(d)}"/>' for c, d in sorted(groups.items())]
    every = "".join(box(x0 + c * cell, y0 + r * cell, cell, gap) for c in range(cols) for r in range(rows))
    return "".join(out), every, y0 + rows * cell


CSS = """
@media (prefers-reduced-motion:no-preference){
.n,.p{animation:drop 18s cubic-bezier(.16,1,.3,1) infinite both}
.p{animation:grow 18s cubic-bezier(.16,1,.3,1) infinite both,pulse 4s linear infinite;transform-origin:188px 188px}
.c{animation-name:grow,none}
.g{animation:glint 6s linear 1.4s infinite}}
@keyframes drop{0%,100%{opacity:0;transform:translateY(-12px)}5%,95%{opacity:1;transform:none}}
@keyframes grow{0%,100%{transform:rotate(-50deg) scale(0)}7%,95%{transform:none}}
@keyframes pulse{0%,100%{opacity:1}55%{opacity:.62}}
@keyframes glint{0%{transform:none}52%,100%{transform:translateX(1640px)}}
"""


def main():
    side = H - 2 * PAD
    mark, mark_shape = logo(PAD, PAD, side / SIDE)
    x = PAD + side + 40
    wide = W - PAD - x
    letters, name_shape, bottom = name(x, PAD, wide)
    size = 25 * wide / SMALL.path(KEYWORDS[1], 25)[1]
    lines = text(KEYWORDS[0], 34, x, bottom + 62, ICE, BOLD) + text(KEYWORDS[1], round(size, 2), x, H - PAD - 6, MUTED)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">'
           f'<title>Nhan Tran. {KEYWORDS[0]}.</title><style>{CSS}</style>'
           f'<defs><clipPath id="c"><path d="{mark_shape}{name_shape}"/></clipPath>'
           '<linearGradient id="w"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".95"/>'
           '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
           f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="{GROUND}" stroke="{BORDER}" stroke-width="2"/>'
           f'{mark}{letters}<g clip-path="url(#c)"><path class="g" fill="url(#w)" d="M-300 0h190l-70 {H}h-190z"/></g>{lines}</svg>\n')
    (ROOT / "assets/hero.svg").write_text(svg, "utf-8")

    # the logo on its own: vector, and a 1024 px picture for profile photos
    still, _ = logo(20, 20, 10, moving=False)
    (ROOT / "assets/logo.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 480"><title>Nhan Tran logo</title><rect width="480" height="480" fill="{GROUND}"/>{still}</svg>\n', "utf-8")
    px, cell = 1024, 21
    im = Image.new("RGB", (px * 2, px * 2), GROUND)
    d, off = ImageDraw.Draw(im), px - SIDE * cell
    for (c, r), (v, _) in logo_cells(SIDE).items():
        a, b = off + c * cell * 2 + 3, off + r * cell * 2 + 3
        d.rounded_rectangle([a, b, a + 35, b + 35], 5, fill=shade(v))
    im.resize((px, px), Image.LANCZOS).save(ROOT / "assets/logo.png", optimize=True)
    print("hero.svg", len(svg) // 1024, "KB")


if __name__ == "__main__":
    main()
