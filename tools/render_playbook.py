#!/usr/bin/env python3
"""Render stall-kit/STALL_PLAYBOOK_AND_QA.md -> STALL_PLAYBOOK_AND_QA.pdf
(ReportLab, Helvetica family + Courier for ASCII-art fences, per-page header/footer
matching the original playbook look.)"""
import os, re, sys
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                Preformatted, PageBreak)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "stall-kit", "STALL_PLAYBOOK_AND_QA.md")
OUT = os.path.join(ROOT, "stall-kit", "STALL_PLAYBOOK_AND_QA.pdf")

NAVY = HexColor("#0B1F3A")
GREEN = HexColor("#16A34A")
RED = HexColor("#DC2626")
GRAY = HexColor("#64748B")

HDR_TITLE = "RAILSURE — STALL PLAYBOOK & JURY Q&A"
HDR_SUB = ("SBI Youth Ideathon 2026 Grand Finale  ·  IIT Delhi  ·  16 December 2026"
           "  ·  Jayant Kumar  ·  UID 123213  ·  SID YI26-13230")
HDR_GREEN = "GREEN / RED BUILD"
HDR_RED = ("NO BRIDGESEAL  =  DO NOT BUY    ONE TEAR · ONE SCAN · GREEN OR RED"
           " — NO THIRD COLOUR, NO GRACE PERIOD")
FTR = ("Top 60 College Finalist (Top 120 overall)  ·  Sole College Finalist —"
       " IRCTC Safe Drinking Water Challenge")


def rich(text):
    t = escape(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", t)
    t = t.replace("`", "")
    return t


def header_footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    y = h - 34
    canvas.setFillColor(NAVY)
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawString(40, y, HDR_TITLE)
    canvas.setFillColor(GRAY)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(40, y - 11, HDR_SUB)
    canvas.setFillColor(GREEN)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.drawString(40, y - 22, HDR_GREEN)
    canvas.setFillColor(RED)
    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.drawString(40, y - 32, HDR_RED)
    canvas.setFillColor(GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(w - 40, y, f"Page {canvas.getPageNumber()}")
    canvas.setStrokeColor(HexColor("#CBD5E1"))
    canvas.setLineWidth(0.6)
    canvas.line(40, y - 38, w - 40, y - 38)
    canvas.setFillColor(GRAY)
    canvas.setFont("Helvetica", 6.5)
    canvas.drawString(40, 26, FTR)
    canvas.restoreState()


def parse(md_text):
    lines = md_text.splitlines()
    out, i, n = [], 0, len(lines)
    st_body = ParagraphStyle("body", fontName="Helvetica", fontSize=8.7,
                             leading=11.4, textColor=HexColor("#0F172A"),
                             spaceAfter=4)
    st_h1 = ParagraphStyle("h1", parent=st_body, fontName="Helvetica-Bold",
                           fontSize=15, leading=18, textColor=NAVY,
                           spaceBefore=2, spaceAfter=6)
    st_h2 = ParagraphStyle("h2", parent=st_body, fontName="Helvetica-Bold",
                           fontSize=11, leading=13.5, textColor=NAVY,
                           spaceBefore=9, spaceAfter=4)
    st_quote = ParagraphStyle("quote", parent=st_body, leftIndent=12,
                              rightIndent=8, spaceBefore=2, spaceAfter=3)
    st_bullet = ParagraphStyle("bullet", parent=st_body, leftIndent=14,
                               bulletIndent=3, spaceAfter=1.5)
    st_lead = ParagraphStyle("lead", parent=st_body, spaceBefore=5,
                             spaceAfter=2)
    while i < n:
        ln = lines[i]
        if ln.strip() == "":
            i += 1
            continue
        if ln.strip() == "---":
            out.append(Spacer(1, 5))
            i += 1
            continue
        if ln.startswith("```"):
            i += 1
            buf = []
            while i < n and not lines[i].startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            out.append(Spacer(1, 2))
            out.append(Preformatted("\n".join(buf),
                                    ParagraphStyle(
                                        "code", fontName="Courier",
                                        fontSize=6.6, leading=7.6,
                                        textColor=HexColor("#0F172A"))))
            out.append(Spacer(1, 4))
            continue
        if ln.startswith("# "):
            out.append(Paragraph(rich(ln[2:]), st_h1))
            i += 1
            continue
        if ln.startswith("## "):
            out.append(Paragraph(rich(ln[3:]), st_h2))
            i += 1
            continue
        if ln.startswith("### "):
            out.append(Paragraph(rich(ln[4:]), st_h2))
            i += 1
            continue
        if ln.startswith("> "):
            buf = [ln[2:]]
            i += 1
            while i < n and lines[i].startswith("> "):
                buf.append(lines[i][2:])
                i += 1
            out.append(Paragraph(rich(" ".join(buf)), st_quote))
            continue
        if ln.startswith("- "):
            while i < n and lines[i].startswith("- "):
                out.append(Paragraph(rich(lines[i][2:]), st_bullet,
                                     bulletText="•"))
                i += 1
            continue
        # standalone bold line (title-block metadata) -> its own paragraph
        if re.match(r"^\*\*[^*].*\*\*$", ln):
            out.append(Paragraph(rich(ln), st_body))
            i += 1
            continue
        # paragraph: gather until blank / structural line
        buf = [ln]
        i += 1
        while i < n and lines[i].strip() != "" and \
                not lines[i].startswith(("# ", "## ", "> ", "- ", "```")) \
                and lines[i].strip() != "---":
            buf.append(lines[i])
            i += 1
        text = " ".join(x.strip() for x in buf)
        style = st_lead if re.match(r"^\*\*[^*]+\*\*[:.]?$", text) else st_body
        out.append(Paragraph(rich(text), style))
    return out


def main():
    md = open(MD, encoding="utf-8").read()
    story = parse(md)
    doc = SimpleDocTemplate(OUT, pagesize=A4,
                            leftMargin=40, rightMargin=40,
                            topMargin=76, bottomMargin=44,
                            title="RailSure — Stall Playbook & Jury Q&A",
                            author="Jayant Kumar")
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
