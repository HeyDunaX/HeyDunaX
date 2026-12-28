"""Draw the profile figures and write the paper list in README.md.

To add a paper: add an entry to scripts/papers.json, in display order. "figure" is optional.
"rank" is one of RANKS below: a CORE rank, Unranked, Workshop, or a journal quartile.

pip install fonttools, then: python scripts/build_figures.py
Text is converted to outlines because GitHub blocks webfonts in SVG images.
"""
import json, math, re
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path("C:/Windows/Fonts")
W, H, CY = 880, 212, 76
PITCH, DOT, MIN_SLOT = 1.62, 1.9, 13.2
THEMES = {
    "light": dict(ink="#1f2328", muted="#59636e", accent="#0f74b3", rule="#d1d9e0", bg="#ffffff"),
    "dark": dict(ink="#e6edf3", muted="#9198a1", accent="#48b6ea", rule="#3d444d", bg="#0d1117"),
}


class Face:
    def __init__(self, file, **axes):
        f = TTFont(FONTS / file)
        self.f = instancer.instantiateVariableFont(f, axes) if axes else f
        self.gs, self.cmap = self.f.getGlyphSet(), self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm

    def path(self, text, size, x=0, y=0):
        s = size / self.upm
        pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for ch in text:
            g = self.gs[self.cmap[ord(ch)]]
            g.draw(TransformPen(pen, (s, 0, 0, -s, x, y)))
            x += g.width * s
        return pen.getCommands(), x


def rings(n, width=6.5):
    """Sunflower packing (area = number of pairs), cut into rings from the centre out."""
    out = {}
    for i in range(n):
        r, a = PITCH * math.sqrt(i + .5), i * math.pi * (3 - math.sqrt(5))
        out.setdefault(int(r / width), []).append(f"M{r*math.cos(a):.1f} {r*math.sin(a):.1f}h0")
    return ["".join(out[k]) for k in sorted(out)]


SMALL = Face("segoeui.ttf")
BOLD = Face("segoeuib.ttf")


def text(s, size, x, y, fill, face=SMALL, anchor="start"):
    width = face.path(s, size)[1]
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    return f'<path fill="{fill}" d="{face.path(s, size, x, y)[0]}"/>'


def save(name, theme, h, title, css, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img">'
           f'<title>{title}</title><style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>'
           f'{"".join(body)}</svg>\n')
    out = ROOT / f"assets/{name}-{theme}.svg"
    out.write_text(svg, "utf-8")
    print(out.name, len(svg) // 1024, "KB")


# Every result starts at its baseline, moves to its score, holds, and returns.
GAIN = (".g{animation:gain 10s cubic-bezier(.65,0,.2,1) infinite backwards}"
        ".b{animation:bar 10s cubic-bezier(.65,0,.2,1) infinite backwards;transform-box:fill-box}"
        "@keyframes gain{0%,4%,100%{transform:translateX(var(--x))}18%,88%{transform:none}}"
        "@keyframes bar{0%,4%,100%{transform:scaleX(0)}18%,88%{transform:none}}")


def gain(base, x, y, fill, r=6, order=0):
    delay = f"animation-delay:{order*.09-3:.2f}s"  # open on the finished state
    origin = "left" if x >= base else "right"
    return (f'<rect class="b" style="{delay};transform-origin:{origin} center" x="{min(base, x):.1f}" y="{y-1.5}" '
            f'width="{abs(x-base):.1f}" height="3" fill="{fill}"/>'
            f'<circle class="g" style="{delay};--x:{base-x:.1f}px" cx="{x:.1f}" cy="{y}" r="{r}" fill="{fill}"/>')


# CLRR README, Table 1, mBART-50, chrF++ (default tokenization)
CLRR = [("Standard fine-tuning", 14.05), ("Middle-layer alignment", 15.53),
        ("Rewired decoder + LSR", 16.19), ("Rewired encoder + LSR", 19.08)]


def rewiring(theme, c):
    x0, dx, y0, dy, body = 8, 33, 118, 15, []
    for i in range(13):  # h0 plus 12 encoder layers
        x = x0 + i * dx
        d = "".join(f"M{x} {y0+r*dy}h0" for r in range(6))
        body.append(f'<path fill="none" stroke-width="7" stroke-linecap="round" stroke="{c["ink"]}" '
                    f'class="t" style="animation-delay:{i*.32:.2f}s" d="{d}"/>')
        if i >= 2:  # h'_i = h_i + 0.1 sg(h'_{i-2})
            a = x - 2 * dx
            arc = f'fill="none" stroke="{c["accent"]}" d="M{a} {y0-10}C{a+8} {y0-62} {x-8} {y0-62} {x} {y0-10}"'
            body.append(f'<path class="u" stroke-width="1.6" {arc}/><path class="a" pathLength="100" opacity="0" '
                        f'style="animation-delay:{(i-2)*.32:.2f}s" stroke-width="3" stroke-linecap="round" {arc}/>')
    end = x0 + 12 * dx
    body += [text("Input", 13, x0 - 5, 218, c["muted"]), text("Encoder layer 12", 13, end + 5, 218, c["muted"], anchor="end"),
             text("Skip two layers, scaled by 0.1", 14, x0 - 5, 42, c["accent"])]
    lx, ax, bx = 480, 660, 836
    scale = lambda v: ax + (v - 12) / 8 * (bx - ax)
    body.append(text("chrF++ on mBART-50", 14, lx, 42, c["muted"]))
    for i, (name, v) in enumerate(CLRR):
        y, best = 82 + i * 38, i == 3
        col, face = (c["accent"], BOLD) if best else (c["ink"], SMALL)
        body += [text(name, 14, lx, y + 5, col, face),
                 f'<path d="M{ax} {y}H{bx}" stroke="{c["rule"]}"/>',
                 gain(scale(CLRR[0][1]), scale(v), y, col, order=i),
                 text(f"{v:.2f}", 14, W, y + 5, col, face, "end")]
    save("rewiring", theme, 230, "Cross-layer residual rewiring and its chrF++ scores.",
         GAIN + ".u{opacity:.35}.t{animation:token 5s linear infinite backwards}"
         ".a{stroke-dasharray:26 200;animation:skip 5s linear infinite backwards}"
         "@keyframes token{0%,30%,100%{opacity:.42}4%,10%{opacity:1}}"
         "@keyframes skip{0%{opacity:1;stroke-dashoffset:26}11%{opacity:1;stroke-dashoffset:-100}11.1%,100%{opacity:0;stroke-dashoffset:-100}}", body)


# MorpheL README, Table 2, Regime A (classifier-only), Macro-F1: BPE, Unigram, WordPiece, MorpheL
MORPHEL = [("Swahili", 29.52, 26.89, 28.70, 32.53), ("Turkish", 32.60, 28.97, 33.24, 36.04),
           ("Russian", 34.67, 34.50, 36.57, 37.80), ("Vietnamese", 35.25, 33.94, 29.59, 36.17),
           ("Chinese", 35.14, 27.73, 32.74, 35.85), ("French", 37.52, 38.39, 38.14, 38.27)]


def tokenizers(theme, c):
    ax, bx, body = 120, 780, []
    scale = lambda v: ax + (v - 26) / 13 * (bx - ax)
    body += [f'<circle cx="7" cy="17" r="6" fill="{c["accent"]}"/>', text("MorpheL", 14, 20, 22, c["accent"], BOLD),
             f'<circle cx="107" cy="17" r="5" fill="none" stroke="{c["ink"]}" stroke-width="1.6"/>',
             text("BPE, Unigram, WordPiece", 14, 120, 22, c["ink"]),
             text("Macro-F1, gain over the best baseline", 14, W, 22, c["muted"], anchor="end")]
    for i, (lang, *base, ours) in enumerate(MORPHEL):
        y, best = 62 + i * 31, max(base)
        body += [text(lang, 14, 0, y + 5, c["ink"]), f'<path d="M{ax} {y}H{bx}" stroke="{c["rule"]}"/>']
        body += [f'<circle cx="{scale(v):.1f}" cy="{y}" r="5" fill="{c["bg"]}" stroke="{c["ink"]}" stroke-width="1.6"/>' for v in base]
        diff = round(ours - best, 2)
        body += [gain(scale(best), scale(ours), y, c["accent"], order=i),
                 text(f"{diff:+.2f}".replace("-", "\u2212"), 14, W, y + 5, c["accent"] if diff > 0 else c["ink"],
                      BOLD if diff > 0 else SMALL, "end")]
    save("tokenizers", theme, 232, "Macro-F1 by tokenizer in six languages.", GAIN, body)


# LM4UC paper, Table 3, BLEU: method, Tay-Vietnamese, Bahnar-Vietnamese
BASE = (17.13, 10.41)
AUGMENT = [("Deletion + original", 31.86, 22.37), ("Deletion", 28.91, 19.45), ("Theme replacement", 28.66, 20.19),
           ("Synonym replacement", 28.20, 21.68), ("Combine", 26.84, 16.63), ("Sliding window", 26.43, 16.37),
           ("Insert + original", 25.80, 12.18), ("Swap", 18.64, 13.74), ("Insert + swap", 12.02, 7.56)]


def augmentation(theme, c):
    top, step, body = 78, 24, []
    bottom = top + (len(AUGMENT) - 1) * step
    for (lang, base, left) in (("Tày to Vietnamese", BASE[0], 180), ("Bahnar to Vietnamese", BASE[1], 550)):
        zero = left + 78
        body += [text(lang, 14, left, 17, c["ink"], BOLD),
                 text(f"{base:.2f} BLEU without augmentation", 13, left, 38, c["muted"]),
                 f'<path d="M{zero} {top-18}V{bottom+14}" stroke="{c["muted"]}" stroke-dasharray="3 3"/>']
        for i, row in enumerate(AUGMENT):
            y, d = top + i * step, round(row[1 if base == BASE[0] else 2] - base, 2)
            col, face = (c["ink"], SMALL) if d > 0 else (c["accent"], BOLD)
            body += [gain(zero, zero + d * 12.4, y, col, 5, i),
                     text(f"{d:+.2f}".replace("-", "\u2212"), 14, left + 330, y + 5, col, face, "end")]
    for i, row in enumerate(AUGMENT):
        bad = row[1] < BASE[0]
        body.append(text(row[0], 14, 0, top + i * step + 5, c["accent"] if bad else c["ink"], BOLD if bad else SMALL))
    save("augmentation", theme, bottom + 22, "BLEU change for nine data augmentation methods.", GAIN, body)


ME = {"Nhan Tran", "Nhan D. Tran", "Nhan Duy Tran"}
TITLE = Face("segoeui.ttf")
ROW, SHOWN, COL = 92, 4, 170  # more than SHOWN papers: the list glides, one paper at a time
HOLD = 3.6  # seconds per paper


def wrap(s, face, size, width):
    lines = [""]
    for word in s.split():
        trial = f"{lines[-1]} {word}".strip()
        if face.path(trial, size)[1] > width:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


class Glyphs:
    """Draws each letter shape once and reuses it, so long lists stay small."""
    def __init__(self):
        self.ids, self.defs = {}, []

    def __call__(self, s, size, x, y, fill, face=SMALL):
        k, pos, out = size / face.upm, 0, []
        for ch in s:
            if (face, ch) not in self.ids:
                self.ids[face, ch] = f"g{len(self.ids)}"
                pen = SVGPathPen(face.gs, ntos=lambda v: str(round(v)))
                face.gs[face.cmap[ord(ch)]].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
                self.defs.append(f'<path id="{self.ids[face, ch]}" d="{pen.getCommands()}"/>')
            if ch != " ":
                out.append(f'<use href="#{self.ids[face, ch]}" x="{round(pos)}"/>')
            pos += face.gs[face.cmap[ord(ch)]].width
        return f'<g fill="{fill}" transform="translate({x:.1f} {y}) scale({k:.5f})">{"".join(out)}</g>'


def paper_row(p, y, c, text):
    body = [f'<path d="M0 {y}H{W}" stroke="{c["rule"]}"/>', text(p["venue"], 15, 0, y + 29, c["ink"], BOLD),
            text(str(p["year"]), 14, 0, y + 50, c["muted"])]
    if p.get("note"):
        body.append(text(p["note"], 14, 42, y + 50, c["accent"], BOLD))
    lines = wrap(p["title"], TITLE, 16.5, W - COL)
    assert len(lines) <= 2, f"title too long: {p['title']}"
    body += [text(s, 16.5, COL, y + 29 + k * 22, c["ink"], TITLE) for k, s in enumerate(lines)]
    x, ay = COL, y + 29 + len(lines) * 22
    for k, name in enumerate(p["authors"]):
        face, col = (BOLD, c["ink"]) if name in ME else (SMALL, c["muted"])
        body.append(text(name, 13, x, ay, col, face))
        x = face.path(name, 13, x)[1]
        if k < len(p["authors"]) - 1:
            body.append(text(",", 13, x, ay, c["muted"]))
            x = SMALL.path(", ", 13, x)[1]
    assert x < W + 8, f"too many authors for one line: {p['title']}"
    return "".join(body)


def publications(theme, c, papers, name="publications"):
    n, glide = len(papers), len(papers) > SHOWN
    h = min(n, SHOWN) * ROW
    glyphs = Glyphs()
    body = "".join(f'<g id="r{i}">{paper_row(p, i * ROW, c, glyphs)}</g>' for i, p in enumerate(papers))
    if glide:  # repeat the first rows after the last one so the loop has no seam
        body += "".join(f'<use href="#r{i}" y="{n*ROW}"/>' for i in range(SHOWN + 1))
    css = ""
    if glide:
        steps = "".join(f"{100*i/n:.3f}%,{100*(i+.74)/n:.3f}%{{transform:translateY({-i*ROW}px)}}" for i in range(n))
        css = (f".l{{animation:list {n*HOLD:.1f}s cubic-bezier(.65,0,.2,1) infinite}}"
               f"@keyframes list{{{steps}100%{{transform:translateY({-n*ROW}px)}}}}")
        body = ('<defs><linearGradient id="f" x2="0" y2="1"><stop stop-color="#fff" stop-opacity="0"/>'
                '<stop offset=".04" stop-color="#fff"/><stop offset=".86" stop-color="#fff"/>'
                '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{h}">'
                f'<rect width="{W}" height="{h}" fill="url(#f)"/></mask></defs>'
                f'<g mask="url(#m)"><g class="l">{body}</g></g>')
    save(name, theme, h, "Publications by Nhan Tran.", css, [f'<defs>{"".join(glyphs.defs)}</defs>', body])


# Columns of the chart. CORE ranks: portal.core.edu.au. Quartiles: scimagojr.com.
RANKS = {"Conferences by CORE rank": ["A*", "A", "B", "C", "Unranked", "Workshop"],
         "Journals by quartile": ["Q1", "Q2", "Q3", "Q4"]}


def ranks(theme, c, papers):
    """One row of cells per paper, stacked by venue rank; first-author papers stand out."""
    unknown = {p["rank"] for p in papers} - {r for rs in RANKS.values() for r in rs}
    assert not unknown, f"unknown rank: {unknown}"
    dark = theme == "dark"
    bg, border, dim = ("#0f141b", "#212a35", "#16273a") if dark else ("#ffffff", "#d0dfea", "#eaf3f9")
    first, other = ("#c9e9fb", c["accent"]) if dark else ("#123a5e", "#48a5dc")
    by = {r: sorted((p for p in papers if p["rank"] == r), key=lambda p: p["authors"][0] not in ME)
          for rs in RANKS.values() for r in rs}
    rows = max(7, *(len(ps) + 1 for ps in by.values()))  # grows with the tallest column
    step, size, pitch, top = 17, 14.6, 79, 122
    base = top + rows * step
    h = base + 46
    body = [f'<rect x="1" y="1" width="{W-2}" height="{h-2}" rx="14" fill="{bg}" stroke="{border}" stroke-width="1.5"/>',
            text("Papers by venue rank", 19, 26, 42, c["ink"], BOLD)]
    mine = sum(p["authors"][0] in ME for p in papers)
    x = W - 26
    for label, n, fill in (("Co-author", len(papers) - mine, other), ("First author", mine, first)):  # legend with totals
        x -= BOLD.path(str(n), 15)[1]
        body.append(text(str(n), 15, x, 41, c["ink"], BOLD))
        x -= SMALL.path(label, 14)[1] + 8
        body.append(text(label, 14, x, 41, c["muted"]))
        x -= 21
        body.append(f'<rect x="{x:.1f}" y="29" width="{size}" height="{size}" rx="2.5" fill="{fill}"/>')
        x -= 22
    x, k = 26, 0
    for title, names in RANKS.items():
        body.append(text(title, 14, x, 80, c["muted"]))
        for rank in names:
            ps, mid = by[rank], x + (3 * step - step + size) / 2
            for r in range(rows):
                fill = dim if r >= len(ps) else first if ps[r]["authors"][0] in ME else other
                for q in range(3):
                    lit = f' class="k" style="animation-delay:{k*.1+r*.16+q*.05-5:.2f}s"' if r < len(ps) else ""
                    body.append(f'<rect{lit} x="{x+q*step}" y="{base-(r+1)*step}" width="{size}" height="{size}" rx="2.5" fill="{fill}"/>')
            n = str(len(ps))
            body += [text(n, 16, mid - BOLD.path(n, 16)[1] / 2, top - 10, c["accent"] if ps else c["muted"], BOLD),
                     text(rank, 14, mid - SMALL.path(rank, 14)[1] / 2, base + 22, c["ink"] if ps else c["muted"])]
            x, k = x + pitch, k + 1
        x += 32
    split = 26 + 6 * pitch + 2
    body.append(f'<path d="M{split} 68V{base+24}" stroke="{border}" stroke-width="1.5"/>')
    save("ranks", theme, h, "Papers by venue rank.", ".k{transform-box:fill-box;transform-origin:center;animation:cell 9s ease-out infinite}"
         "@keyframes cell{0%,100%{opacity:0;transform:scale(.2)}4%,96%{opacity:1;transform:none}}", body)
    return ", ".join(f"{r}: {len(ps)}" for r, ps in by.items()) + f". First author: {mine}. Co-author: {len(papers) - mine}."


def picture(name, alt):
    # one line: inside a link, GitHub moves a <source> that starts a line out of its <picture>
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/{name}-dark.svg">'
            f'<img src="./assets/{name}-light.svg" width="100%" alt="{alt}"></picture>')


def readme(papers, rank_alt):
    from build_buttons import row  # it uses the type set up here
    alt = " ".join(f'{p["title"]}, {p["venue"]} {p["year"]}.' for p in papers).replace('"', "&quot;")
    out = [picture("ranks", "Papers by venue rank. " + rank_alt),
           f'<a href="https://nhantran.id.vn/#publications">{picture("publications", alt)}</a>',
           "<details>\n<summary>Links and figures for each paper</summary>\n<br>"]
    fig = 0
    for p in papers:
        authors = ", ".join(f"**{a}**" if a in ME else a for a in p["authors"])
        venue = f'{p["venue"]}, {p["year"]}' + (f', {p["note"].lower()}' if p.get("note") else "")
        out.append(f'**{p["title"]}**<br>\n{authors}<br>\n*{venue}*')
        out.append(row(p["links"]))
        if p.get("figure"):
            fig += 1
            out += [picture(p["figure"], p["alt"]), f'<sub><b>Figure {fig}.</b> {p["caption"]}</sub>\n\n<br>']
    out.append("</details>")
    file = ROOT / "README.md"
    md = file.read_text("utf-8")
    md, hits = re.subn(r"(<!-- papers:start.*?-->\n).*?(<!-- papers:end -->)",
                       lambda m: m[1] + "\n" + "\n\n".join(out) + "\n\n" + m[2], md, flags=re.S)
    assert hits == 1, "papers markers missing in README.md"
    file.write_text(md, "utf-8")


if __name__ == "__main__":
    papers = json.loads((ROOT / "scripts/papers.json").read_text("utf-8"))
    for name, colors in THEMES.items():
        for draw in (rewiring, tokenizers, augmentation):
            draw(name, colors)
        publications(name, colors, papers)
        rank_alt = ranks(name, colors, papers)
    readme(papers, rank_alt)
