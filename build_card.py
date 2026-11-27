"""Builds dark_mode.svg and light_mode.svg from ascii-art.txt and info.txt.

You normally don't run this yourself: the GitHub Action in
.github/workflows/build-card.yml runs it whenever either text file changes.
To try it locally: python3 build_card.py
"""
from xml.sax.saxutils import escape

ART_FILE = "ascii-art.txt"
INFO_FILE = "info.txt"
RAMP = "`‹¯*l‡3ü6ÇÞGgÅÆ"   # lightest -> densest; used to invert the art for dark mode
MARGIN_ROWS = 3             # plain rows kept above and below the drawing
MIN_INFO_WIDTH = 60         # minimum width of the info column, in characters

THEMES = {
    "dark":  dict(bg="#0d1117", border="#30363d", art="#c9d1d9", key="#ffa657",
                  value="#a5d6ff", dots="#484f58", text="#c9d1d9", invert=True),
    "light": dict(bg="#f6f8fa", border="#d0d7de", art="#24292f", key="#953800",
                  value="#0a3069", dots="#afb8c1", text="#24292f", invert=False),
}

FONT = 12          # px
CH = FONT * 0.6    # width of one monospace character
LH = 14            # line height
PAD = 24
GAP = 4 * CH


def load_info():
    """Returns the title and a list of ("kv", key, value) / ("blank",) / ("section", title)."""
    lines = [l.rstrip() for l in open(INFO_FILE, encoding="utf-8").read().splitlines()]
    lines = [l for l in lines if not l.lstrip().startswith("#")]
    while lines and not lines[0].strip():
        lines.pop(0)
    title, items = lines[0].strip(), []
    for l in lines[1:]:
        if not l.strip():
            if items and items[-1] != ("blank",):
                items.append(("blank",))
        elif l.startswith("=="):
            items.append(("section", l.lstrip("= ").strip()))
        elif ":" in l:
            k, v = l.split(":", 1)
            items.append(("kv", k.strip(), v.strip()))
        else:
            items.append(("kv", l.strip(), ""))
    while items and items[-1] == ("blank",):
        items.pop()
    if items and items[0] == ("blank",):
        items.pop(0)
    return title, items


def load_art(invert):
    rows = [r.rstrip("\n") for r in open(ART_FILE, encoding="utf-8").read().split("\n")]
    rows = [r for r in rows if r.strip()]
    width = max(len(r) for r in rows)
    rows = [r.ljust(width) for r in rows]
    # Trim plain background rows (one repeated character) at the top and bottom,
    # keeping a few as margin, so any drawing size works without editing code.
    detailed = [i for i, r in enumerate(rows) if len(set(r)) > 1]
    if detailed:
        rows = rows[max(0, detailed[0] - MARGIN_ROWS): detailed[-1] + MARGIN_ROWS + 1]
    if invert:  # on a dark background dense characters look bright, so flip the ramp
        flip = {c: RAMP[len(RAMP) - 1 - i] for i, c in enumerate(RAMP)}
        rows = ["".join(flip.get(c, c) for c in r) for r in rows]
    return rows


def render_items(title, items, width, t):
    out = [f'<tspan fill="{t["key"]}" font-weight="bold">{escape(title)}</tspan>',
           f'<tspan fill="{t["dots"]}">{"—" * width}</tspan>']
    for item in items:
        if item[0] == "blank":
            out.append("")
        elif item[0] == "section":
            name = item[1]
            bar = "—" * max(2, width - len(name) - 3)
            out.append(f'<tspan fill="{t["dots"]}">— </tspan><tspan fill="{t["text"]}" '
                       f'font-weight="bold">{escape(name)}</tspan><tspan fill="{t["dots"]}"> {bar}</tspan>')
        else:
            _, k, v = item
            dots = "." * max(2, width - len(k) - len(v) - 3)
            out.append(f'<tspan fill="{t["key"]}">{escape(k)}</tspan><tspan fill="{t["dots"]}">: {dots} </tspan>'
                       f'<tspan fill="{t["value"]}">{escape(v)}</tspan>')
    return out


def build(name, t):
    art = load_art(t["invert"])
    title, items = load_info()
    longest = max([len(title)] + [len(i[1]) + len(i[2]) + 5 for i in items if i[0] == "kv"])
    info_w = max(MIN_INFO_WIDTH, longest)
    lines = render_items(title, items, info_w, t)

    art_w = len(art[0]) * CH
    rows = max(len(art), len(lines))
    width = PAD * 2 + art_w + GAP + info_w * CH
    height = PAD * 2 + rows * LH
    art_y0 = PAD + (rows - len(art)) * LH / 2
    info_y0 = PAD + (rows - len(lines)) * LH / 2
    info_x = PAD + art_w + GAP

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
           f'viewBox="0 0 {width:.0f} {height:.0f}" font-family="ui-monospace, SFMono-Regular, '
           f'Consolas, \'Liberation Mono\', Menlo, monospace" font-size="{FONT}px">',
           f'<rect x="0.5" y="0.5" width="{width - 1:.0f}" height="{height - 1:.0f}" rx="12" '
           f'fill="{t["bg"]}" stroke="{t["border"]}"/>',
           f'<g fill="{t["art"]}" xml:space="preserve">']
    for i, row in enumerate(art):
        # textLength keeps the columns aligned even if a fallback font draws a character wider
        out.append(f'<text x="{PAD}" y="{art_y0 + (i + 1) * LH - 3:.1f}" textLength="{art_w:.1f}" '
                   f'lengthAdjust="spacingAndGlyphs">{escape(row)}</text>')
    out.append('</g><g xml:space="preserve">')
    for i, line in enumerate(lines):
        if line:
            out.append(f'<text x="{info_x:.1f}" y="{info_y0 + (i + 1) * LH - 3:.1f}">{line}</text>')
    out.append("</g></svg>")
    with open(f"{name}_mode.svg", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    for theme, colors in THEMES.items():
        build(theme, colors)
    print("Built dark_mode.svg and light_mode.svg")
