#!/usr/bin/env python3
"""Generate the Bawwab logo family as self-contained SVGs (text converted to paths).

    python3 -m venv .venv && .venv/bin/pip install fonttools uharfbuzz
    .venv/bin/python tools/brand/build.py            # writes assets/brand/*.svg

Concept: a pointed Arabic arch (the gate) with a keyhole (the policy) and, below it, the
dot of the Arabic letter ب (Bawwab = بوّاب, gatekeeper). The keyhole carries the decision
colour: allow (emerald), deny (red), audit (amber).
Fonts (outlines embedded as paths): Noto Sans Bold (OFL) for Latin, Droid Arabic Kufi Bold
(Apache-2.0) for Arabic.
"""
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parents[2] / "assets" / "brand"

# Palette (docs/brand/README.md)
INK = "#0F2A43"      # navy: primary
ALLOW = "#12A37F"    # emerald: allow / primary accent
GOLD = "#C8A24A"     # gold: the ب dot, premium accent
DENY = "#D2453B"     # red: deny state
AUDIT = "#E3A21A"    # amber: audit state
PAPER = "#F6F4EE"    # off-white background
WHITE = "#FFFFFF"

LATIN = "/usr/share/fonts/google-noto/NotoSans-Bold.ttf"
LATIN_REG = "/usr/share/fonts/google-noto/NotoSans-Regular.ttf"
ARABIC = "/usr/share/fonts/google-droid-sans-fonts/DroidKufi-Bold.ttf"


# ---------------------------------------------------------------- text -> path
def text_path(text, font_file, size, x, y, rtl=False, anchor="start", tracking=0.0):
    """Shape `text` with HarfBuzz and return (svg_path_d, width). (x, y) is the baseline."""
    blob = hb.Blob.from_file_path(font_file)
    face = hb.Face(blob)
    font = hb.Font(face)
    upem = face.upem
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    if rtl:
        buf.direction = "rtl"
    hb.shape(font, buf, {"kern": True, "liga": True})
    tt = TTFont(font_file)
    gs = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    s = size / upem
    width = sum(p.x_advance for p in buf.glyph_positions) * s + tracking * size * (len(buf.glyph_infos) - 1)
    x0 = {"start": x, "middle": x - width / 2, "end": x - width}[anchor]
    pen = SVGPathPen(gs)
    cx = 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        gx = x0 + (cx + pos.x_offset) * s
        gy = y - pos.y_offset * s
        gs[name].draw(TransformPen(pen, (s, 0, 0, -s, gx, gy)))
        cx += pos.x_advance + tracking * upem
    return pen.getCommands(), width


# ---------------------------------------------------------------- the mark
def mark(x, y, h, ink=INK, key=ALLOW, dot=GOLD, stroke=None):
    """The mark drawn into a box whose top-left is (x, y) and height h (aspect 128:140)."""
    k = h / 140.0
    sw = (stroke or 12) * k

    def P(px, py):
        return f"{x + px * k:.2f} {y + py * k:.2f}"

    arch = (f"M{P(24, 118)} V{y + 60 * k:.2f} C{P(24, 36)} {P(42, 22)} {P(64, 10)} "
            f"C{P(86, 22)} {P(104, 36)} {P(104, 60)} V{y + 118 * k:.2f}")
    keyhole = (f"M{P(58.5, 70)} L{P(54, 96)} H{x + 74 * k:.2f} L{P(69.5, 70)} "
               f"A{11 * k:.2f} {11 * k:.2f} 0 1 0 {P(58.5, 70)} Z")
    return (f'<path d="{arch}" fill="none" stroke="{ink}" stroke-width="{sw:.2f}" '
            f'stroke-linejoin="round"/>'
            f'<path d="{keyhole}" fill="{key}"/>'
            f'<circle cx="{x + 64 * k:.2f}" cy="{y + 131 * k:.2f}" r="{7.5 * k:.2f}" fill="{dot}"/>')


def svg(w, h, body, title, bg=None, rx=0):
    rect = f'<rect width="{w}" height="{h}" rx="{rx}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" '
            f'height="{h}" role="img" aria-label="{title}"><title>{title}</title>{rect}{body}</svg>\n')


def write(name, content):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(content)
    print("wrote", OUT / name)


# ---------------------------------------------------------------- variants
def build():
    # 1. Mark (colour, mono, reverse)
    write("bawwab-mark.svg", svg(128, 140, mark(0, 0, 140), "Bawwab"))
    write("bawwab-mark-mono.svg", svg(128, 140, mark(0, 0, 140, INK, INK, INK), "Bawwab"))
    write("bawwab-mark-reverse.svg",
          svg(128, 140, mark(0, 0, 140, WHITE, ALLOW, GOLD), "Bawwab", bg=INK))

    # 2. Decision states (dashboards, audit UI, status badges)
    for state, col in (("allow", ALLOW), ("deny", DENY), ("audit", AUDIT)):
        write(f"bawwab-state-{state}.svg", svg(128, 140, mark(0, 0, 140, key=col), f"Bawwab: {state}"))

    # 3. Horizontal lockup: mark | Bawwab / بوّاب
    def horizontal(fg, sub, key, dot, bg=None, name="bawwab-horizontal.svg"):
        lat, lw = text_path("Bawwab", LATIN, 96, 184, 98, tracking=-0.01)
        ar, aw = text_path("بوّاب", ARABIC, 46, 184 + lw, 158, rtl=True, anchor="end")
        w = int(184 + lw + 24)
        body = (mark(10, 10, 160, fg, key, dot) +
                f'<path d="{lat}" fill="{fg}"/><path d="{ar}" fill="{sub}"/>')
        write(name, svg(w, 180, body, "Bawwab — بوّاب", bg=bg))

    horizontal(INK, GOLD, ALLOW, GOLD)
    horizontal(WHITE, GOLD, ALLOW, GOLD, bg=INK, name="bawwab-horizontal-reverse.svg")
    horizontal(INK, INK, INK, INK, name="bawwab-horizontal-mono.svg")

    # 4. Stacked lockup
    lat, lw = text_path("Bawwab", LATIN, 64, 160, 268, anchor="middle")
    ar, aw = text_path("بوّاب", ARABIC, 38, 160, 318, rtl=True, anchor="middle")
    write("bawwab-stacked.svg",
          svg(320, 340, mark(160 - 64 * 1.4, 16, 140 * 1.4) + f'<path d="{lat}" fill="{INK}"/>'
              f'<path d="{ar}" fill="{GOLD}"/>', "Bawwab — بوّاب"))

    # 5. Arabic-first lockup (Arabic RTL: mark on the right)
    ar, aw = text_path("بوّاب", ARABIC, 104, 0, 120, rtl=True)
    w = int(aw + 40 + 150)
    ar, _ = text_path("بوّاب", ARABIC, 104, 20, 120, rtl=True)
    write("bawwab-horizontal-ar.svg",
          svg(w, 180, f'<path d="{ar}" fill="{INK}"/>' + mark(w - 150, 10, 160), "بوّاب"))

    # 6. App icon + favicon
    write("bawwab-app-icon.svg",
          svg(512, 512, mark(116, 96, 320, WHITE, ALLOW, GOLD, stroke=13), "Bawwab", bg=INK, rx=112))
    write("favicon.svg",
          svg(32, 32, mark(4.5, 2.5, 27, WHITE, ALLOW, GOLD, stroke=17), "Bawwab", bg=INK, rx=7))

    # 7. Component badges: mark + component name
    for comp in ("provider", "ctl", "auditd", "agent"):
        label = "bawwabctl" if comp == "ctl" else f"bawwab-{comp}"
        t, tw = text_path(label, LATIN, 40, 78, 52)
        w = int(78 + tw + 22)
        body = mark(14, 10, 56) + f'<path d="{t}" fill="{INK}"/>'
        write(f"badge-{label}.svg", svg(w, 76, body, label, bg=PAPER, rx=14))

    # 8. GitHub social preview (1280x640)
    lat, lw = text_path("Bawwab", LATIN, 132, 520, 300)
    ar, _ = text_path("بوّاب", ARABIC, 64, 520 + lw, 390, rtl=True, anchor="end")
    tag, _ = text_path("Crypto policy, enforced at the gate.", LATIN_REG, 40, 520, 470)
    tag2, _ = text_path("OpenSSL 3 · Java · NCA · SAMA · CBE", LATIN_REG, 30, 520, 520)
    body = (mark(140, 140, 360, WHITE, ALLOW, GOLD) +
            f'<path d="{lat}" fill="{WHITE}"/><path d="{ar}" fill="{GOLD}"/>'
            f'<path d="{tag}" fill="{WHITE}" fill-opacity="0.92"/>'
            f'<path d="{tag2}" fill="{ALLOW}"/>')
    write("social-preview.svg", svg(1280, 640, body, "Bawwab — crypto policy at the gate", bg=INK))


if __name__ == "__main__":
    build()
