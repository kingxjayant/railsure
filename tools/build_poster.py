#!/usr/bin/env python3
"""Build the RailSure 36x48 in portrait poster (light Swiss-editorial theme).

Outputs:
  print-kit/RailSure_Poster_3ft_x_4ft_Portrait.pdf        (vector, 2592x3456 pt)
  print-kit/RailSure_Poster_3ft_x_4ft_Portrait_300dpi.png (10800x14400 px)
"""
import os
import sys

import segno
from reportlab.lib.colors import HexColor, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdfcanvas

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FONTS = os.path.join(HERE, "fonts")
HERO = os.path.join(REPO, "print-kit", "1796913617526.png")
OUT_PDF = os.path.join(REPO, "print-kit", "RailSure_Poster_3ft_x_4ft_Portrait.pdf")
OUT_PNG = os.path.join(REPO, "print-kit", "RailSure_Poster_3ft_x_4ft_Portrait_300dpi.png")

# ---------------------------------------------------------------- page/geometry
W, H = 2592.0, 3456.0            # 36 x 48 in @ 72 pt/in
M = 96.0                          # side margin
CW = W - 2 * M                    # content width = 2400

# ---------------------------------------------------------------- palette
BG      = HexColor("#F6F8FB")     # light editorial canvas
NAVY    = HexColor("#071426")     # header band / hero stage / footer only
WHITE   = HexColor("#FFFFFF")
BORDER  = HexColor("#CBD5E1")     # 1.5 pt card borders
SLATE   = HexColor("#475569")     # neutral metadata
BODY    = HexColor("#0F1B2D")     # near-navy body text (neutral)
G_TEXT  = HexColor("#047857")
G_TINT  = HexColor("#ECFDF5")
G_ACC   = HexColor("#10B981")
R_TEXT  = HexColor("#B91C1C")
R_TINT  = HexColor("#FEF2F2")
R_ACC   = HexColor("#EF4444")
DIM     = HexColor("#E2E8F0")     # light text on navy

# ---------------------------------------------------------------- fonts
def _reg(name, ttf):
    pdfmetrics.registerFont(TTFont(name, os.path.join(FONTS, ttf)))

_reg("AB", "Archivo-Black.ttf")
_reg("AX", "Archivo-ExtraBold.ttf")
_reg("ABd", "Archivo-Bold.ttf")
_reg("AS", "Archivo-SemiBold.ttf")
_reg("AM", "Archivo-Medium.ttf")
_reg("AR", "Archivo-Regular.ttf")
_reg("AI", "Archivo-Italic.ttf")
_reg("AMI", "Archivo-MediumItalic.ttf")


# ---------------------------------------------------------------- helpers
def sw(s, font, size):
    return pdfmetrics.stringWidth(s, font, size)


def wrap(s, font, size, width):
    words, lines, cur = s.split(" "), [], ""
    for w in words:
        t = w if not cur else cur + " " + w
        if sw(t, font, size) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def line_h(font, size):
    return pdfmetrics.getAscent(font, size) - pdfmetrics.getDescent(font, size)


def draw_line(c, x, ytop, s, font, size, fill, align="left", right=None):
    """Draw one line; ytop = top of line box. Returns bottom of line box."""
    asc = pdfmetrics.getAscent(font, size)
    w = sw(s, font, size)
    if align == "right":
        x = (right if right is not None else x) - w
    elif align == "center":
        x = x - w / 2.0
    c.setFillColor(fill)
    c.setFont(font, size)
    c.drawString(x, H - ytop - asc, s)
    return ytop + line_h(font, size)


def para(c, x, ytop, s, font, size, fill, width, leading=None, align="left", right=None):
    leading = leading or size * 1.35
    for ln in wrap(s, font, size, width):
        asc = pdfmetrics.getAscent(font, size)
        w = sw(ln, font, size)
        dx = x
        if align == "right":
            dx = (right if right is not None else x) - w
        elif align == "center":
            dx = x + (width - w) / 2.0 if align == "center" and right is None else x
            if right is not None:
                dx = x + (right - x - w) / 2.0
        c.setFillColor(fill)
        c.setFont(font, size)
        c.drawString(dx, H - ytop - asc, ln)
        ytop += leading
    return ytop


def para_h(s, font, size, width, leading=None):
    leading = leading or size * 1.35
    return len(wrap(s, font, size, width)) * leading


def card(c, x, ytop, w, h, stroke=BORDER, sw_pt=1.5, fill=WHITE, radius=0):
    y = H - ytop - h
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(sw_pt)
    if radius:
        c.roundRect(x, y, w, h, radius, stroke=1, fill=1)
    else:
        c.rect(x, y, w, h, stroke=1, fill=1)


def bar_top(c, x, ytop, w, h, fill):
    c.setFillColor(fill)
    c.rect(x, H - ytop - h, w, h, stroke=0, fill=1)


def band(c, ytop, h, fill):
    c.setFillColor(fill)
    c.rect(0, H - ytop - h, W, h, stroke=0, fill=1)


def section_head(c, ytop, s):
    return draw_line(c, M, ytop, s, "AX", 44, NAVY) + 18


# ---------------------------------------------------------------- QR
def draw_qr(c, url, x, ytop, size):
    q = segno.make(url, error="m")
    n = q.symbol_size(scale=1, border=4)[0]
    mod = size / float(n)
    c.setFillColor(WHITE)
    c.rect(x, H - ytop - size, size, size, stroke=0, fill=1)
    c.setFillColor(NAVY)
    for r_i, row in enumerate(q.matrix):
        for c_i, val in enumerate(row):
            if val:
                rx = x + (4 + c_i) * mod
                ry = H - ytop - (4 + r_i + 1) * mod
                c.rect(rx, ry, mod + 0.06, mod + 0.06, stroke=0, fill=1)


# ---------------------------------------------------------------- content
def build(gap, out_pdf, render_png=False):
    c = pdfcanvas.Canvas(out_pdf, pagesize=(W, H))
    c.setTitle("RailSure Poster 3ft x 4ft")
    c.setAuthor("RailSure - Jayant Kumar")

    # ============================================================ 0. CANVAS
    c.setFillColor(BG)
    c.rect(0, 0, W, H, stroke=0, fill=1)

    # ============================================================ 1. HEADER BAND
    HDR = 352
    band(c, 0, HDR, NAVY)
    y = 58
    y = draw_line(c, M, y, "RAILSURE", "AX", 112, WHITE) + 6
    y = draw_line(c, M, y, "2-Layer Anti-Tamper Security for Railway Drinking Water",
                  "AM", 27, DIM) + 8
    draw_line(c, M, y, "Top 60 College Finalist  •  Sole College Finalist — IRCTC Safe Drinking Water Challenge",
              "AS", 24, G_ACC)
    # author block (right)
    ay = 66
    for s in ("Jayant Kumar • B.Sc. AI & ML (Sem 2), Marwari College, Ranchi",
              "UID: 123213 • SID: YI26-13230",
              "SBI Youth Ideathon 2026 Grand Finale • IIT Delhi • 16 Dec 2026"):
        ay = draw_line(c, 0, ay, s, "AM", 24, DIM, align="right", right=W - M) + 13

    # ============================================================ layout budget
    y = HDR + gap

    # ============================================================ 2. CRISIS BAND
    y = section_head(c, y, "THE CRISIS: Rs 14–15 BOTTLES, Rs 0 TRUST")
    cw2 = (CW - 44) / 2.0
    crisis = [
        ("8,349",
         "Unapproved bottles seized across 168 trains",
         "PIB / Ministry of Railways, 17 Aug 2026"),
        ("69,000+",
         "Unauthorized bottles seized & 1,300+ arrests under “Operation Thirst”",
         "Empty bottles resold for Rs 2–4, refilled & re-shrunk."),
    ]
    # measure
    def crisis_h():
        h = 0
        for num, lab, src in crisis:
            inner = cw2 - 80
            hh = 40 + 8 + 84 * 1.02 + 14 + para_h(lab, "ABd", 31, inner, 31 * 1.28) \
                 + 10 + para_h(src, "AR", 26, inner) + 42
            h = max(h, hh)
        return h
    ch = crisis_h()
    for i, (num, lab, src) in enumerate(crisis):
        x = M + i * (cw2 + 44)
        card(c, x, y, cw2, ch)
        bar_top(c, x, y, cw2, 9, R_ACC)
        ix, iw = x + 40, cw2 - 80
        iy = y + 40 + 9
        iy = draw_line(c, ix, iy, num, "AX", 84, R_TEXT) + 14
        iy = para(c, ix, iy, lab, "ABd", 31, NAVY, iw, 31 * 1.28) + 10
        para(c, ix, iy, src, "AR", 26, SLATE, iw)
    y += ch + gap

    # ============================================================ 3. HERO BAND
    LWD = int(0.68 * (CW - 44))          # left stage width
    RWD = CW - 44 - LWD                  # right QR card width
    from reportlab.lib.utils import ImageReader
    from PIL import Image as _PILImage
    _hero = _PILImage.open(HERO).convert("RGB")
    _hw, _hh = _hero.size
    # Cleanly mask out ONLY the tiny bottom-right corner sparkle: crop the
    # right edge 20px BEFORE the sparkle bbox starts (measured x2576-2623,
    # y1387-1434 on the 2720x1531 export -> crop at x2556). Never crop the
    # bottom — the baked-in "1. UNOPENED / 2. TEAR TO VERIFY" captions sit
    # along the bottom edge (y1427-1483).
    import numpy as _np
    _corner = _np.asarray(_hero).astype(int)[int(_hh * 0.85):, int(_hw * 0.85):].mean(axis=2)
    _ys, _xs = _np.nonzero(_corner > _np.median(_corner) + 30)
    _crop_r = _hw
    if len(_xs):
        _crop_r = max(200, int(_xs.min()) + int(_hw * 0.85) - 20)
    _hero = _hero.crop((0, 0, _crop_r, _hh))
    ir = ImageReader(_hero)
    iw_px, ih_px = ir.getSize()
    stage_h = LWD * ih_px / float(iw_px)  # exact aspect, no crop
    # left: dark navy stage with the exact image full-bleed
    band_top = y
    c.setFillColor(NAVY)
    c.rect(M, H - band_top - stage_h, LWD, stage_h, stroke=0, fill=1)
    c.drawImage(ir, M, H - band_top - stage_h, width=LWD, height=stage_h,
                mask="auto", preserveAspectRatio=False)
    # callout chip helper
    def chip(cx, cy_top, text, tx, ty, anchor="left", dot=WHITE):
        c.setFont("AS", 24)
        tw_ = sw(text, "AS", 24)
        pw, ph = tw_ + 44, 50
        px = cx if anchor == "left" else cx - pw
        # leader line + dot (draw under chip)
        c.setStrokeColor(WHITE)
        c.setLineWidth(2.5)
        sx = px + pw if anchor == "left" else px
        c.line(sx, H - cy_top - ph / 2, tx, H - ty)
        c.setFillColor(dot)
        c.circle(tx, H - ty, 7, stroke=0, fill=1)
        # chip
        c.setFillColor(WHITE)
        c.roundRect(px, H - cy_top - ph, pw, ph, 6, stroke=0, fill=1)
        c.setFillColor(NAVY)
        c.setFont("AS", 24)
        asc = pdfmetrics.getAscent("AS", 24)
        desc = pdfmetrics.getDescent("AS", 24)
        lh = asc - desc
        baseline = H - cy_top - ph + (ph - lh) / 2.0 + asc
        c.drawString(px + 22, baseline, text)

    # image-internal targets, as fractions of the CROPPED image actually drawn.
    # Measured on the new hero export (2720x1531, right-cropped past sparkle):
    #   t1 = clean navy gap on the left bottle's BridgeSeal strip, between
    #        RAILSURE (ends y404) and the red tear line (starts y427) -> (1121, 415)
    #   t2 = immediately right of the white QR card at QR-centre height -> (1690, 616)
    #        Leader path stays right of the card edge (x1667) for the whole
    #        approach below y453, so it NEVER touches "SCAN TO VERIFY"
    #        (y552-578) or the QR modules (x1567-1637, y587-653).
    _w, _h = float(iw_px), float(ih_px)
    t1 = (M + (1121.0 / _w) * LWD, band_top + (415.0 / _h) * stage_h)
    t2 = (M + (1690.0 / _w) * LWD, band_top + (616.0 / _h) * stage_h)
    chip(M + 26, band_top + 26, "Layer 1: VOID BridgeSeal (Zero external code)", *t1)
    chip(M + LWD - 26, band_top + 26,
         "Layer 2: Hidden QR revealed on tear", *t2, anchor="right", dot=NAVY)

    # right: white QR card, navy frame
    rx = M + LWD + 44
    card(c, rx, y, RWD, stage_h, stroke=NAVY, sw_pt=3)
    qsize = 408.0                          # 5.67 in > 5.5 in minimum
    content = []
    content.append(("head", "SCAN TO TEST LIVE"))
    content.append(("qr", qsize))
    content.append(("url", "kingxjayant.github.io/railsure"))
    content.append(("cap", "Works on any phone camera  •  No app  •  Offline ready"))
    ch_txt = 33 * 1.15
    cap_h = para_h(content[3][1], "AM", 24, RWD - 80, 24 * 1.35)
    total = ch_txt + 26 + qsize + 22 + 26 * 1.35 + 12 + cap_h
    ty = y + (stage_h - total) / 2.0
    ty = draw_line(c, rx + RWD / 2, ty, "SCAN TO TEST LIVE", "AX", 33, NAVY, align="center") + 26
    draw_qr(c, "https://kingxjayant.github.io/railsure/",
            rx + (RWD - qsize) / 2.0, ty, qsize)
    ty += qsize + 22
    ty = draw_line(c, rx + RWD / 2, ty, "kingxjayant.github.io/railsure",
                   "AS", 26, NAVY, align="center") + 12
    para(c, rx + 40, ty, content[3][1], "AM", 24, SLATE, RWD - 80, 24 * 1.35, align="center")
    y += stage_h + gap

    # ============================================================ 4. VERDICT BAND
    y = section_head(c, y, "HOW IT WORKS — GREEN VS RED, NO THIRD COLOUR")
    vw = (CW - 44) / 2.0
    verdicts = [
        (G_TINT, G_ACC, G_TEXT, "GREEN — VERIFIED GENUINE (1ST OPEN)",
         ["Shows Plant, Batch, Mfg/Expiry, Route & Timestamp.",
          "Code burned instantly — any re-scan turns RED.",
          "Unlocks Scan-to-Earn Travel Reward."]),
        (R_TINT, R_ACC, R_TEXT, "RED ALERT — TAMPERED / RE-SCAN",
         ["Instant RED on any repeat scan — even same phone.",
          "Route mismatch, clone, or recall detected.",
          "1-Tap Rail Madad (139) report packet."]),
    ]
    def verdict_h():
        h = 0
        for _, _, _, title, bullets in verdicts:
            iw = vw - 84
            hh = 44 + para_h(title, "ABd", 32, iw, 32 * 1.25) + 18
            for b in bullets:
                hh += para_h(b, "AR", 26, iw - 6, 26 * 1.42) + 10
            h = max(h, hh + 40)
        return h
    vh = verdict_h()
    for i, (tint, acc, tcol, title, bullets) in enumerate(verdicts):
        x = M + i * (vw + 44)
        card(c, x, y, vw, vh, fill=tint, stroke=BORDER)
        c.setFillColor(acc)
        c.rect(x, H - y - vh, 12, vh, stroke=0, fill=1)
        ix, iw = x + 52, vw - 84
        iy = y + 44
        iy = para(c, ix, iy, title, "ABd", 32, tcol, iw, 32 * 1.25) + 18
        for b in bullets:
            c.setFillColor(acc)
            c.circle(ix + 7, H - iy - 26 * 0.72, 7, stroke=0, fill=1)
            iy = para(c, ix + 30, iy, b, "AR", 26, BODY, iw - 30, 26 * 1.42) + 10
    y += vh + gap

    # ============================================================ 5. ECONOMICS BAND
    y = section_head(c, y, "REAL-DATA 3-PHASE COST + DUAL REVENUE")
    ew1 = int(0.575 * (CW - 44))
    ew2 = CW - 44 - ew1
    ex2 = M + ew1 + 44

    phases = [
        ("PHASE 1A · LAUNCH NOW — VOID BRIDGESEAL + QR STICKER",
         "Rs 0.28–0.35 / bottle",
         "Zero factory downtime — fits existing Rail Neer lines Day 1."),
        ("PHASE 1B · SCALE-UP — DIRECT LASER QR + PLAIN VOID STRIP",
         "Rs 0.15–0.18 / bottle",
         "CO2/UV laser burns the QR — zero ink, ~45% cheaper recurring."),
        ("PHASE 2 · ZERO-STICKER — DUAL-LOCK BREAK-AWAY CAP",
         "Rs 0.20–0.25 extra / bottle",
         "Snap-off dome hides laser QR — zero stickers, zero waste."),
    ]
    note = ("19 Rail Neer Plants (~18.4L bottles/day)  •  Low-Risk 1-Plant Pilot "
            "(10L bottles): Rs 5–6 Lakh total.")
    iw1 = ew1 - 80
    left_h = 44 + para_h("Transparent Per-Bottle Scaling (India Market Estimates)", "ABd", 31, iw1, 31 * 1.25) + 22
    for lab, cost, desc in phases:
        left_h += para_h(lab, "AS", 27, iw1, 27 * 1.3) + 6
        left_h += 31 * 1.2 + 6
        left_h += para_h(desc, "AR", 26, iw1) + 18
    left_h += para_h(note, "AM", 24, iw1, 24 * 1.4) + 44 - 18

    streams = [
        ("1. B2G / B2B Fee",
         "Free forever for passengers & RPF. IRCTC & approved brands pay "
         "Rs 0.20–0.30/bottle for seal + registry + hotspot analytics."),
        ("2. Scan-to-Earn Partner Rewards (Ad-Tech)",
         "Every GREEN scan unlocks a partner coupon (eCatering / travel / FMCG). "
         "Brands pay Rs 0.10–0.25 / verified scan — drives high passenger scanning "
         "& subsidizes Railways’ net cost."),
    ]
    iw2 = ew2 - 80
    right_h = 44 + para_h("Dual Revenue & Scan-to-Earn Rewards", "ABd", 31, iw2, 31 * 1.25) + 24
    for title, body in streams:
        right_h += para_h(title, "ABd", 28, iw2, 28 * 1.3) + 8
        right_h += para_h(body, "AR", 26, iw2) + 26
    right_h += 44 - 26
    eh = max(left_h, right_h)

    # left card
    card(c, M, y, ew1, eh)
    ix, iw = M + 40, iw1
    iy = y + 44
    iy = para(c, ix, iy, "Transparent Per-Bottle Scaling (India Market Estimates)",
              "ABd", 31, NAVY, iw, 31 * 1.25) + 22
    for j, (lab, cost, desc) in enumerate(phases):
        if j:
            c.setStrokeColor(BORDER)
            c.setLineWidth(1.5)
            c.line(ix, H - iy - 9, ix + iw, H - iy - 9)
            iy += 18
        iy = para(c, ix, iy, lab, "AS", 27, SLATE, iw, 27 * 1.3) + 6
        iy = draw_line(c, ix, iy, cost, "AX", 31, NAVY) + 6
        iy = para(c, ix, iy, desc, "AR", 26, BODY, iw) + 18
    # note with emphasised pilot figure
    note_lines = wrap(note, "AM", 24, iw)
    for ln in note_lines:
        if "Rs 5–6 Lakh" in ln:
            # split draw with emphasis
            head, _, tail = ln.partition("Rs 5–6 Lakh")
            xoff = ix
            c.setFillColor(SLATE); c.setFont("AM", 24)
            c.drawString(xoff, H - iy - pdfmetrics.getAscent("AM", 24), head)
            xoff += sw(head, "AM", 24)
            c.setFillColor(NAVY); c.setFont("AX", 24)
            c.drawString(xoff, H - iy - pdfmetrics.getAscent("AX", 24), "Rs 5–6 Lakh")
            xoff += sw("Rs 5–6 Lakh", "AX", 24)
            c.setFillColor(SLATE); c.setFont("AM", 24)
            c.drawString(xoff, H - iy - pdfmetrics.getAscent("AM", 24), tail)
        else:
            c.setFillColor(SLATE); c.setFont("AM", 24)
            c.drawString(ix, H - iy - pdfmetrics.getAscent("AM", 24), ln)
        iy += 24 * 1.4

    # right card
    card(c, ex2, y, ew2, eh)
    ix, iw = ex2 + 40, iw2
    iy = y + 44
    iy = para(c, ix, iy, "Dual Revenue & Scan-to-Earn Rewards", "ABd", 31, NAVY, iw, 31 * 1.25) + 24
    for j, (title, body) in enumerate(streams):
        if j:
            c.setStrokeColor(BORDER)
            c.setLineWidth(1.5)
            c.line(ix, H - iy - 12, ix + iw, H - iy - 12)
            iy += 26
        tcol = G_TEXT if j == 1 else NAVY
        iy = para(c, ix, iy, title, "ABd", 28, tcol, iw, 28 * 1.3) + 8
        iy = para(c, ix, iy, body, "AR", 26, BODY, iw) + 26
    y += eh + gap

    # ============================================================ 6. FOOTER BANNER (full-bleed bottom)
    y_pre_footer = y
    FTR = H - y
    band(c, y, FTR, NAVY)
    fy = y + (FTR - line_h("AX", 46)) / 2.0
    draw_line(c, M, fy, "NO BRIDGESEAL = DO NOT BUY", "AX", 46, WHITE)
    draw_line(c, 0, y + (FTR - line_h("AI", 26)) / 2.0,
              "A missing, torn, or pre-scanned seal is the tamper evidence itself.",
              "AI", 26, DIM, align="right", right=W - M)

    c.showPage()
    c.save()
    return y_pre_footer

    print("PDF:", out_pdf)
    print("content bottom y =", y_pre_footer + FTR, "of", H)
    return y_pre_footer


if __name__ == "__main__":
    # pass 1: probe section heights with a small gap
    probe_gap = 74.0
    y1 = build(probe_gap, "/tmp/_poster_probe.pdf")
    HDR = 352
    sum_sections = y1 - HDR - 5 * probe_gap
    FTR_T = 168.0
    gap2 = (H - FTR_T - HDR - sum_sections) / 5.0
    assert gap2 > 60, f"content too tall for layout: gap2={gap2:.0f}"
    print(f"sections={sum_sections:.0f}pt -> gap={gap2:.0f}pt, footer={H - (HDR + sum_sections + 5*gap2):.0f}pt")
    build(gap2, OUT_PDF)
    import fitz
    doc = fitz.open(OUT_PDF)
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(300 / 72.0, 300 / 72.0), alpha=False)
    pix.save(OUT_PNG)
    doc.close()
    print("PNG:", OUT_PNG, pix.width, "x", pix.height)
