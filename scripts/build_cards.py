"""Draw the project cards from scripts/projects.json and write them into README.md.

Keep projects.json in step with the repositories pinned on the GitHub profile.
GitHub links a whole image, so each card is one top image plus one image per button.
They share an outline and read as a single card. Only the cover moves; text stays still.
"""
import json, re
from build_figures import BOLD, ROOT, SMALL, text, wrap

W, COVER, TOP, FOOT, X = 630, 200, 392, 82, 30
THEMES = {  # the hero's colours, with a light counterpart
    "light": dict(bg="#ffffff", cover="#f1f8fd", cover2="#dceffa", border="#d0dfea", ink="#14202c", muted="#52606d",
                  accent="#0f74b3", soft="#8dcff3", blue="#27517a", button="#f1f8fd"),
    "dark": dict(bg="#0f141b", cover="#13263b", cover2="#0f1a27", border="#212a35", ink="#f0f6fc", muted="#9aa7b4",
                 accent="#48b6ea", soft="#27517a", blue="#8dcff3", button="#13202f"),
}
EASE = "cubic-bezier(.65,0,.2,1)"


def cover_morphel(c):
    parts, tones = ["ev", "ler", "imiz", "de"], [c["accent"], c["ink"], c["blue"], c["accent"]]
    size, gap = 66, 26
    widths = [BOLD.path(p, size)[1] for p in parts]
    total, body = sum(widths), []
    x = (W - total) / 2
    for k, (p, w, col) in enumerate(zip(parts, widths, tones)):
        dx = (k - 1.5) * gap
        body.append(f'<g class="m" style="--x:{dx:.0f}px">{text(p, size, x, 116, col, BOLD)}'
                    f'<rect class="u" x="{x+2:.1f}" y="142" width="{w-4:.1f}" height="4" rx="2" fill="{col}"/></g>')
        x += w
    return body, (".m{transform:translateX(var(--x))}",
                  f".m{{animation:cut 9s {EASE} -3s infinite}}.u{{animation:line 9s {EASE} -3s infinite}}"
                  "@keyframes cut{0%,12%,100%{transform:none}28%,88%{transform:translateX(var(--x))}}"
                  "@keyframes line{0%,18%,94%,100%{opacity:0}32%,86%{opacity:1}}")


def cover_clrr(c):
    x0, dx, body = 57, 43, []
    for i in range(13):
        x = x0 + i * dx
        body.append(f'<rect class="l" style="animation-delay:{i*.3-6:.1f}s" x="{x-5}" y="118" width="10" height="50" rx="5" fill="{c["blue"]}"/>')
        if i >= 2:
            a = x - 2 * dx
            d = f'M{a} 106C{a+10} 34 {x-10} 34 {x} 106'
            body.append(f'<path d="{d}" fill="none" stroke="{c["soft"]}" stroke-width="2"/>'
                        f'<path class="a" pathLength="100" opacity="0" style="animation-delay:{(i-2)*.3-6:.1f}s" d="{d}" fill="none" stroke="{c["accent"]}" stroke-width="4" stroke-linecap="round"/>')
    return body, ("", ".l{animation:lay 6s linear infinite}.a{stroke-dasharray:24 200;animation:hop 6s linear infinite}"
                  "@keyframes lay{0%,30%,100%{opacity:.4}4%,10%{opacity:1}}"
                  "@keyframes hop{0%{opacity:1;stroke-dashoffset:24}10%{opacity:1;stroke-dashoffset:-100}10.1%,100%{opacity:0;stroke-dashoffset:-100}}")


COVERS = dict(morphel=cover_morphel, clrr=cover_clrr)
ICONS = {
    "Code": "M8 6l-6 6 6 6M16 6l6 6-6 6", "Paper": "M5 2h9l5 5v15H5zM14 2v6h5M9 13h6M9 17h6",
    "Dataset": "M4 6c0-4 16-4 16 0v12c0 4-16 4-16 0zM4 6c0 4 16 4 16 0M4 12c0 4 16 4 16 0",
    "open": "M12 4H3v17h17v-9M13 2h9v9M22 2L10 14",
}
ICONS["Data"] = ICONS["Dataset"]


def save(name, theme, w, h, title, body, css=("", "")):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img"><title>{title}</title>'
           f'<style>{css[0]}@media (prefers-reduced-motion:no-preference){{{css[1]}}}</style>{"".join(body)}</svg>\n')
    (ROOT / f"assets/{name}-{theme}.svg").write_text(svg, "utf-8")


def outline(c, x, y, h):
    return f'<rect x="{x}" y="{y}" width="{W-2}" height="{h}" rx="18" fill="{c["bg"]}" stroke="{c["border"]}" stroke-width="2"/>'


def top(p, theme, c):
    art, css = COVERS[p["id"]](c)
    body = [outline(c, 1, 1, TOP + 60),
            f'<defs><linearGradient id="g" x2=".6" y2="1"><stop stop-color="{c["cover"]}"/><stop offset="1" stop-color="{c["cover2"]}"/></linearGradient></defs>'
            f'<path d="M2 {COVER}V19A17 17 0 0 1 19 2H{W-19}A17 17 0 0 1 {W-2} 19V{COVER}z" fill="url(#g)"/>', *art,
            text(p["name"], 27, X, COVER + 47, c["ink"], BOLD)]
    lines = wrap(p["finding"], SMALL, 19, W - 2 * X)
    assert len(lines) <= 2, f"shorten the finding for {p['name']}"
    body += [text(s, 19, X, COVER + 80 + i * 26, c["muted"]) for i, s in enumerate(lines)]
    for i, (k, v) in enumerate(p["rows"]):
        y = COVER + 150 + i * 29
        body += [text(k, 17, X, y, c["accent"]), text(v, 17, X + 92, y, c["ink"])]
    save(f"project-{p['id']}", theme, W, TOP, p["name"], body, css)


def split(p):
    """Width of the left button image: it ends right after the first button."""
    return round(X + SMALL.path(p["links"][0][0], 18)[1] + 66 + 6)


def button(p, i, theme, c):
    """Two images side by side finish the card, so each button has its own link."""
    cut = split(p)
    w = cut if i == 0 else W - cut
    body = [outline(c, 1 if i == 0 else 1 - cut, -60, FOOT + 58)]
    label = p["links"][i][0] if i < len(p["links"]) else ""
    if label:
        x, wide = (X if i == 0 else 6), SMALL.path(label, 18)[1] + 66
        body += [f'<rect x="{x}" y="8" width="{wide:.1f}" height="46" rx="23" fill="{c["button"]}" stroke="{c["border"]}" stroke-width="1.5"/>',
                 f'<path transform="translate({x+18} 21.5) scale(.8)" d="{ICONS.get(label, ICONS["open"])}" fill="none" stroke="{c["accent"]}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
                 text(label, 18, x + 46, 37, c["ink"])]
    save(f"project-{p['id']}-{i+1}", theme, w, FOOT, f"{p['name']}: {label}" if label else p["name"], body)


def picture(name, width, alt, href=None):
    img = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/{name}-dark.svg">'
           f'<img align="top" width="{width}%" src="./assets/{name}-light.svg" alt="{alt}"></picture>')
    return f'<a href="{href}">{img}</a>' if href else img


def main():
    projects = json.loads((ROOT / "scripts/projects.json").read_text("utf-8"))
    for theme, c in THEMES.items():
        for p in projects:
            top(p, theme, c)
            for i in range(2):
                button(p, i, theme, c)
    out = []
    for k in range(0, len(projects), 2):
        pair = projects[k:k + 2]
        tops = [picture(f"project-{p['id']}", 49, f"{p['name']}. {p['finding']} " + " ".join(f"{a}: {b}." for a, b in p["rows"])
                        + f" Cover: {p['alt_cover']}.", p["links"][0][1]) for p in pair]
        # no whitespace between the two halves of one card
        feet = ["".join(picture(f"project-{p['id']}-{i+1}", round(49 * (split(p) if i == 0 else W - split(p)) / W, 3), f"{p['name']}: {p['links'][i][0]}" if i < len(p["links"]) else "",
                                p["links"][i][1] if i < len(p["links"]) else None) for i in range(2)) for p in pair]
        out.append("<p>\n  " + "\n  ".join(tops) + "<br>\n  " + " ".join(feet) + "\n</p>")
    file = ROOT / "README.md"
    md, hits = re.subn(r"(<!-- projects:start.*?-->\n).*?(<!-- projects:end -->)",
                       lambda m: m[1] + "\n" + "\n\n".join(out) + "\n\n" + m[2], file.read_text("utf-8"), flags=re.S)
    assert hits == 1, "projects markers missing in README.md"
    file.write_text(md, "utf-8")
    missing = [f for f in re.findall(r"\./(assets/[\w.-]+)", md) if not (ROOT / f).exists()]
    assert not missing, missing
    print(len(projects), "projects")


if __name__ == "__main__":
    main()
