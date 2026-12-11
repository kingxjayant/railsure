#!/usr/bin/env python3
"""Create print-kit/RailSure_Bottle_Body_Labels_A4_100pct.pdf

Wrap-around bottle body labels for 1 L blue-cap bottles (Aquafina / Kinley /
Bailley): 4+ labels per print run at EXACTLY 225 mm x 60 mm, 100% scale, on
A4 landscape sheets (3 labels per sheet x 2 sheets = 6 labels — the layout the
user selected; 4 x 225x60 cannot fit on one A4 at 100%).

Design matches the hero bottle photo: rail-blue body, white wave banner under
a bold RailSure wordmark, emerald shield, PACKAGED DRINKING WATER,
MRP Rs 14-15 * 1 LITRE, subtle DEMO PROTOTYPE side note and a 10 mm
glue-overlap tab on the right edge. Thin crop marks at every label corner.
"""
import os
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor, white, Color
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "print-kit", "RailSure_Bottle_Body_Labels_A4_100pct.pdf")
FDIR = os.path.join(REPO, "tools", "fonts")

pdfmetrics.registerFont(TTFont("Archivo-Bold", os.path.join(FDIR, "Archivo-Bold.ttf")))

MM = 72.0 / 25.4
W, H = landscape(A4)            # 841.89 x 595.28 pt (297 x 210 mm)

LBL_W = 225 * MM                # 637.80 pt exact
LBL_H = 60 * MM                 # 170.08 pt exact
TAB_W = 10 * MM                 # 70.87 pt glue-overlap tab (inside 225)
FACE_W = LBL_W - TAB_W          # 215 mm printable face

GAP_Y = 8 * MM                  # vertical gap between labels (crop-mark room)
MARGIN_X = (W - LBL_W) / 2.0
MARGIN_Y = (H - (3 * LBL_H + 2 * GAP_Y)) / 2.0

RAIL_BLUE = HexColor("#0D5BA6")
RAIL_BLUE_DK = HexColor("#094A87")
EMERALD = HexColor("#10B981")
CROP = HexColor("#475569")
TAB_TINT = white                # tab is same blue; dashed line marks it


def mm(v):
    return v * MM


def tracked(c, x, y, text, font, size, color, tracking, align="left"):
    """Draw text with extra letter-spacing (align: left|center)."""
    c.setFont(font, size)
    c.setFillColor(color)
    widths = [pdfmetrics.stringWidth(ch, font, size) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    if align == "center":
        x -= total / 2.0
    for ch, wch in zip(text, widths):
        c.drawString(x, y, ch)
        x += wch + tracking
    return total


def shield(c, cx, cy, w, h):
    """Emerald shield with white check, centered on (cx, cy)."""
    c.setFillColor(EMERALD)
    c.setStrokeColor(EMERALD)
    p = c.beginPath()
    r = w / 2.0
    top = cy + h / 2.0
    bot = cy - h / 2.0
    p.moveTo(cx - r, top - r * 0.35)
    p.curveTo(cx - r, top + r * 0.45, cx + r, top + r * 0.45, cx + r, top - r * 0.35)
    p.lineTo(cx + r, cy - h * 0.05)
    p.curveTo(cx + r, bot + h * 0.18, cx + r * 0.45, bot + h * 0.05, cx, bot)
    p.curveTo(cx - r * 0.45, bot + h * 0.05, cx - r, bot + h * 0.18, cx - r, cy - h * 0.05)
    p.close()
    c.drawPath(p, stroke=0, fill=1)
    # check mark
    c.setStrokeColor(white)
    c.setLineWidth(max(1.4, w * 0.13))
    c.setLineCap(1)
    c.setLineJoin(1)
    q = c.beginPath()
    q.moveTo(cx - r * 0.42, cy + h * 0.02)
    q.lineTo(cx - r * 0.10, cy - h * 0.26)
    q.lineTo(cx + r * 0.50, cy + h * 0.26)
    c.drawPath(q, stroke=1, fill=0)


def wave(c, x0, x1, y_mid, amp, thick):
    """White wave ribbon (banner) from x0..x1 around y_mid."""
    w = x1 - x0
    # top edge: down-up cubic sweep; bottom edge = top - thick
    p = c.beginPath()
    p.moveTo(x0, y_mid)
    p.curveTo(x0 + w * 0.28, y_mid - amp * 1.9,
              x0 + w * 0.60, y_mid + amp * 1.9,
              x1, y_mid - amp * 0.4)
    p.lineTo(x1, y_mid - amp * 0.4 - thick)
    p.curveTo(x0 + w * 0.60, y_mid + amp * 1.9 - thick,
              x0 + w * 0.28, y_mid - amp * 1.9 - thick,
              x0, y_mid - thick)
    p.close()
    c.setFillColor(white)
    c.drawPath(p, stroke=0, fill=1)
    # thin echo wave below
    p2 = c.beginPath()
    yb = y_mid - thick - mm(3.4)
    p2.moveTo(x0 + mm(6), yb)
    p2.curveTo(x0 + mm(6) + w * 0.28, yb - amp * 1.5,
               x0 + mm(6) + w * 0.60, yb + amp * 1.5,
               x1 - mm(10), yb - amp * 0.3)
    c.setStrokeColor(Color(1, 1, 1, alpha=0.55))
    c.setLineWidth(mm(0.7))
    c.drawPath(p2, stroke=1, fill=0)


def crop_marks(c, lx, ly):
    """8 thin crop marks around the label corners."""
    off, length = mm(1.5), mm(4.5)
    c.setStrokeColor(CROP)
    c.setLineWidth(0.3)
    corners = [(lx, ly, -1, -1), (lx + LBL_W, ly, 1, -1),
               (lx, ly + LBL_H, -1, 1), (lx + LBL_W, ly + LBL_H, 1, 1)]
    for cx, cy, sx, sy in corners:
        # horizontal mark (extends left/right along the trim line)
        x_a = cx + sx * off
        x_b = cx + sx * (off + length)
        c.line(min(x_a, x_b), cy, max(x_a, x_b), cy)
        # vertical mark (extends up/down along the trim line)
        y_a = cy + sy * off
        y_b = cy + sy * (off + length)
        c.line(cx, min(y_a, y_b), cx, max(y_a, y_b))


def label(c, lx, ly):
    # body: rail-blue with slightly darker left vignette strip
    c.setFillColor(RAIL_BLUE)
    c.rect(lx, ly, LBL_W, LBL_H, stroke=0, fill=1)
    c.setFillColor(RAIL_BLUE_DK)
    c.rect(lx, ly, mm(9), LBL_H, stroke=0, fill=1)

    # emerald shield + bold RailSure wordmark
    shield(c, lx + mm(17.5), ly + mm(40.5), mm(12.5), mm(14))
    c.setFont("Archivo-Bold", 37)
    c.setFillColor(white)
    c.drawString(lx + mm(30), ly + mm(34.5), "RailSure")

    # white wave banner under the wordmark
    wave(c, lx + mm(30), lx + mm(175), ly + mm(29.5), mm(2.0), mm(3.6))

    # sub lines
    tracked(c, lx + mm(30), ly + mm(17.0), "PACKAGED DRINKING WATER",
            "Helvetica-Bold", 7.6, white, 1.5)
    c.setFont("Helvetica-Bold", 7.2)
    c.setFillColor(white)
    c.drawString(lx + mm(30), ly + mm(9.6), "MRP Rs 14\u201315  \u2022  1 LITRE")

    # subtle rotated side note (just left of the glue tab)
    c.saveState()
    c.translate(lx + mm(209.5), ly + mm(30))
    c.rotate(90)
    c.setFont("Helvetica", 5.4)
    c.setFillColor(Color(1, 1, 1, alpha=0.62))
    tracked(c, 0, 0, "DEMO PROTOTYPE \u2014 SBI YOUTH IDEATHON 2026",
            "Helvetica", 5.4, Color(1, 1, 1, alpha=0.62), 0.5, align="center")
    c.restoreState()

    # 10 mm glue-overlap tab on the right edge
    c.saveState()
    c.setDash(4, 3)
    c.setStrokeColor(Color(1, 1, 1, alpha=0.75))
    c.setLineWidth(0.7)
    c.line(lx + FACE_W, ly + mm(2), lx + FACE_W, ly + LBL_H - mm(2))
    c.restoreState()
    c.saveState()
    c.translate(lx + FACE_W + TAB_W / 2.0, ly + mm(30))
    c.rotate(90)
    c.setFont("Helvetica-Bold", 4.6)
    tracked(c, 0, 0, "GLUE TAB \u2014 10 mm OVERLAP", "Helvetica-Bold", 4.6,
            Color(1, 1, 1, alpha=0.66), 0.6, align="center")
    c.restoreState()

    crop_marks(c, lx, ly)


def build():
    c = canvas.Canvas(OUT, pagesize=(W, H))
    c.setTitle("RailSure Bottle Body Labels A4 100% (225 x 60 mm)")
    c.setAuthor("Jayant Kumar")
    for page in range(2):                      # 2 sheets x 3 labels = 6 labels
        c.setFillColor(white)
        c.rect(0, 0, W, H, stroke=0, fill=1)
        for row in range(3):
            lx = MARGIN_X
            ly = MARGIN_Y + row * (LBL_H + GAP_Y)
            label(c, lx, ly)
        c.showPage()
    c.save()
    print("wrote", OUT)
    print(f"label {LBL_W/MM:.1f} x {LBL_H/MM:.1f} mm, tab {TAB_W/MM:.1f} mm, "
          f"page {W/MM:.0f} x {H/MM:.0f} mm, margins x={MARGIN_X/MM:.1f} "
          f"y={MARGIN_Y/MM:.1f} mm")


if __name__ == "__main__":
    build()
