"""
PDF report module.
"""

import html
import time
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    LongTable,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from .spt_correction import hammer_percentage
from .uplift_check import uplift_check

NAVY = colors.HexColor("#203F63")
BLUE = colors.HexColor("#376A99")
LIGHT_BLUE = colors.HexColor("#DCE6F1")
ALT_ROW = colors.HexColor("#F2F5F9")
MAIN_TEXT = colors.HexColor("#202124")
SECONDARY_TEXT = colors.HexColor("#626B75")
BORDER = colors.HexColor("#C8D1DC")
WHITE = colors.white

PAGE_MARGIN = 15 * mm
HEADER_SPACE = 19 * mm
FOOTER_SPACE = 17 * mm


class NumberedCanvas(Canvas):
    """Draw continuous page numbering after the total page count is known."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._page_states = []

    def showPage(self):
        self._page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._page_states)
        for state in self._page_states:
            self.__dict__.update(state)
            page_width, _ = self._pagesize
            self.saveState()
            self.setFont("Helvetica", 7.5)
            self.setFillColor(SECONDARY_TEXT)
            self.drawRightString(
                page_width - PAGE_MARGIN,
                7 * mm,
                f"Page {self._pageNumber} of {total_pages}",
            )
            self.restoreState()
            Canvas.showPage(self)
        Canvas.save(self)


def _number(value, digits=2):
    if value is None:
        return "Not available"
    try:
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return str(value)


def _escaped(value):
    return html.escape(str(value), quote=False)


def _paragraph(value, style):
    if isinstance(value, Paragraph):
        return value
    return Paragraph(_escaped(value), style)


def _styles():
    base = getSampleStyleSheet()
    return {
        "body": ParagraphStyle(
            "EngineeringBody",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=MAIN_TEXT,
            spaceAfter=2.2 * mm,
        ),
        "small": ParagraphStyle(
            "EngineeringSmall",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=7.4,
            leading=9.2,
            textColor=MAIN_TEXT,
        ),
        "title": ParagraphStyle(
            "CoverTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=27,
            textColor=WHITE,
            alignment=TA_LEFT,
        ),
        "subtitle": ParagraphStyle(
            "CoverSubtitle",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=14,
            textColor=WHITE,
            alignment=TA_LEFT,
        ),
        "section": ParagraphStyle(
            "EngineeringSection",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=17,
            textColor=NAVY,
            spaceBefore=4 * mm,
            spaceAfter=1.5 * mm,
            keepWithNext=True,
        ),
        "subsection": ParagraphStyle(
            "EngineeringSubsection",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=12,
            textColor=BLUE,
            spaceBefore=3 * mm,
            spaceAfter=1.5 * mm,
            keepWithNext=True,
        ),
        "table_header": ParagraphStyle(
            "EngineeringTableHeader",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.6,
            leading=9,
            textColor=WHITE,
            alignment=TA_LEFT,
        ),
        "table_cell": ParagraphStyle(
            "EngineeringTableCell",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=7.4,
            leading=9.1,
            textColor=MAIN_TEXT,
            spaceAfter=0,
        ),
        "table_cell_right": ParagraphStyle(
            "EngineeringTableCellRight",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=7.4,
            leading=9.1,
            textColor=MAIN_TEXT,
            alignment=TA_RIGHT,
            spaceAfter=0,
        ),
        "table_label": ParagraphStyle(
            "EngineeringTableLabel",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.6,
            leading=9.1,
            textColor=NAVY,
            spaceAfter=0,
        ),
        "consolidated_header": ParagraphStyle(
            "ConsolidatedTableHeader",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=5.8,
            leading=6.8,
            textColor=WHITE,
            alignment=TA_LEFT,
            spaceAfter=0,
        ),
        "consolidated_cell": ParagraphStyle(
            "ConsolidatedTableCell",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=6.2,
            leading=7.1,
            textColor=MAIN_TEXT,
            spaceAfter=0,
        ),
        "consolidated_label": ParagraphStyle(
            "ConsolidatedTableLabel",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7,
            leading=8,
            textColor=NAVY,
            spaceAfter=0,
        ),
        "cover_meta_label": ParagraphStyle(
            "CoverMetaLabel",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=NAVY,
            spaceAfter=0,
        ),
    }


def _make_table(rows, widths, styles, repeat_rows=1, alignments=None):
    data = []
    for row_index, row in enumerate(rows):
        style = styles["table_header"] if row_index == 0 else styles["table_cell"]
        data.append([_paragraph(value, style) for value in row])

    table = LongTable(
        data,
        colWidths=widths,
        repeatRows=repeat_rows,
        hAlign="LEFT",
        splitByRow=1,
    )
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for row_index in range(1, len(data)):
        if row_index % 2 == 0:
            commands.append(("BACKGROUND", (0, row_index), (-1, row_index), ALT_ROW))
    if alignments:
        for column, alignment in enumerate(alignments):
            commands.append(("ALIGN", (column, 1), (column, -1), alignment))
    table.setStyle(TableStyle(commands))
    return table


def _key_value_table(rows, styles, widths):
    data = [
        [_paragraph(label, styles["table_label"]), _paragraph(value, styles["table_cell"])]
        for label, value in rows
    ]
    table = Table(data, colWidths=widths, hAlign="LEFT")
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT_BLUE),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for row_index in range(1, len(data), 2):
        commands.append(("BACKGROUND", (1, row_index), (1, row_index), ALT_ROW))
    table.setStyle(TableStyle(commands))
    return table


def _section(story, number, title, styles):
    story.append(Paragraph(f"{number}. {_escaped(title)}", styles["section"]))
    story.append(HRFlowable(width="100%", thickness=1.1, color=NAVY, spaceAfter=3 * mm))


def _switch_template(story, template_id):
    story.append(NextPageTemplate(template_id))
    story.append(PageBreak())


def _draw_header_footer(project_name, generated_at):
    def draw(canvas, _document):
        page_width, page_height = canvas._pagesize
        canvas.saveState()
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.65)
        canvas.line(
            PAGE_MARGIN,
            page_height - 13 * mm,
            page_width - PAGE_MARGIN,
            page_height - 13 * mm,
        )
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(NAVY)
        canvas.drawString(
            PAGE_MARGIN,
            page_height - 9 * mm,
            (
                "PILE FOUNDATION ANALYSIS REPORT"
                if _document.page == 1
                else "PILE FOUNDATION ANALYSIS"
            ),
        )
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(SECONDARY_TEXT)
        canvas.drawRightString(
            page_width - PAGE_MARGIN,
            page_height - 9 * mm,
            project_name[:70],
        )
        canvas.line(PAGE_MARGIN, 13 * mm, page_width - PAGE_MARGIN, 13 * mm)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(
            PAGE_MARGIN,
            7 * mm,
            f"Generated {generated_at:%d %b %Y %H:%M}",
        )
        canvas.restoreState()

    return draw


def _reserve_pdf_path(output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    while True:
        stamp = datetime.now()
        filename = f"pile_foundation_spt_{stamp:%y%m%d_%H%M%S}.pdf"
        pdf_path = output_dir / filename
        try:
            handle = pdf_path.open("xb")
            return pdf_path, stamp, handle
        except FileExistsError:
            time.sleep(1.05)


def _add_cover(story, styles, project, source, generated_at, p, portrait_width):
    title = Paragraph("PILE FOUNDATION<br/>ANALYSIS REPORT", styles["title"])
    subtitle = Paragraph(
        "SPT-Based Axial Capacity Assessment<br/>"
        "Bored and Driven Precast Piles",
        styles["subtitle"],
    )
    banner = Table([[title], [subtitle]], colWidths=[portrait_width])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("LEFTPADDING", (0, 0), (-1, -1), 10 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10 * mm),
        ("TOPPADDING", (0, 0), (0, 0), 9 * mm),
        ("BOTTOMPADDING", (0, 0), (0, 0), 3 * mm),
        ("TOPPADDING", (0, 1), (0, 1), 1 * mm),
        ("BOTTOMPADDING", (0, 1), (0, 1), 9 * mm),
    ]))
    story.extend([Spacer(1, 10 * mm), banner, Spacer(1, 8 * mm)])
    metadata = [
        ("Project", project),
        ("Location", p.get("location") or "Not provided"),
        ("Prepared by", p.get("prepared_by") or "Not provided"),
        ("Input workbook", Path(source).name),
        ("Report generated", generated_at.strftime("%d %B %Y, %H:%M:%S")),
        ("Analysis method", "SPT-based pile capacity formulas from the supplied reference"),
        ("Units", "m, kPa, kN, kg/m3"),
    ]
    story.append(_key_value_table(metadata, styles, [43 * mm, portrait_width - 43 * mm]))
    story.append(Spacer(1, 8 * mm))
def _add_executive_summary(story, styles, results, p, portrait_width):
    _section(story, 2, "Executive Summary", styles)
    story.append(Paragraph(
        f"The application evaluated {len(results)} borehole(s) at the specified "
        f"pile diameter {_number(p['diameter'], 3)} m and design length "
        f"{_number(p['length'])} m. Allowable axial capacities below are calculated "
        "at that design pile length using the stated factor of safety.",
        styles["body"],
    ))
    rows = [[
        "Borehole",
        "Bored Qallow (kN)",
        "Driven Qallow (kN)",
        "Higher calculated value",
    ]]
    for result in results:
        bored = result["piles"]["Bored"]["Qallow"]
        driven = result["piles"]["Driven"]["Qallow"]
        governing = "Bored" if bored >= driven else "Driven Precast"
        rows.append([
            result["name"],
            _number(bored),
            _number(driven),
            f"{governing} ({_number(max(bored, driven))} kN)",
        ])
    story.append(_make_table(
        rows,
        [portrait_width * 0.19, portrait_width * 0.23,
         portrait_width * 0.26, portrait_width * 0.32],
        styles,
        alignments=["LEFT", "RIGHT", "RIGHT", "LEFT"],
    ))
def _add_project_and_design(story, styles, p, source, result_count, portrait_width):
    _section(story, 3, "Project Information", styles)
    story.append(_key_value_table([
        ("Project name", p.get("name") or "Not provided"),
        ("Location", p.get("location") or "Not provided"),
        ("Prepared by", p.get("prepared_by") or "Not provided"),
        ("Source workbook", str(Path(source).resolve())),
        ("Boreholes analyzed", str(result_count)),
    ], styles, [48 * mm, portrait_width - 48 * mm]))
    _section(story, 4, "Design Parameters", styles)
    story.append(_key_value_table([
        ("Pile diameter, D", f"{_number(p['diameter'], 3)} m"),
        ("Design pile length, L", f"{_number(p['length'])} m"),
        ("Factor of safety, FS", _number(p["fs"])),
        ("Pile concrete density", f"{_number(p['density'])} kg/m3"),
        ("Hammer efficiency, eta_H", f"{hammer_percentage(p['eta_h']):.1f}%"),
        ("Borehole diameter", f"{_number(p['bore_mm'], 1)} mm"),
        ("Sampler type", p["sampler"]),
    ], styles, [48 * mm, portrait_width - 48 * mm]))
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph(
        "SPT correction uses the input hammer efficiency, borehole diameter, "
        "sampler selection, and rod length determined from test depth. Pile geometry "
        "and material weight are shown in SI units.",
        styles["body"],
    ))


CONSOLIDATED_HEADERS = [
    "Depth (ft)",
    "Depth (m)",
    "Field N Value",
    "N60",
    "N60 Average",
    "Soil Class",
    "Unit Skin Friction (f_s) (kPa)",
    "Unit End Bearing (f_b) (kPa)",
    "Skin Friction (Q_s) (kN)",
    "End Bearing (Q_b) (kN)",
    "Ultimate Pile Capacity (Q_ult) (kN)",
    "Allowable Axial Load (Q_allow) (kN)",
]


def _consolidated_analysis_rows(result):
    rows = [CONSOLIDATED_HEADERS]
    data = result["data"]
    for pile, label in (("Bored", "Bored Pile"), ("Driven", "Driven Precast Pile")):
        rows.append([label] + [""] * (len(CONSOLIDATED_HEADERS) - 1))
        for _, row in data.iterrows():
            pile_result = result["depth_results"][float(row["Depth"])][pile]
            shaft_layer = next(
                (
                    layer for layer in pile_result["layers"]
                    if layer["Top"] - 1e-6 <= row["Top"] < layer["Bottom"] - 1e-6
                ),
                None,
            )
            rows.append([
                _number(row["Depth"] / 0.3048),
                _number(row["Depth"]),
                _number(row["Field_SPT"]),
                _number(row["N60"]),
                _number(shaft_layer["N_avg"]) if shaft_layer else "",
                str(row["Class"]),
                _number(shaft_layer["fs"]) if shaft_layer else "",
                _number(pile_result["fb"]),
                _number(pile_result["Qs"]),
                _number(pile_result["Qb"]),
                _number(pile_result["Qult"]),
                _number(pile_result["Qallow"]),
            ])
    return rows


def _make_consolidated_table(rows, landscape_width, styles):
    proportions = [
        0.065, 0.065, 0.07, 0.055, 0.07, 0.10,
        0.095, 0.095, 0.09, 0.09, 0.105, 0.10,
    ]
    widths = [landscape_width * proportion for proportion in proportions]
    data = []
    section_rows = []
    for row_index, row in enumerate(rows):
        if row_index == 0:
            style = styles["consolidated_header"]
        elif row[0] in {"Bored Pile", "Driven Precast Pile"}:
            style = styles["consolidated_label"]
            section_rows.append(row_index)
        else:
            style = styles["consolidated_cell"]
        data.append([_paragraph(value, style) for value in row])

    table = LongTable(
        data,
        colWidths=widths,
        repeatRows=1,
        hAlign="LEFT",
        splitByRow=1,
    )
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]
    for row_index in range(1, len(data)):
        if row_index not in section_rows and row_index % 2 == 0:
            commands.append(("BACKGROUND", (0, row_index), (-1, row_index), ALT_ROW))
    for row_index in section_rows:
        commands.extend([
            ("SPAN", (0, row_index), (-1, row_index)),
            ("BACKGROUND", (0, row_index), (-1, row_index), LIGHT_BLUE),
            ("LEFTPADDING", (0, row_index), (-1, row_index), 5),
        ])
    table.setStyle(TableStyle(commands))
    return table


def _add_consolidated_analysis(story, styles, results, landscape_width):
    _section(story, 5, "Consolidated Borehole-wise Pile Analysis", styles)
    story.append(Paragraph(
        "N60 = Field N x eta_H x eta_B x eta_S x eta_R / 60. "
        "N60 and soil class are shown with each pile-capacity result. Each row "
        "uses its test depth as the trial pile-tip depth; boreholes and pile types "
        "are kept in separate table sections.",
        styles["body"],
    ))
    for result in results:
        story.append(Paragraph(
            f"Borehole: {_escaped(result['name'])}",
            styles["subsection"],
        ))
        story.append(_make_consolidated_table(
            _consolidated_analysis_rows(result),
            landscape_width,
            styles,
        ))
        story.append(Spacer(1, 4 * mm))


def _add_comparison(story, styles, results, portrait_width):
    _section(story, 6, "Bored vs Driven Pile Comparison", styles)
    rows = [[
        "Borehole",
        "Bored Qallow (kN)",
        "Driven Precast Qallow (kN)",
        "Higher calculated Qallow",
    ]]
    for result in results:
        bored = result["piles"]["Bored"]["Qallow"]
        driven = result["piles"]["Driven"]["Qallow"]
        selected = "Bored" if bored >= driven else "Driven Precast"
        rows.append([
            result["name"],
            _number(bored),
            _number(driven),
            f"{selected} - {_number(max(bored, driven))} kN",
        ])
    story.append(_make_table(
        rows,
        [portrait_width * 0.19, portrait_width * 0.22,
         portrait_width * 0.29, portrait_width * 0.30],
        styles,
        alignments=["LEFT", "RIGHT", "RIGHT", "LEFT"],
    ))


def _add_assumptions(story, styles):
    _section(story, 7, "Assumptions and Limitations", styles)
    items = [
        "SPT correction and pile-capacity coefficients follow the supplied project formula sheet and the application inputs.",
        "Skin friction is calculated using the shaft-average corrected N60 and the soil-specific coefficients for each represented shaft layer.",
        "Critical depth is used for the end-bearing L/D term; it is not used to truncate skin-friction area or shaft length.",
        "The analysis does not include group effects, settlement, groundwater effects, downdrag, structural capacity, lateral loading, or pile installation-specific checks.",
        "The report compares calculated capacities; it does not establish adequacy without the governing design loads and project-specific geotechnical review.",
        "No broader BNBC 2020 compliance is claimed by this calculation report.",
    ]
    for item in items:
        story.append(Paragraph(f"- {_escaped(item)}", styles["body"]))


def _add_uplift(story, styles, results, applied_load, portrait_width):
    _section(story, 8, "Uplift Capacity Verification", styles)
    if applied_load is None:
        story.append(Paragraph(
            "Not performed: no applied tensile load was provided.",
            styles["body"],
        ))
        return
    story.append(Paragraph(
        f"Applied tensile load supplied: {_number(applied_load)} kN. "
        "The check compares it with the driven-pile allowable uplift capacity.",
        styles["body"],
    ))
    rows = [[
        "Borehole",
        "Applied tension (kN)",
        "Ultimate uplift (kN)",
        "Allowable uplift (kN)",
        "Result",
    ]]
    for result in results:
        driven = result["piles"]["Driven"]
        status = uplift_check(applied_load, driven["UpliftAllowable"])
        rows.append([
            result["name"],
            _number(applied_load),
            _number(driven["UpliftUltimate"]),
            _number(driven["UpliftAllowable"]),
            status,
        ])
    story.append(_make_table(
        rows,
        [portrait_width * 0.16, portrait_width * 0.21, portrait_width * 0.21,
         portrait_width * 0.23, portrait_width * 0.19],
        styles,
        alignments=["LEFT", "RIGHT", "RIGHT", "RIGHT", "CENTER"],
    ))


def _build_story(results, p, source, generated_at, applied_tensile_load):
    styles = _styles()
    portrait_width = A4[0] - 2 * PAGE_MARGIN
    landscape_width = A4[1] - 2 * PAGE_MARGIN
    story = []
    _add_cover(story, styles, p.get("name") or "Pile Foundation Project",
               source, generated_at, p, portrait_width)
    story.append(PageBreak())

    _add_executive_summary(story, styles, results, p, portrait_width)
    _add_project_and_design(
        story, styles, p, source, len(results), portrait_width
    )

    _switch_template(story, "Landscape")
    _add_consolidated_analysis(story, styles, results, landscape_width)

    _switch_template(story, "Portrait")
    _add_comparison(story, styles, results, portrait_width)
    _add_assumptions(story, styles)
    _add_uplift(
        story, styles, results, applied_tensile_load, portrait_width
    )
    return story


def write_pdf_report(
    results,
    p,
    source,
    applied_tensile_load=None,
    output_dir=None,
):
    """Create one mixed-orientation A4 report and return its absolute path."""
    project_root = Path(__file__).resolve().parents[1]
    target_dir = Path(output_dir) if output_dir is not None else project_root / "output"
    pdf_path, generated_at, output_file = _reserve_pdf_path(target_dir)
    try:
        portrait_size = A4
        landscape_size = landscape(A4)
        margin_bottom = FOOTER_SPACE
        portrait_frame = Frame(
            PAGE_MARGIN,
            margin_bottom,
            portrait_size[0] - 2 * PAGE_MARGIN,
            portrait_size[1] - HEADER_SPACE - margin_bottom,
            id="portrait",
            leftPadding=0,
            rightPadding=0,
            topPadding=0,
            bottomPadding=0,
        )
        landscape_frame = Frame(
            PAGE_MARGIN,
            margin_bottom,
            landscape_size[0] - 2 * PAGE_MARGIN,
            landscape_size[1] - HEADER_SPACE - margin_bottom,
            id="landscape",
            leftPadding=0,
            rightPadding=0,
            topPadding=0,
            bottomPadding=0,
        )
        project_name = p.get("name") or "Pile Foundation Analysis"
        document = BaseDocTemplate(
            output_file,
            pagesize=portrait_size,
            leftMargin=PAGE_MARGIN,
            rightMargin=PAGE_MARGIN,
            topMargin=HEADER_SPACE,
            bottomMargin=FOOTER_SPACE,
            title=f"{project_name} - Pile Foundation Analysis",
            author=str(p.get("prepared_by") or ""),
            subject="SPT-based pile foundation capacity report",
        )
        page_callback = _draw_header_footer(project_name, generated_at)
        document.addPageTemplates([
            PageTemplate(
                id="Portrait",
                frames=[portrait_frame],
                pagesize=portrait_size,
                onPage=page_callback,
            ),
            PageTemplate(
                id="Landscape",
                frames=[landscape_frame],
                pagesize=landscape_size,
                onPage=page_callback,
            ),
        ])
        story = _build_story(
            results, p, source, generated_at, applied_tensile_load
        )
        document.build(story, canvasmaker=NumberedCanvas)
    except Exception:
        output_file.close()
        pdf_path.unlink(missing_ok=True)
        raise
    output_file.close()
    return pdf_path.resolve()
