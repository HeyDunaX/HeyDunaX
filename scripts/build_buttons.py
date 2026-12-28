"""Draw link buttons, because GitHub underlines every text link in a README.

Used by the other scripts. Run it alone to redraw the buttons in README.md written by hand.
"""
import re
from build_figures import BOLD, ROOT, SMALL, text

THEMES = {
    "light": dict(bg="#f1f8fd", border="#d0dfea", ink="#14202c", accent="#0f74b3"),
    "dark": dict(bg="#13202f", border="#25384c", ink="#f0f6fc", accent="#48b6ea"),
}
H = 34
ICONS = {  # 24 x 24, stroked
    "code": "M8 6l-6 6 6 6M16 6l6 6-6 6", "paper": "M5 2h9l5 5v15H5zM14 2v6h5M9 13h6M9 17h6",
    "data": "M4 6c0-4 16-4 16 0v12c0 4-16 4-16 0zM4 6c0 4 16 4 16 0M4 12c0 4 16 4 16 0",
    "open": "M12 4H3v17h17v-9M13 2h9v9M22 2L10 14", "mail": "M2 4h20v16H2zM2 6l10 8 10-8",
    "globe": "M2 12a10 10 0 1 0 20 0a10 10 0 1 0-20 0M2 12h20M12 2c-6 6-6 14 0 20M12 2c6 6 6 14 0 20",
    "scholar": "M1 9l11-6 11 6-11 6zM5 11.5v6c4 4 10 4 14 0v-6",
    "orcid": "M2 12a10 10 0 1 0 20 0a10 10 0 1 0-20 0M8 10v7M8 6.6v.4M12 7v10h1.500c6 0 6-10 0-10z",
    "linkedin": "M3 3h18v18H3zM8 11v6M8 7v.4M12 17v-6M12 14c0-4 5-4 5 0v3", "edit": "M4 20l1-5L16 4l4 4L9 19z",
}
KIND = {"Code": "code", "Paper": "paper", "Data and models": "data", "Dataset": "data", "Website": "globe", "Google Scholar": "scholar",
        "ORCID": "orcid", "LinkedIn": "linkedin", "Email": "mail", "Suggest a correction": "edit"}


def button(label, href):
    """Draw both themes and return the README markup."""
    slug = "button-" + re.sub(r"\W+", "-", label.lower())
    w = round(SMALL.path(label, 14.5)[1] + 54)
    for theme, c in THEMES.items():
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {H}" width="{w}" height="{H}" role="img"><title>{label}</title>'
               f'<rect x=".75" y=".75" width="{w-1.5}" height="{H-1.5}" rx="{H/2-.75}" fill="{c["bg"]}" stroke="{c["border"]}" stroke-width="1.5"/>'
               f'<path transform="translate(15 9.200) scale(.65)" d="{ICONS[KIND.get(label, "open")]}" fill="none" stroke="{c["accent"]}" stroke-width="2.300" stroke-linecap="round" stroke-linejoin="round"/>'
               f'{text(label, 14.5, 38, 22, c["ink"])}</svg>\n')
        (ROOT / f"assets/{slug}-{theme}.svg").write_text(svg, "utf-8")
    return (f'<a href="{href}"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/{slug}-dark.svg">'
            f'<img height="{H}" src="./assets/{slug}-light.svg" alt="{label}"></picture></a>')


def row(links):
    return "<p>\n  " + "\n  ".join(button(k, v) for k, v in links.items()) + "\n</p>"


PROFILE = {"Website": "https://nhantran.id.vn/", "Google Scholar": "https://scholar.google.com/citations?user=SgZL230AAAAJ",
           "ORCID": "https://orcid.org/0009-0001-0243-3550", "LinkedIn": "https://www.linkedin.com/in/tranduynhan/", "Email": "mailto:nhantd@stu.ptit.edu.vn"}
LACVIET = {"Dataset": "https://huggingface.co/datasets/HeyDunaX/LacViet-MT", "Story, sources and licenses": "https://nhantran.id.vn/proj/lacviet.html",
           "Suggest a correction": "https://huggingface.co/datasets/HeyDunaX/LacViet-MT/discussions"}

if __name__ == "__main__":
    file = ROOT / "README.md"
    md = file.read_text("utf-8")
    for tag, links in (("profile", PROFILE), ("lacviet", LACVIET)):
        md, n = re.subn(rf"(<!-- {tag}:start -->\n).*?(<!-- {tag}:end -->)", lambda m: m[1] + row(links) + "\n" + m[2], md, flags=re.S)
        assert n == 1, tag
    file.write_text(md, "utf-8")
    print("buttons done")
