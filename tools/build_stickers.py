#!/usr/bin/env python3
"""Rebuild print-kit/BridgeSeal_Stickers_A4_100pct.pdf.

Upgrades vs the previous kit:
  * outer BridgeSeal strip exactly 28 mm wide, full deep-navy #0B1E38 look
    matched to the hero bottle image (RAILSURE cap tab, red dashed tear line
    with the joint label clear of the line, bold BRIDGE-SEAL + TEAR TO VERIFY
    down the neck, red DO-NOT-BUY band) — no VOID watermark on the intact strip
  * inner UNDERLAYER QR card strictly 22 mm wide (hides 100% under the strip)
  * underlayer copy: "Scan with any phone camera"
  * strict GREEN / RED verdict system, Unit 17 = ROUTE MISMATCH * RED, zero amber
  * keeps the 50 mm calibration bar and all 20 QRs decoding to
    https://kingxjayant.github.io/railsure/?code=RS26-RNC-XXXX
"""
import os
import segno
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from reportlab.pdfgen import canvas

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "print-kit", "BridgeSeal_Stickers_A4_100pct.pdf")

W, H = A4                     # 595.27 x 841.89 pt
MM = 72.0 / 25.4

NAVY = HexColor("#0B1E38")
RED = HexColor("#DC2626")
GREEN = HexColor("#16A34A")
GRAY = HexColor("#64748B")
SLATE = HexColor("#334155")
LIGHT = HexColor("#E2E8F0")

# ---- unit geometry (all exact) ---------------------------------------------
UNIT_W = 60 * MM              # 169.29 pt outer cut card
UNIT_H = 74 * MM              # 209.76 pt
STRIP_W = 28 * MM             # 79.37  pt  <- spec: 28 mm
STRIP_H = 60 * MM             # 170.08 pt
UL_W = 22 * MM                # 62.36  pt  <- spec: 22 mm  (< 28 mm strip)
UL_H = 60 * MM
PAD = 2.4 * MM                # outer -> strip / underlayer side margin
GAP = UNIT_W - 2 * PAD - STRIP_W - UL_W   # exactly 5 mm, both pads equal
STRIP_OFF = 9.1               # strip bottom offset inside unit (pt)
TOP_ZONE = UNIT_H - STRIP_OFF - STRIP_H   # 30.6 pt unit-label / badge zone

COL_GAP = 34.0
COL1 = (W - (2 * UNIT_W + COL_GAP)) / 2.0
COL2 = COL1 + UNIT_W + COL_GAP

BAR_X, BAR_W, BAR_H = 34.0, W - 68.0, 18.1
ROW_TOPS = {                  # pymupdf-style top anchors per page
    0: [124.7, 340.2, 555.6],
    1: [124.7, 340.2, 555.6],
    2: [116.2, 331.7, 565.8],
    3: [107.7],
}

UNITS = {
    0: [(1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1)],
    1: [(7, 1), (8, 1), (9, 1), (10, 1), (11, 1), (12, 1)],
    2: [(13, 2), (14, 2), (15, 2), (16, 2), (17, 3), (18, 4)],
    3: [(19, 5), (20, 5)],
}
BADGES = {
    1: ("GENUINE \u2022 GREEN", GREEN),
    2: ("CLONED \u2022 RED", RED),
    3: ("ROUTE MISMATCH \u2022 RED", RED),
    4: ("RECALLED \u2022 RED", RED),
    5: ("DIRECT-PRINT \u2022 OFFLINE", NAVY),
}

TITLES = [
    "PAGE 1 of 4  \u2014  SECTION A (1/2)  \u2022  DEMO BOTTLE 1  \u2022  GENUINE FRESH",
    "PAGE 2 of 4  \u2014  SECTION A (2/2)  \u2022  DEMO BOTTLE 1  \u2022  GENUINE FRESH",
    "PAGE 3 of 4  \u2014  SECTIONS B & C  \u2022  DEMO BOTTLE 2 (RED ALERT)  \u2022  ROUTE MISMATCH & RECALL",
    "PAGE 4 of 4  \u2014  SECTION D  \u2022  DIRECT-PRINT / OFFLINE  \u2022  PRINT NOTES",
]
# bar texts: (bottom_y, fill, text)
BARS = {
    0: [(746.99, GREEN, "GENUINE FRESH \u2014 GREEN on first open \u2022 instant RED on re-scan")],
    1: [(746.99, GREEN, "GENUINE FRESH (cont.) \u2014 keep 2\u20133 sealed spares for jury re-scans")],
    2: [(746.99, RED, "SECTION B \u2014 PRE-SCANNED REFILL / CLONE  \u2022  instant RED ALERT on scan"),
        (283.49, RED, "SECTION C \u2014 0017 ROUTE MISMATCH (RED)  \u2022  0018 RECALLED BATCH (RED)")],
    3: [(746.99, NAVY, "SECTION D \u2014 DIRECT-PRINT DEMO  \u2022  verify via manual serial, works offline")],
}

NOTES = [
    "1.  Paper: A4 matte adhesive sticker paper, 135\u2013170 gsm. Glossy also fine.",
    "2.  In the print dialog: A4, Margins = None/Default, Scale = 100% (Actual Size). Never \u201cFit to Page\u201d.",
    "3.  After printing, lay a ruler on the 50 mm bar at the foot of each page \u2014 it must read exactly 50 mm. If not, reprint with scaling fixed.",
    "4.  Cut along the outer dashed border of each unit. Keep each matched pair together (strip + QR card).",
    "5.  QR underlayer goes on the FRONT of the neck, just under the cap ring; the strip bridges cap skirt to neck \u2014 red dashed line exactly on the cap\u2013neck joint.",
    "6.  The outer strip carries NO serial on purpose \u2014 both QR and serial sit under the strip. Nobody can read the code externally to pre-lock an unopened bottle.",
    "7.  Make 3\u20134 tiny micro-slits (craft-knife tip) along the tear line so the strip tears cleanly during the live jury demo.",
    "8.  Serial to Bottle map: Bottle #1 = 0001 (fresh)  \u2022  Bottle #2 = 0013 (pre-scanned RED)  \u2022  Bottle #3 = 0019 (Direct-Print).",
    "9.  Print 1 spare set of units 1\u20133 as pocket backups for re-scans and handling mishaps at the stall.",
]
NOTES_CLOSE = ("EVERY QR ENCODES THE LIVE PORTAL \u2014 judges scan with any phone camera, "
               "no app required.")

URL = "https://kingxjayant.github.io/railsure/?code=RS26-RNC-{:04d}"


def t(c, x, y, s, font="Helvetica", size=8, color=NAVY, align="left"):
    c.setFont(font, size)
    c.setFillColor(color)
    if align == "left":
        c.drawString(x, y, s)
    elif align == "center":
        c.drawCentredString(x, y, s)
    else:
        c.drawRightString(x, y, s)


def sw(s, font, size):
    from reportlab.pdfbase.pdfmetrics import stringWidth
    return stringWidth(s, font, size)


def shield(c, cx, cy, r):
    c.setFillColor(GREEN)
    c.setStrokeColor(GREEN)
    c.circle(cx, cy, r, stroke=0, fill=1)
    c.setStrokeColor(white)
    c.setLineWidth(max(1.1, r * 0.24))
    c.setLineCap(1)
    p = c.beginPath()
    p.moveTo(cx - r * 0.45, cy + r * 0.02)
    p.lineTo(cx - r * 0.12, cy - r * 0.34)
    p.lineTo(cx + r * 0.5, cy + r * 0.4)
    c.drawPath(p, stroke=1, fill=0)


def header(c, page_no):
    c.setFillColor(NAVY)
    c.rect(0, H - 48.2, W, 48.2, stroke=0, fill=1)
    shield(c, 46, H - 24, 9.5)
    t(c, 62.4, H - 34.1, "RAILSURE", "Helvetica-Bold", 19.5, white)
    t(c, 62.4, H - 43.1, "2-LAYER ANTI-TAMPER SECURITY FOR PACKAGED DRINKING WATER",
      "Helvetica", 7.4, LIGHT)
    # red PRINT AT 100% badge
    c.setFillColor(RED)
    c.roundRect(W - 34 - 107.7, H - 38.0, 107.7, 26.9, 4, stroke=0, fill=1)
    t(c, W - 34 - 107.7 / 2, H - 25.5, "PRINT AT 100%", "Helvetica-Bold", 7.4, white, "center")
    t(c, W - 34 - 107.7 / 2, H - 34.0, "DO NOT SCALE TO FIT", "Helvetica-Bold", 7.4, white, "center")
    # page title
    t(c, 34, H - 68.4, TITLES[page_no], "Helvetica-Bold", 9.6, NAVY)


def section_bars(c, page_no):
    for y, fill, text in BARS[page_no]:
        c.setFillColor(fill)
        c.roundRect(BAR_X, y, BAR_W, BAR_H, 4.5, stroke=0, fill=1)
        t(c, W / 2, y + 5.9, text, "Helvetica-Bold", 7.6, white, "center")


def footer(c, page_no):
    # 50 mm calibration bar
    x0, y0 = 34.0, 40.0
    c.setStrokeColor(NAVY)
    c.setLineWidth(1.1)
    c.line(x0, y0, x0 + 50 * MM, y0)
    c.setLineWidth(1.0)
    for i in range(0, 51, 5):
        x = x0 + i * MM
        h = 5.0 if i % 10 == 0 else 3.0
        c.line(x, y0, x, y0 + h)
        if i % 10 == 0:
            t(c, x, y0 + 7.5, str(i), "Helvetica-Bold", 5.6, NAVY, "center")
    t(c, x0, y0 - 12.5, "50 mm CALIBRATION \u2014 must measure exactly 50 mm",
      "Helvetica-Bold", 6.8, NAVY)
    t(c, W / 2, y0 - 12.5, "RailSure BridgeSeal Kit  \u2022  SBI Youth Ideathon 2026",
      "Helvetica", 6.8, GRAY, "center")
    t(c, W - 34, y0 - 4.0, f"Page {page_no + 1} / 4", "Helvetica-Bold", 6.8, NAVY, "right")
    t(c, W - 34, y0 - 12.5, "QRs decode to https://kingxjayant.github.io/railsure",
      "Helvetica", 6.8, GRAY, "right")


def draw_qr(c, url, x, y, size):
    qr = segno.make(url, error="m")
    m = qr.matrix
    n = len(m)
    mod = size / n
    c.setFillColor(NAVY)
    c.setStrokeColor(NAVY)
    c.setLineWidth(0)
    for r in range(n):
        row = m[r]
        col = 0
        while col < n:
            if row[col]:
                run = 1
                while col + run < n and row[col + run]:
                    run += 1
                c.rect(x + col * mod, y + size - (r + 1) * mod,
                       run * mod + 0.02, mod + 0.02, stroke=0, fill=1)
                col += run
            else:
                col += 1


def draw_strip(c, sx, sy):
    """28 x 60 mm deep-navy BridgeSeal strip. y = bottom edge."""
    c.setFillColor(NAVY)
    c.roundRect(sx, sy, STRIP_W, STRIP_H, 3.5, stroke=0, fill=1)
    cx = sx + STRIP_W / 2

    def yt(mm):                    # y for a mm offset from strip top
        return sy + STRIP_H - mm * MM

    # cap tab header: shield + RAILSURE
    shield(c, sx + 9.5, yt(5.6), 4.6)
    t(c, sx + 17.5, yt(7.6), "RAILSURE", "Helvetica-Bold", 9.6, white)
    # cap tab zone
    t(c, cx, yt(13.4), "C A P   T A B", "Helvetica-Bold", 4.4, LIGHT, "center")
    # triangle + CAP
    cap_txt = "CAP"
    cw = sw(cap_txt, "Helvetica-Bold", 8.8)
    tw_ = 8.0
    x_start = cx - (tw_ + 2.5 + cw) / 2
    p = c.beginPath()
    p.moveTo(x_start + tw_ / 2, yt(15.4))     # apex up (cap tab points up)
    p.lineTo(x_start, yt(17.0))
    p.lineTo(x_start + tw_, yt(17.0))
    p.close()
    c.setFillColor(white)
    c.drawPath(p, stroke=0, fill=1)
    t(c, x_start + tw_ + 2.5, yt(17.0), cap_txt, "Helvetica-Bold", 8.8, white)
    t(c, cx, yt(20.6), "fold over cap skirt", "Helvetica", 4.3, LIGHT, "center")
    # fold line (white, thin)
    c.setStrokeColor(HexColor("#94A3B8"))
    c.setLineWidth(0.6)
    c.setDash(3, 2)
    c.line(sx + 6, yt(22.3), sx + STRIP_W - 6, yt(22.3))
    c.setDash()
    # tear-line label CLEAR above the red dashed tear line (zero overlap)
    t(c, cx, yt(25.6), "TEAR LINE \u2022 CAP\u2013NECK JOINT", "Helvetica-Bold", 4.4, white, "center")
    c.setStrokeColor(RED)
    c.setLineWidth(1.5)
    c.setDash(6, 4)
    c.line(sx + 4, yt(27.9), sx + STRIP_W - 4, yt(27.9))
    c.setDash()
    # neck zone: bold BRIDGE-SEAL + TEAR TO VERIFY + red arrow
    t(c, cx, yt(33.6), "BRIDGE-SEAL", "Helvetica-Bold", 8.8, white, "center")
    t(c, cx, yt(39.2), "TEAR TO VERIFY", "Helvetica-Bold", 7.6, white, "center")
    c.setStrokeColor(RED)
    c.setLineWidth(1.7)
    c.setLineCap(1)
    c.line(cx, yt(41.6), cx, yt(46.0))
    p = c.beginPath()
    p.moveTo(cx, yt(46.6))
    p.lineTo(cx - 3.4, yt(44.6))
    p.lineTo(cx + 3.4, yt(44.6))
    p.close()
    c.setFillColor(RED)
    c.drawPath(p, stroke=0, fill=1)
    # red DO NOT BUY band
    band_top, band_h = 53.6, 6.4
    c.setFillColor(RED)
    c.rect(sx, yt(band_top), STRIP_W, band_h * MM, stroke=0, fill=1)
    t(c, cx, yt(49.6), "DO NOT BUY", "Helvetica-Bold", 5.7, white, "center")
    t(c, cx, yt(52.6), "IF BROKEN", "Helvetica-Bold", 5.7, white, "center")
    # seal footer
    t(c, cx, yt(55.7), "B R I D G E S E A L", "Helvetica", 4.2, LIGHT, "center")
    t(c, cx, yt(58.7), "GENUINE SEAL", "Helvetica-Bold", 5.7, white, "center")
    # solid cut border
    c.setStrokeColor(NAVY)
    c.setLineWidth(0.9)
    c.setDash()
    c.roundRect(sx, sy, STRIP_W, STRIP_H, 3.5, stroke=1, fill=0)


def draw_underlayer(c, ux, uy, serial):
    """22 x 60 mm dashed UNDERLAYER QR card."""
    c.setFillColor(white)
    c.setStrokeColor(NAVY)
    c.setLineWidth(0.9)
    c.setDash(3, 2)
    c.roundRect(ux, uy, UL_W, UL_H, 3.5, stroke=1, fill=1)
    c.setDash()
    cx = ux + UL_W / 2

    def yt(mm):
        return uy + UL_H - mm * MM

    t(c, cx, yt(5.4), "UNDERLAYER", "Helvetica-Bold", 7.0, NAVY, "center")
    t(c, cx, yt(9.6), "paste on neck,", "Helvetica", 4.4, GRAY, "center")
    t(c, cx, yt(12.6), "UNDER the strip", "Helvetica", 4.4, GRAY, "center")
    qr_size = 17 * MM
    qx = ux + (UL_W - qr_size) / 2
    draw_qr(c, URL.format(serial), qx, yt(31.0), qr_size)
    t(c, cx, yt(35.6), f"RS26-RNC-{serial:04d}", "Helvetica-Bold", 6.6, NAVY, "center")
    t(c, cx, yt(40.0), "SCAN AFTER", "Helvetica-Bold", 5.0, RED, "center")
    t(c, cx, yt(43.2), "TEARING OPEN", "Helvetica-Bold", 5.0, RED, "center")
    copy = "Scan with any phone camera"
    size = 4.6
    while sw(copy, "Helvetica", size) > UL_W - 6 and size > 3.4:
        size -= 0.2
    t(c, cx, yt(47.4), copy, "Helvetica", size, SLATE, "center")


def draw_unit(c, x, y_top, serial, badge_kind):
    """Outer 60 x 74 mm dashed cut card holding strip + underlayer pair."""
    y = H - y_top - UNIT_H
    # outer dashed cut border
    c.setStrokeColor(NAVY)
    c.setLineWidth(0.9)
    c.setDash(3, 2)
    c.roundRect(x, y, UNIT_W, UNIT_H, 4, stroke=1, fill=0)
    c.setDash()
    # unit label
    t(c, x + 8.5, y + UNIT_H - 15.0, f"UNIT {serial:02d}", "Helvetica-Bold", 7.2, SLATE)
    # badge pill (top-right, inside)
    btxt, bcol = BADGES[badge_kind]
    bw = sw(btxt, "Helvetica-Bold", 6.5) + 13
    bx = x + UNIT_W - 17 - bw + 6.5      # text right edge inset 17 pt (as before)
    by = y + UNIT_H - 20.4
    c.setFillColor(bcol)
    c.roundRect(bx, by, bw, 13.4, 6.7, stroke=0, fill=1)
    t(c, bx + bw / 2, by + 4.4, btxt, "Helvetica-Bold", 6.5, white, "center")
    # strip + underlayer pair
    sy = y + STRIP_OFF
    draw_strip(c, x + PAD, sy)
    ux = x + PAD + STRIP_W + GAP
    draw_underlayer(c, ux, sy, serial)
    # (cut instruction lives once in the PRINT & CUT NOTES panel — per-unit
    #  notes would collide with the next row in the 5.7 pt row gap)


def notes_panel(c):
    y, h = 226.59, 275.0
    c.setFillColor(NAVY)
    c.roundRect(BAR_X, y, BAR_W, h, 6, stroke=0, fill=1)
    t(c, BAR_X + 18, y + h - 26, "PRINT & CUT NOTES", "Helvetica-Bold", 10.5, white)
    ty = y + h - 44
    for item in NOTES:
        # naive wrap at ~118 chars
        words, lines, cur = item.split(), [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if sw(trial, "Helvetica", 7.5) > BAR_W - 40:
                lines.append(cur)
                cur = wd
            else:
                cur = trial
        lines.append(cur)
        for i, ln in enumerate(lines):
            t(c, BAR_X + 18, ty, ln, "Helvetica", 7.5, LIGHT if i else white)
            ty -= 9.6
        ty -= 2.2
    ty -= 4
    t(c, BAR_X + 18, ty, NOTES_CLOSE, "Helvetica-Bold", 8.0, GREEN)


def build():
    c = canvas.Canvas(OUT, pagesize=A4)
    c.setTitle("RailSure BridgeSeal Stickers A4 100%")
    c.setAuthor("Jayant Kumar")
    for page_no in range(4):
        c.setFillColor(white)
        c.rect(0, 0, W, H, stroke=0, fill=1)
        header(c, page_no)
        for idx, (serial, kind) in enumerate(UNITS[page_no]):
            col = COL1 if idx % 2 == 0 else COL2
            row = idx // 2
            draw_unit(c, col, ROW_TOPS[page_no][row], serial, kind)
        section_bars(c, page_no)      # bars drawn after units (cover row edges, as before)
        if page_no == 3:
            notes_panel(c)
        footer(c, page_no)
        c.showPage()
    c.save()
    print("wrote", OUT)


if __name__ == "__main__":
    build()
