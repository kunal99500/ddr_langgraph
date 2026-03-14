"""
DDR PDF Report Exporter
Converts structured DDR JSON into a professional PDF report using ReportLab.
"""

import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, Image
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import KeepTogether

# ── Brand colours ──────────────────────────────────────────────────────────────
NAVY      = colors.HexColor("#1B3A6B")
TEAL      = colors.HexColor("#1A7D8C")
LIGHT_BG  = colors.HexColor("#F0F4F8")
CRITICAL  = colors.HexColor("#C0392B")
HIGH      = colors.HexColor("#E67E22")
MEDIUM    = colors.HexColor("#F1C40F")
LOW       = colors.HexColor("#27AE60")
WHITE     = colors.white
MID_GRAY  = colors.HexColor("#7F8C8D")
DARK_TEXT = colors.HexColor("#2C3E50")

SEVERITY_COLOURS = {
    "Critical": CRITICAL,
    "High":     HIGH,
    "Medium":   MEDIUM,
    "Low":      LOW,
}

PRIORITY_COLOURS = {
    "Immediate":  CRITICAL,
    "Short-term": HIGH,
    "Long-term":  colors.HexColor("#2980B9"),
}


def _styles():
    base = getSampleStyleSheet()
    custom = {}

    def add(name, **kw):
        s = ParagraphStyle(name, parent=base["Normal"], **kw)
        custom[name] = s

    add("CoverTitle",  fontName="Helvetica-Bold",  fontSize=24,
        textColor=WHITE,   alignment=TA_CENTER, spaceAfter=6)
    add("CoverSub",    fontName="Helvetica",        fontSize=13,
        textColor=WHITE,   alignment=TA_CENTER, spaceAfter=4)
    add("CoverMeta",   fontName="Helvetica",        fontSize=10,
        textColor=colors.HexColor("#D6EAF8"), alignment=TA_CENTER)

    add("SectionHead", fontName="Helvetica-Bold",   fontSize=14,
        textColor=NAVY,    spaceBefore=16, spaceAfter=6, leftIndent=0)
    add("AreaHead",    fontName="Helvetica-Bold",   fontSize=11,
        textColor=TEAL,    spaceBefore=10, spaceAfter=4)
    add("Body",        fontName="Helvetica",         fontSize=9.5,
        textColor=DARK_TEXT, leading=14, alignment=TA_JUSTIFY, spaceAfter=4)
    add("BulletItem",  fontName="Helvetica",         fontSize=9.5,
        textColor=DARK_TEXT, leading=14, leftIndent=16, firstLineIndent=-12, spaceAfter=3)
    add("Caption",     fontName="Helvetica-Oblique", fontSize=8,
        textColor=MID_GRAY, alignment=TA_CENTER, spaceAfter=4)
    add("TableHead",   fontName="Helvetica-Bold",    fontSize=9.5,
        textColor=WHITE)
    add("TableCell",   fontName="Helvetica",          fontSize=9,
        textColor=DARK_TEXT, leading=13)
    add("NotAvail",    fontName="Helvetica-Oblique",  fontSize=9,
        textColor=MID_GRAY)
    add("Footer",      fontName="Helvetica",           fontSize=8,
        textColor=MID_GRAY, alignment=TA_CENTER)

    return custom


def _bullet(text, styles):
    return Paragraph(f"<bullet>\u2022</bullet> {text}", styles["BulletItem"])


def _section_header(title, styles, story):
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=4))
    story.append(Paragraph(title, styles["SectionHead"]))


# ── Cover Page ─────────────────────────────────────────────────────────────────
def _cover_page(ddr: dict, story: list, styles: dict, page_w: float, page_h: float):
    prop = ddr.get("property_info", {})

    # Coloured header block simulated via table
    header_data = [[
        Paragraph("DETAILED DIAGNOSTIC REPORT", styles["CoverTitle"]),
    ]]
    header_table = Table(header_data, colWidths=[page_w - 2 * inch])
    header_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TOPPADDING",    (0, 0), (-1, -1), 36),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 36),
        ("LEFTPADDING",   (0, 0), (-1, -1), 24),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 24),
        ("ROUNDEDCORNERS", [8]),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 16))

    meta = [
        ["Property",          prop.get("name", "Not Available")],
        ["Inspection Date",   prop.get("inspection_date", "Not Available")],
        ["Report ID",         prop.get("report_id", "Not Available")],
        ["Inspector",         prop.get("inspector", "Not Available")],
        ["Thermal Technician",prop.get("thermal_technician", "Not Available")],
    ]
    meta_table = Table(meta, colWidths=[2.2 * inch, page_w - 2 * inch - 2.2 * inch])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (0, -1), LIGHT_BG),
        ("FONTNAME",      (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",      (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 0), (-1, -1), 10),
        ("TEXTCOLOR",     (0, 0), (0, -1), NAVY),
        ("TEXTCOLOR",     (1, 0), (1, -1), DARK_TEXT),
        ("TOPPADDING",    (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(meta_table)
    story.append(PageBreak())


# ── Section 1: Property Issue Summary ─────────────────────────────────────────
def _property_summary(ddr, story, styles):
    _section_header("1. Property Issue Summary", styles, story)
    summary = ddr.get("property_issue_summary", "Not Available")
    story.append(Paragraph(summary, styles["Body"]))
    story.append(Spacer(1, 8))


# ── Section 2: Area-wise Observations ─────────────────────────────────────────
def _area_observations(ddr, story, styles, image_map):
    _section_header("2. Area-wise Observations", styles, story)

    for area_item in ddr.get("area_observations", []):
        area_name = area_item.get("area", "Unknown Area")
        story.append(Paragraph(area_name, styles["AreaHead"]))

        # Visual observations
        for obs in area_item.get("observations", []):
            story.append(_bullet(obs, styles))

        # Thermal findings
        thermal = area_item.get("thermal_findings", "")
        if thermal:
            story.append(Spacer(1, 4))
            therm_data = [[ Paragraph("<b>Thermal Findings:</b> " + thermal, styles["Body"]) ]]
            t = Table(therm_data, colWidths=["100%"])
            t.setStyle(TableStyle([
                ("BACKGROUND",  (0,0),(-1,-1), colors.HexColor("#E8F6F8")),
                ("LEFTPADDING", (0,0),(-1,-1), 10),
                ("RIGHTPADDING",(0,0),(-1,-1), 10),
                ("TOPPADDING",  (0,0),(-1,-1), 6),
                ("BOTTOMPADDING",(0,0),(-1,-1), 6),
                ("BOX",         (0,0),(-1,-1), 1, TEAL),
            ]))
            story.append(t)

        # Images (if available)
        for ref in area_item.get("image_refs", []):
            if ref in image_map and os.path.exists(image_map[ref]):
                try:
                    img = Image(image_map[ref], width=4 * inch, height=2.5 * inch,
                                kind="proportional")
                    story.append(Spacer(1, 4))
                    story.append(img)
                    story.append(Paragraph(f"Image: {ref}", styles["Caption"]))
                except Exception:
                    story.append(Paragraph(f"[Image: {ref} – could not load]", styles["NotAvail"]))
            else:
                story.append(Paragraph(f"Image Not Available ({ref})", styles["NotAvail"]))

        story.append(Spacer(1, 8))


# ── Section 3: Probable Root Causes ───────────────────────────────────────────
def _root_causes(ddr, story, styles):
    _section_header("3. Probable Root Causes", styles, story)
    causes = ddr.get("probable_root_causes", [])
    if not causes:
        story.append(Paragraph("Not Available", styles["NotAvail"]))
        return

    rows = [[
        Paragraph("Issue", styles["TableHead"]),
        Paragraph("Root Cause", styles["TableHead"]),
    ]]
    for c in causes:
        rows.append([
            Paragraph(c.get("issue", ""), styles["TableCell"]),
            Paragraph(c.get("root_cause", ""), styles["TableCell"]),
        ])

    t = Table(rows, colWidths=[2.3 * inch, 4.4 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ("FONTNAME",      (0, 0), (-1,  0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))


# ── Section 4: Severity Assessment ────────────────────────────────────────────
def _severity_assessment(ddr, story, styles):
    _section_header("4. Severity Assessment", styles, story)
    items = ddr.get("severity_assessment", [])
    if not items:
        story.append(Paragraph("Not Available", styles["NotAvail"]))
        return

    rows = [[
        Paragraph("Area", styles["TableHead"]),
        Paragraph("Severity", styles["TableHead"]),
        Paragraph("Reasoning", styles["TableHead"]),
    ]]
    for item in items:
        sev = item.get("severity", "Low")
        col = SEVERITY_COLOURS.get(sev, LOW)
        rows.append([
            Paragraph(item.get("area", ""), styles["TableCell"]),
            Paragraph(f"<b>{sev}</b>", ParagraphStyle("SevCell",
                parent=styles["TableCell"], textColor=col, fontName="Helvetica-Bold")),
            Paragraph(item.get("reasoning", ""), styles["TableCell"]),
        ])

    t = Table(rows, colWidths=[2.0 * inch, 1.0 * inch, 3.7 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))


# ── Section 5: Recommended Actions ────────────────────────────────────────────
def _recommended_actions(ddr, story, styles):
    _section_header("5. Recommended Actions", styles, story)
    actions = ddr.get("recommended_actions", [])
    if not actions:
        story.append(Paragraph("Not Available", styles["NotAvail"]))
        return

    rows = [[
        Paragraph("Priority", styles["TableHead"]),
        Paragraph("Area", styles["TableHead"]),
        Paragraph("Action", styles["TableHead"]),
    ]]
    for a in actions:
        prio = a.get("priority", "Long-term")
        col  = PRIORITY_COLOURS.get(prio, colors.HexColor("#2980B9"))
        rows.append([
            Paragraph(f"<b>{prio}</b>", ParagraphStyle("PrioCell",
                parent=styles["TableCell"], textColor=col, fontName="Helvetica-Bold")),
            Paragraph(a.get("area", ""), styles["TableCell"]),
            Paragraph(a.get("action", ""), styles["TableCell"]),
        ])

    t = Table(rows, colWidths=[1.2 * inch, 1.8 * inch, 3.7 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))


# ── Section 6: Additional Notes ───────────────────────────────────────────────
def _additional_notes(ddr, story, styles):
    _section_header("6. Additional Notes", styles, story)
    notes = ddr.get("additional_notes", [])
    if not notes:
        story.append(Paragraph("Not Available", styles["NotAvail"]))
    else:
        for n in notes:
            story.append(_bullet(n, styles))
    story.append(Spacer(1, 8))


# ── Section 7: Missing / Unclear ──────────────────────────────────────────────
def _missing_info(ddr, story, styles):
    _section_header("7. Missing or Unclear Information", styles, story)
    items = ddr.get("missing_or_unclear", [])
    if not items:
        story.append(Paragraph("No missing information identified.", styles["Body"]))
    else:
        for item in items:
            story.append(_bullet(item, styles))
    story.append(Spacer(1, 8))


# ── Page header / footer callback ─────────────────────────────────────────────
def _make_header_footer(prop_name, report_id):
    def on_page(canvas, doc):
        canvas.saveState()
        w, h = A4
        # Header bar
        canvas.setFillColor(NAVY)
        canvas.rect(0, h - 0.5 * inch, w, 0.5 * inch, fill=1, stroke=0)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.setFillColor(WHITE)
        canvas.drawString(0.5 * inch, h - 0.32 * inch, "DETAILED DIAGNOSTIC REPORT")
        canvas.drawRightString(w - 0.5 * inch, h - 0.32 * inch, prop_name)

        # Footer
        canvas.setFillColor(MID_GRAY)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(0.5 * inch, 0.35 * inch, f"Report ID: {report_id}")
        canvas.drawCentredString(w / 2, 0.35 * inch, f"Page {doc.page}")
        canvas.drawRightString(w - 0.5 * inch, 0.35 * inch, "Confidential")
        canvas.restoreState()
    return on_page


# ── Main export function ───────────────────────────────────────────────────────
def export_pdf(ddr: dict, output_path: str, image_map: dict = None):
    """
    Generate a professional DDR PDF report.

    Args:
        ddr: Structured DDR data dictionary.
        output_path: Where to save the PDF.
        image_map: Dict mapping image_ref (e.g. "THERM-001") to local file path.
    """
    if image_map is None:
        image_map = {}

    prop  = ddr.get("property_info", {})
    pname = prop.get("name", "Property")
    rid   = prop.get("report_id", "DDR-REPORT")

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = _styles()
    story  = []

    page_w = A4[0] - 1.5 * inch   # content width
    page_h = A4[1]

    _cover_page(ddr, story, styles, page_w, page_h)
    _property_summary(ddr, story, styles)
    _area_observations(ddr, story, styles, image_map)
    _root_causes(ddr, story, styles)
    _severity_assessment(ddr, story, styles)
    _recommended_actions(ddr, story, styles)
    _additional_notes(ddr, story, styles)
    _missing_info(ddr, story, styles)

    doc.build(story, onFirstPage=_make_header_footer(pname, rid),
              onLaterPages=_make_header_footer(pname, rid))
    return output_path
