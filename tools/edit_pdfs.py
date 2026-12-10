#!/usr/bin/env python3
"""Sync RailSure per-bottle economics, MRP context and 2-colour wording
across deck, handout, sticker sheet and tent cards (surgical PDF edits)."""
import os
import sys

import pymupdf

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECK = os.path.join(REPO, "pitch-kit", "RailSure_Pitch_Deck.pdf")
HANDOUT = os.path.join(REPO, "pitch-kit", "RailSure_1Page_Jury_Handout.pdf")
STICKERS = os.path.join(REPO, "print-kit", "BridgeSeal_Stickers_A4_100pct.pdf")
TENT = os.path.join(REPO, "stall-kit", "Bottle_Tent_Cards_A4.pdf")

DJV_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
DJV_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

FNAME = {"DejaVuSans-Bold": "djvb", "DejaVuSans": "djvr",
         "DejaVuSansMono-Bold": "djvm", "Helvetica-Bold": "hebo",
         "Helvetica": "helv"}
FFILE = {"djvb": DJV_B, "djvr": DJV_R,
         "djvm": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"}
PENDING = []  # queued text insertions applied AFTER apply_redactions

def ensure_fonts(page):
    page.insert_font(fontname="djvb", fontfile=DJV_B)
    page.insert_font(fontname="djvr", fontfile=DJV_R)

def span_text(page, needle, nth=0):
    hits = []
    d = page.get_text("dict")
    for b in d["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            for s in l["spans"]:
                if needle in s["text"]:
                    hits.append(s)
    if len(hits) <= nth:
        raise AssertionError(f"span not found: {needle!r} hits={len(hits)}")
    return hits[nth]

def span_style(page, needle, nth=0):
    s = span_text(page, needle, nth)
    col = s["color"]
    colrgb = ((col >> 16 & 255) / 255, (col >> 8 & 255) / 255, (col & 255) / 255)
    return pymupdf.Rect(s["bbox"]), s["size"], colrgb, s["font"], s["text"]

def raw_origin(page, rect):
    """Baseline origin (x, y) of the raw span matching rect."""
    best = None
    d = page.get_text("rawdict")
    for b in d["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            for s in l["spans"]:
                r = pymupdf.Rect(s["bbox"])
                if (abs(r.x0 - rect.x0) < 2 and abs(r.y0 - rect.y0) < 2
                        and s["chars"]):
                    return s["chars"][0]["origin"]
                cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
                if rect.contains(pymupdf.Point(cx, cy)):
                    best = s["chars"][0]["origin"] if s["chars"] else best
    if best is None:
        raise AssertionError(f"raw origin not found for {rect}")
    return best

def find_fill(page, rect):
    cx, cy = (rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2
    best = (1.0, 1.0, 1.0)
    for d in page.get_drawings():
        f = d.get("fill")
        if f is None:
            continue
        r = d["rect"]
        if r.x0 - 0.5 <= cx <= r.x1 + 0.5 and r.y0 - 0.5 <= cy <= r.y1 + 0.5:
            best = tuple(f[:3])
    return best

def _queue_text(page, rect, new, size, color, fontname, align):
    """Queue insertion of `new` after redactions are applied."""
    ox, oy = raw_origin(page, rect)
    if fontname in FFILE:
        w = pymupdf.Font(fontfile=FFILE[fontname]).text_length(new, fontsize=size)
    else:
        w = pymupdf.get_text_length(new, fontname=fontname, fontsize=size)
    if align == 2:      # right
        x = rect.x1 - w
    elif align == 1:    # centre
        x = rect.x0 + (rect.x1 - rect.x0 - w) / 2.0
    else:
        x = rect.x0
    PENDING.append(dict(x=x, y=oy, text=new, size=size, color=color,
                        fontname=fontname, fontfile=FFILE.get(fontname)))

def _redact_only(page, rect, fill):
    page.add_redact_annot(rect, fill=fill, cross_out=False)

def replace_span(page, needle, transform, expand=0.0, pad=0.4, align=0,
                 fill=None, nth=0, font_override=None):
    """Queue: redact whole span containing needle, reinsert transformed text.

    Expansion only extends past the span's right edge (empty space), so no
    trailing content can be lost."""
    rect, size, col, font, text = span_style(page, needle, nth)
    new = transform(text)
    assert new != text, f"no change for {needle!r}"
    fn = font_override or FNAME.get(font, "djvr")
    f = fill if fill is not None else find_fill(page, rect)
    r = pymupdf.Rect(rect.x0 - pad, rect.y0 - pad, rect.x1 + pad + expand, rect.y1 + pad)
    _queue_text(page, rect, new, size, col, fn, align)
    _redact_only(page, r, f)
    return new

def replace_value(page, old, new, align=0, pad=0.4, expand=0.0, fill=None):
    """Replace an exact search string (its own span / line-end value)."""
    quads = page.search_for(old)
    assert quads, f"search failed: {old!r}"
    rect, size, col, font, _ = span_style(page, old)
    q = pymupdf.Rect(quads[0])
    fn = FNAME.get(font, "djvr")
    f = fill if fill is not None else find_fill(page, rect)
    r = pymupdf.Rect(q.x0 - pad, q.y0 - pad, q.x1 + pad + expand, q.y1 + pad)
    # right/centre alignment is relative to the found quad
    arect = pymupdf.Rect(q) if align else rect
    _queue_text(page, arect, new, size, col, fn, align)
    _redact_only(page, r, f)
    return r

def apply(page):
    page.apply_redactions(images=0, graphics=0, text=0)
    while PENDING:
        j = PENDING.pop(0)
        page.insert_text(pymupdf.Point(j["x"], j["y"]), j["text"],
                         fontname=j["fontname"], fontfile=j["fontfile"],
                         fontsize=j["size"], color=j["color"], overlay=True)

def origin_of(page, needle, nth=0):
    hits = []
    d = page.get_text("rawdict")
    for b in d["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            for s in l["spans"]:
                txt = "".join(c["c"] for c in s["chars"])
                if needle in txt:
                    hits.append(s)
    if len(hits) <= nth:
        raise AssertionError(f"raw span not found: {needle!r}")
    s = hits[nth]
    return s["chars"][0]["origin"], "".join(c["c"] for c in s["chars"])

# ---------------------------------------------------------------- p7 image
def edit_p7_image():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    src = "/tmp/p7_xref11.png"
    im = Image.open(src).convert("RGB")
    arr = np.asarray(im).astype(int)
    FDIR = os.path.join(REPO, "tools", "fonts")

    def edit_cost(box, new_text, kind):
        x0, y0, x1, y1 = box
        sub = arr[y0:y1, x0:x1]
        if kind == "green":
            mask = ((sub[:, :, 1] > 140) & (sub[:, :, 0] < 120) & (sub[:, :, 2] < 170)
                    & (sub[:, :, 1] > sub[:, :, 0] + 40))
        else:
            mask = ((sub[:, :, 2] > 210) & (sub[:, :, 1] > 160) & (sub[:, :, 1] < 225)
                    & (sub[:, :, 0] > 110) & (sub[:, :, 0] < 190))
        ys, xs = np.where(mask)
        assert len(ys) > 50, f"no glyphs in {box}: {len(ys)}"
        gy0, gy1, gx0, gx1 = ys.min(), ys.max(), xs.min(), xs.max()
        tcol = tuple(int(np.median(sub[mask][:, i])) for i in range(3))
        # background ring
        ry0, ry1 = max(0, gy0 - 12), min(sub.shape[0], gy1 + 12)
        rx0, rx1 = max(0, gx0 - 16), min(sub.shape[1], gx1 + 16)
        ring = []
        for yy in range(ry0, ry1):
            for xx in list(range(rx0, max(rx0, gx0 - 4))) + list(range(min(rx1, gx1 + 5), rx1)):
                if not (gy0 - 1 <= yy <= gy1 + 1 and gx0 - 1 <= xx <= gx1 + 1):
                    ring.append(arr[y0 + yy, x0 + xx])
        bg = tuple(int(np.median(np.array(ring)[:, i])) for i in range(3))
        d = ImageDraw.Draw(im)
        d.rectangle((x0 + gx0 - 7, y0 + gy0 - 7, x0 + gx1 + 7, y0 + gy1 + 7), fill=bg)
        cap_h = gy1 - gy0 + 1
        size = int(round(cap_h / 0.715))
        font = ImageFont.truetype(os.path.join(FDIR, "Archivo-Bold.ttf"), size)
        d.text((x0 + gx0, y0 + gy1 + 1), new_text, font=font, fill=tcol, anchor="ls")
        print(f"  cost {new_text!r}: cap_h={cap_h} size={size} col={tcol} bg={bg}")

    print("p7 image: costs")
    edit_cost((230, 180, 620, 240), "Rs 0.28-0.35", "green")
    edit_cost((1220, 180, 1570, 240), "Rs 0.15-0.18", "green")
    edit_cost((1220, 690, 1570, 750), "Rs 0.20-0.25", "blue")

    print("p7 image: caption")
    x0, y0, x1, y1 = 600, 1056, 1400, 1076
    sub = arr[y0:y1, x0:x1]
    mask = (sub[:, :, 0] > 120) & (sub[:, :, 1] > 130) & (sub[:, :, 2] > 140)
    ys, xs = np.where(mask)
    assert len(ys) > 30, f"caption not found: {len(ys)}"
    gy0, gy1, gx0, gx1 = ys.min(), ys.max(), xs.min(), xs.max()
    tcol = tuple(int(np.median(sub[mask][:, i])) for i in range(3))
    ring = []
    for yy in range(max(0, gy0 - 6), min(sub.shape[0], gy1 + 6)):
        for xx in list(range(max(0, gx0 - 14), max(0, gx0 - 3))) + \
                 list(range(min(sub.shape[1], gx1 + 4), min(sub.shape[1], gx1 + 14))):
            if not (gy0 - 1 <= yy <= gy1 + 1 and gx0 - 1 <= xx <= gx1 + 1):
                ring.append(arr[y0 + yy, x0 + xx])
    bg = tuple(int(np.median(np.array(ring)[:, i])) for i in range(3))
    d = ImageDraw.Draw(im)
    d.rectangle((x0 + gx0 - 10, y0 + gy0 - 2, x0 + gx1 + 10, y0 + gy1 + 2), fill=bg)
    cap_h = gy1 - gy0 + 1  # ascender-to-descender extent of caption text
    size = int(round(cap_h / 0.93))
    font = ImageFont.truetype(os.path.join(FDIR, "Archivo-Regular.ttf"), size)
    new_cap = ("All figures are planning estimates at 19-plant scale, "
               "~18.4L bottles/day — to be validated in the supervised trial")
    cx = x0 + (gx0 + gx1) // 2
    d.text((cx, y0 + gy1 + 1), new_cap, font=font, fill=tcol, anchor="ms")
    print(f"  caption size={size} col={tcol} bg={bg}")

    out = "/tmp/p7_cards_edited.png"
    im.save(out)
    return out

# ---------------------------------------------------------------- deck
def edit_deck():
    doc = pymupdf.open(DECK)

    # page 2
    p = doc[1]
    replace_span(p, "The Rs 15 bottle nobody",
                 lambda t: t.replace("The Rs 15 bottle", "The Rs 14–15 bottle"), expand=30)
    replace_span(p, "Authentication data is printed",
                 lambda t: t.replace("a Rs 15 bottle", "a Rs 14–15 bottle"), expand=16)
    apply(p)

    # page 3
    p = doc[2]
    replace_span(p, "A Rs 0.10 heat-shrink sleeve defeats",
                 lambda t: t.replace("a Rs 15 bottle", "a Rs 14–15 bottle"), expand=30)
    apply(p)

    # page 6
    p = doc[5]
    replace_span(p, "MRP Rs 15 ·",
                 lambda t: t.replace("MRP Rs 15", "MRP Rs 14–15"), expand=16)
    apply(p)

    # page 7 — footnote text + raster cards image
    p = doc[6]
    replace_span(p, "All figures are planning estimates",
                 lambda t: t.replace("~40 Cr bottles/yr scale",
                                     "19-plant scale (~18.4L bottles/day)"), expand=58)
    apply(p)
    new_img = edit_p7_image()
    bbox = None
    for b in p.get_text("dict")["blocks"]:
        if b["type"] == 1:
            bbox = pymupdf.Rect(b["bbox"])
    assert bbox, "p7 image block missing"
    p.insert_image(bbox, filename=new_img, overlay=True)

    # page 8 — KPI cards
    p = doc[7]
    replace_value(p, "~40 Cr", "~18.4")
    replace_span(p, "bottles per year", lambda t: t.replace(t, "lakh bottles / day"), expand=12)
    replace_span(p, "addressable volume across those plants",
                 lambda t: t.replace(t, "capacity across the 19 plants · PIB, 5 Aug 2026"),
                 expand=40)
    apply(p)

    # page 9 — business model
    p = doc[8]
    ensure_fonts(p)
    replace_value(p, "Rs 15.00", "Rs 14–15", align=2)
    replace_value(p, "Rs 0.25–0.35  (~2%)", "Rs 0.28–0.35  (~2%)", align=2)
    replace_value(p, "Rs 0.15–0.20  (~1%)", "Rs 0.15–0.18  (~1%)", align=2)
    replace_value(p, "Rs 0.20–0.30  (~2%)", "Rs 0.20–0.25  (~2%)", align=2)
    replace_span(p, "UNIT ECONOMICS — ONE Rs 15 BOTTLE",
                 lambda t: t.replace("ONE Rs 15 BOTTLE", "ONE Rs 14–15 BOTTLE"), expand=18)

    # WHY line: MRP context + appended scan-to-earn sentence
    rect, size, col, font, text = span_style(p, "Rs 0.30 of a Rs 15 bottle")
    new_why = (text.replace("a Rs 15 bottle", "a Rs 14–15 bottle") +
               " Scan-to-Earn: brands pay Rs 0.10–0.25 per GREEN scan "
               "— adoption up, Rs 0 cost to Railways.")
    f = find_fill(p, rect)
    r = pymupdf.Rect(rect.x0 - 0.4, rect.y0 - 0.4, 910.0, rect.y1 + 5.0)
    _queue_text(p, rect, new_why, size, col, FNAME.get(font, "djvr"), 0)
    _redact_only(p, r, f)

    # old stream-1 value: remove text only (navy fill) — redrawn below
    vrect, _, _, _, _ = span_style(p, "Rs 0.15–0.40 / bottle")
    p.add_redact_annot(pymupdf.Rect(vrect.x0 - 0.4, vrect.y0 - 0.4,
                                    vrect.x1 + 0.4, vrect.y1 + 0.4),
                       fill=find_fill(p, vrect), cross_out=False)

    # revenue streams: capture baselines BEFORE applying redactions
    rd = p.get_text("rawdict")
    bases = {"n": [], "t": [], "v": []}
    for b in rd["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            for s in l["spans"]:
                y0 = round(s["bbox"][1], 1)
                x = s["chars"][0]["origin"][0]
                y = s["chars"][0]["origin"][1]
                if x < 460 and y0 == 332.6:
                    bases["n"].append((x, y))
                elif x < 460 and y0 == 343.0:
                    bases["t"].append((x, y))
                elif x < 460 and y0 == 358.4:
                    bases["v"].append((x, y))
    assert len(bases["n"]) == 3 and len(bases["t"]) == 3 and len(bases["v"]) == 3, bases

    apply(p)  # now all redactions are in place

    # cover the navy card interior and redraw 4 columns on top
    p.draw_rect(pymupdf.Rect(40, 327.5, 450, 366.5), color=None,
                fill=(0.043, 0.122, 0.227), overlay=True)
    cols = [46.8, 145.0, 243.3, 341.6]
    nums = ["1", "2", "3", "4"]
    titles = ["Per-bottle security fee", "Fraud-hotspot analytics",
              "Phase-2 cap licensing", "Scan-to-Earn vouchers"]
    values = ["Rs 0.20–0.30 / bottle", "Rs 3–10 lakh / plant / yr",
              "unit royalty, 2028+", "Rs 0.10–0.25 / scan"]
    for i, cx in enumerate(cols):
        src = min(i, 2)
        bn = bases["n"][src][1]
        bt = bases["t"][src][1]
        bv = bases["v"][src][1]
        p.insert_text(pymupdf.Point(cx + 4.4, bn), nums[i], fontname="djvb",
                      fontsize=3.5, color=(1, 1, 1), overlay=True)
        p.insert_text(pymupdf.Point(cx, bt), titles[i], fontname="djvb",
                      fontsize=4.1, color=(1, 1, 1), overlay=True)
        p.insert_text(pymupdf.Point(cx, bv), values[i], fontname="djvr",
                      fontsize=4.0, color=(0x93 / 255, 0xc5 / 255, 0xfd / 255),
                      overlay=True)
    tmp = DECK + ".new"
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    os.replace(tmp, DECK)
    doc = None
    print("deck saved")

# ---------------------------------------------------------------- handout
def edit_handout():
    doc = pymupdf.open(HANDOUT)
    p = doc[0]
    replace_span(p, "R S 1 5 B O T T L E S",
                 lambda t: t.replace("R S 1 5 B O T T L E S",
                                     "R S 1 4 – 1 5 B O T T L E S"), expand=60)
    replace_span(p, "MRP Rs 15 ·",
                 lambda t: t.replace("MRP Rs 15", "MRP Rs 14–15"), expand=16)
    replace_span(p, "(planning estimates, 40 Cr bottles/yr scale)",
                 lambda t: t.replace("(planning estimates, 40 Cr bottles/yr scale)",
                                     "(planning estimates · 19 plants · ~18.4L/day, PIB 5 Aug 2026)"),
                 expand=70)
    replace_value(p, "Rs 0.25–0.35", "Rs 0.28–0.35")
    replace_value(p, "Rs 0.15–0.20", "Rs 0.15–0.18")
    replace_value(p, "Rs 0.20–0.30", "Rs 0.20–0.25")
    apply(p)

    # scan-to-earn line inside the business-model block (above the math line)
    ensure_fonts(p)
    (mx, my), _ = origin_of(p, "IRCTC (Rail Neer)")
    st = span_style(p, "IRCTC (Rail Neer)")
    ascent = my - st[0].y0
    baseline = 587.6 + ascent
    x0 = 345.3
    t1 = "Scan-to-Earn partners"
    t2 = " — brand-funded per GREEN scan (Rs 0.10–0.25)"
    p.insert_text(pymupdf.Point(x0, baseline), t1, fontname="djvb", fontsize=4.8,
                  color=(0x93 / 255, 0xc5 / 255, 0xfd / 255), overlay=True)
    fnt = pymupdf.Font(fontfile=DJV_B)
    w = fnt.text_length(t1, fontsize=4.8)
    print("business-block fill:", [round(c, 3) for c in find_fill(
        p, pymupdf.Rect(x0, 587.0, x0 + 200, 594.0))])
    p.insert_text(pymupdf.Point(x0 + w, baseline), t2, fontname="djvr", fontsize=4.8,
                  color=(0xcb / 255, 0xd5 / 255, 0xe1 / 255), overlay=True)
    tmp = HANDOUT + ".new"
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    os.replace(tmp, HANDOUT)
    doc = None
    print("handout saved")

# ---------------------------------------------------------------- stickers
def replay_fill(page, rect, new_color):
    for d in page.get_drawings():
        r = d["rect"]
        if (abs(r.x0 - rect[0]) < 1 and abs(r.y0 - rect[1]) < 1
                and abs(r.x1 - rect[2]) < 1 and abs(r.y1 - rect[3]) < 1
                and d.get("fill") is not None):
            shape = page.new_shape()
            for it in d["items"]:
                if it[0] == "l":
                    shape.draw_line(it[1], it[2])
                elif it[0] == "c":
                    shape.draw_bezier(it[1], it[2], it[3], it[4])
                elif it[0] == "re":
                    shape.draw_rect(it[1])
                elif it[0] == "qu":
                    shape.draw_quad(it[1])
            shape.finish(fill=new_color, color=None)
            shape.commit(overlay=True)
            return True
    return False

def amber_drawings(page):
    out = []
    for d in page.get_drawings():
        f = d.get("fill")
        if f is None:
            continue
        r, g, b = f[:3]
        if r > 0.65 and 0.35 < g < 0.75 and b < 0.35 and r > b + 0.3:
            out.append(d)
    return out

def edit_stickers():
    doc = pymupdf.open(STICKERS)

    # page 0 — green banner wording
    p = doc[0]
    ensure_fonts(p)
    replace_span(p, "AMBER on same-device retry",
                 lambda t: t.replace("AMBER on same-device retry",
                                     "RED on same-device retry"))
    apply(p)

    # page 2 — section C bar + badge: amber shapes -> red, wording -> RED
    p = doc[2]
    ensure_fonts(p)
    ambers = amber_drawings(p)
    print("p2 amber shapes:",
          [(round(d["rect"].x0, 1), round(d["rect"].y0, 1),
            round(d["rect"].x1, 1), round(d["rect"].y1, 1)) for d in ambers])
    red_ref = None
    for d in p.get_drawings():
        f = d.get("fill")
        if f and f[0] > 0.7 and f[1] < 0.3 and f[2] < 0.3:
            r = d["rect"]
            if r.height > 8 and r.width > 200:
                red_ref = tuple(f[:3])
                break
    assert red_ref, "section B red not found"
    print("red ref:", [round(c, 3) for c in red_ref])
    for d in ambers:
        if d["rect"].height > 8:
            r = d["rect"]
            assert replay_fill(p, (r.x0, r.y0, r.x1, r.y1), red_ref), f"replay {r}"
    replace_span(p, "SECTION C — 0017 ROUTE MISMATCH (AMBER)",
                 lambda t: t.replace("(AMBER)", "(RED)"), align=1, fill=red_ref,
                 font_override="djvb")
    replace_span(p, "ROUTE MISMATCH • AMBER",
                 lambda t: t.replace("AMBER", "RED"), align=1, fill=red_ref,
                 font_override="djvb")
    apply(p)
    tmp = STICKERS + ".new"
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    os.replace(tmp, STICKERS)
    doc = None
    print("stickers saved")

# ---------------------------------------------------------------- tent
def edit_tent():
    doc = pymupdf.open(TENT)
    p = doc[0]
    libfile = None
    for f in p.get_fonts(full=True):
        if "LiberationSans-Bold" in (f[3] or "") or "LiberationSans-Bold" in (f[4] or ""):
            _n, _e, _t, buf = doc.extract_font(f[0])
            if buf:
                libfile = "/tmp/LiberationSans-Bold.ttf"
                open(libfile, "wb").write(buf)
                break
    assert libfile, "Liberation font not found in tent PDF"
    FFILE["libb"] = libfile
    rect, size, col, font, text = span_style(p, "AMBER")
    f = find_fill(p, rect)
    # include the separate trailing '.' span (originally at x145.8-147.8)
    r = pymupdf.Rect(rect.x0 - 0.4, rect.y0 - 0.4, 147.9, rect.y1 + 0.4)
    _queue_text(p, rect, "RED.", size, col, "hebo", 0)
    _redact_only(p, r, f)
    apply(p)
    tmp = TENT + ".new"
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    os.replace(tmp, TENT)
    doc = None
    print("tent saved")

# ---------------------------------------------------------------- verify
def verify():
    def alltext(path):
        d = pymupdf.open(path)
        t = "\n".join(pg.get_text() for pg in d)
        d.close()
        return t

    checks = [
        (DECK,
         ["The Rs 14–15 bottle", "a Rs 14–15 bottle in under 30 seconds",
          "MRP Rs 14–15", "19-plant scale (~18.4L bottles/day)",
          "~18.4", "lakh bottles / day", "PIB, 5 Aug 2026",
          "Rs 14–15", "Rs 0.28–0.35  (~2%)", "Rs 0.15–0.18  (~1%)",
          "Rs 0.20–0.25  (~2%)", "ONE Rs 14–15 BOTTLE",
          "Scan-to-Earn vouchers", "Rs 0.10–0.25 / scan",
          "Rs 0.20–0.30 / bottle", "adoption up, Rs 0 cost to Railways"],
         ["The Rs 15 bottle", "MRP Rs 15", "~40 Cr", "bottles per year",
          "addressable volume", "Rs 0.15–0.40", "Rs 15.00",
          "Rs 0.25–0.35  (~2%)", "Rs 0.15–0.20  (~1%)", "Rs 0.20–0.30  (~2%)",
          "ONE Rs 15 BOTTLE", "of a Rs 15 bottle", "~40 Cr bottles/yr scale"]),
        (HANDOUT,
         ["R S 1 4 – 1 5 B O T T L E S", "MRP Rs 14–15",
          "19 plants · ~18.4L/day, PIB 5 Aug 2026",
          "Rs 0.28–0.35", "Rs 0.15–0.18", "Rs 0.20–0.25",
          "Scan-to-Earn partners", "Rs 0.10–0.25"],
         ["R S 1 5 B O T T L E S", "MRP Rs 15", "40 Cr bottles/yr scale",
          "Rs 0.25–0.35", "Rs 0.15–0.20", "Rs 0.20–0.30"]),
        (STICKERS,
         ["RED on same-device retry", "ROUTE MISMATCH • RED",
          "(RED)  •  0018 RECALLED BATCH (RED)"],
         ["AMBER", "Amber", "amber"]),
        (TENT, ["RED"], ["AMBER", "Amber", "amber"]),
    ]
    ok = True
    for path, must, mustnot in checks:
        t = alltext(path)
        for s in must:
            if s not in t:
                print(f"MISSING in {os.path.basename(path)}: {s!r}")
                ok = False
        for s in mustnot:
            if s in t:
                print(f"STILL PRESENT in {os.path.basename(path)}: {s!r}")
                ok = False
    return ok

if __name__ == "__main__":
    edit_deck()
    edit_handout()
    edit_stickers()
    edit_tent()
    if verify():
        print("VERIFY: ALL OK")
    else:
        print("VERIFY: FAILURES")
        sys.exit(1)
