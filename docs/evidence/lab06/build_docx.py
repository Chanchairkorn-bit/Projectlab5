# -*- coding: utf-8 -*-
"""Build the Lab 06 Word evidence document from the real web-app captures.

Every number in the "ผลจากโปรแกรม" rows is computed live by the project's own
solver (src.fetbias.solve_q) with the same inputs that were posted to the web
form, so the Word file can never drift from the screenshots.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent          # docs/evidence/lab06
REPO = HERE.parents[2]                          # repository root (jfet-analyzer)
CROPS = HERE / "crops"
OUT_REPO = REPO / "docs" / "Lab06_Evidence_Checklist.docx"

sys.path.insert(0, str(REPO))
from src.ee_cases import CASES, run_all, run_case, run_limits  # noqa: E402
from src.fet_device import DMOS, EMOS, JFET, FETDevice  # noqa: E402
from src.fetbias import FIXED, SELF, BiasSpec, solve_q  # noqa: E402

# ---------------------------------------------------------------------------
# Solver data (identical inputs to what was posted to http://127.0.0.1:8001/solve)
# ---------------------------------------------------------------------------
Q = {case.case_id: run_case(case).point for case in CASES}
Q["CUT"] = solve_q(
    FETDevice(kind=EMOS, vt=2.0, k=1e-3),
    BiasSpec(method=FIXED, vdd=15.0, rd=2e3, rs=0.0, vgg=1.5),
)
Q["X1"] = solve_q(
    FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
    BiasSpec(method=SELF, vdd=6.0, rd=2e3, rs=1e3, rg=1e6),
)
Q["X3"] = solve_q(
    FETDevice(kind=JFET, idss=8e-3, vp=-4.0),
    BiasSpec(method=FIXED, vdd=15.0, rd=2e3, rs=0.0, vgg=2.0),
)
CASE_BY_ID = {case.case_id: case for case in CASES}

NO_WARN = "ไม่มีคำเตือน (No warnings) — Q-point อยู่ในขอบเขตแบบจำลองทุกข้อ"


def mm(text: str) -> str:
    """Use a typographic minus in prose/values (keeps tables tidy)."""
    return text.replace("-", "−")


def fmt_q(q) -> str:
    return mm(
        f"IDQ = {q.idq * 1e3:.4f} mA · VGSQ = {q.vgsq:+.4f} V · VDSQ = {q.vdsq:.4f} V · "
        f"VG = {q.vg:+.4f} V · VS = {q.vs:.4f} V · VD = {q.vd:.4f} V · "
        f"VDS(sat,min) = {q.vds_sat_min:.4f} V"
    )


def fmt_status(q) -> str:
    return f"{q.status_short} — {mm(q.status_label)}"


# ---------------------------------------------------------------------------
# python-docx helpers
# ---------------------------------------------------------------------------
NAVY = RGBColor(0x0F, 0x2D, 0x4C)
TEAL = RGBColor(0x0B, 0x6B, 0x5B)
GREY = RGBColor(0x4F, 0x5B, 0x68)
RED = RGBColor(0x9B, 0x1C, 0x1C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x0B, 0x5A, 0x3C)
FONT = "Tahoma"

SUCC_PPR_SHD = (
    "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
    "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
    "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
    "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
    "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr",
    "w:sectPr", "w:pPrChange",
)
SUCC_PPR_OUTLINE = ("w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange")


def style_run(run, size=10, bold=False, italic=False, color=None, font=FONT):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font)
    szCs = rPr.find(qn("w:szCs"))
    if szCs is None:
        szCs = OxmlElement("w:szCs")
        rPr.append(szCs)
    szCs.set(qn("w:val"), str(int(round(size * 2))))


def add_runs(p, text, size=10, bold=False, italic=False, color=None, font=FONT):
    for i, part in enumerate(text.split("**")):
        if not part:
            continue
        r = p.add_run(part)
        style_run(r, size=size, bold=(bold or i % 2 == 1), italic=italic, color=color, font=font)


def set_para_shading(p, fill):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.insert_element_before(shd, *SUCC_PPR_SHD)


def set_para_outline(p, level):
    pPr = p._p.get_or_add_pPr()
    ol = OxmlElement("w:outlineLvl")
    ol.set(qn("w:val"), str(level))
    pPr.insert_element_before(ol, *SUCC_PPR_OUTLINE)


def set_para_border_bottom(p, color="0B6B5B", sz=12):
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    pPr.insert_element_before(pbdr, *SUCC_PPR_SHD)


def para(doc, text="", *, size=10, bold=False, italic=False, color=None, align=None,
         space_before=0, space_after=5, keep_next=False, left_indent=None, style=None,
         line_spacing=1.12):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    pf.keep_with_next = keep_next
    if left_indent is not None:
        pf.left_indent = Cm(left_indent)
    if align is not None:
        p.alignment = align
    if text:
        add_runs(p, text, size=size, bold=bold, italic=italic, color=color)
    return p


def bullet(doc, text, *, size=9.7, color=None, space_after=4):
    p = doc.add_paragraph(style="List Bullet")
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.12
    pf.left_indent = Cm(0.75)
    pf.first_line_indent = Cm(-0.4)
    add_runs(p, text, size=size, color=color)
    return p


def banner(doc, text, *, fill="0F2D4C", size=13, outline=0, before=6, after=8,
           color=WHITE, keep_next=True, align=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.left_indent = Cm(0.12)
    pf.right_indent = Cm(0.12)
    pf.keep_with_next = keep_next
    if align is not None:
        p.alignment = align
    add_runs(p, text, size=size, bold=True, color=color)
    set_para_shading(p, fill)
    if outline is not None:
        set_para_outline(p, outline)
    return p


def subhead(doc, text, *, size=11, color=NAVY, before=8, after=4):
    p = para(doc, text, size=size, bold=True, color=color, space_before=before,
             space_after=after, keep_next=True)
    return p


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.insert_element_before(shd, "w:noWrap", "w:tcMar", "w:textDirection",
                               "w:tcFitText", "w:vAlign", "w:hideMark")


def set_cell(cell, text, *, size=9, bold=False, color=None, fill=None, italic=False,
             align=None, line_spacing=1.08):
    # clear existing paragraphs
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    first_p = cell.paragraphs[0]
    for r in list(first_p.runs):
        r._element.getparent().remove(r._element)
    lines = str(text).split("\n")
    for i, line in enumerate(lines):
        p = first_p if i == 0 else cell.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(1.5 if i < len(lines) - 1 else 0)
        pf.line_spacing = line_spacing
        if align is not None:
            p.alignment = align
        add_runs(p, line, size=size, bold=bold, italic=italic, color=color)
    if fill:
        shade_cell(cell, fill)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER if size <= 8.6 else WD_ALIGN_VERTICAL.CENTER


def table_setup(table, *, border="B9C6D3", border_sz="4", cell_mar=(38, 38, 80, 80)):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), border_sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), border)
        borders.append(el)
    tblPr.insert_element_before(borders, "w:shd", "w:tblLayout", "w:tblCellMar",
                                "w:tblLook", "w:tblCaption", "w:tblDescription")
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.insert_element_before(layout, "w:tblCellMar", "w:tblLook", "w:tblCaption",
                                "w:tblDescription")
    mar = OxmlElement("w:tblCellMar")
    for k, v in (("top", cell_mar[0]), ("left", cell_mar[2]), ("bottom", cell_mar[1]),
                 ("right", cell_mar[3])):
        el = OxmlElement(f"w:{k}")
        el.set(qn("w:w"), str(v))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.insert_element_before(mar, "w:tblLook", "w:tblCaption", "w:tblDescription")


def row_props(row, header=False):
    trPr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    trPr.append(cant)
    if header:
        hdr = OxmlElement("w:tblHeader")
        trPr.append(hdr)


def make_table(doc, widths_cm, *, align=WD_TABLE_ALIGNMENT.CENTER):
    table = doc.add_table(rows=0, cols=len(widths_cm))
    table.alignment = align
    table.autofit = False
    table_setup(table)
    for j, w in enumerate(widths_cm):
        table.columns[j].width = Cm(w)
    return table


def add_row(table, widths_cm, values, *, header=False, fills=None, size=8.4,
            bold_first=False, colors=None, aligns=None):
    row = table.add_row()
    row_props(row, header=header)
    for j, (cell, val) in enumerate(zip(row.cells, values)):
        cell.width = Cm(widths_cm[j])
        fill = None
        if header:
            fill = "0F2D4C"
        elif fills:
            fill = fills[j] if isinstance(fills, (list, tuple)) else fills
        color = WHITE if header else (colors[j] if colors else None)
        al = WD_ALIGN_PARAGRAPH.CENTER if (header or (aligns and aligns[j] == "c")) else None
        set_cell(cell, val, size=size, bold=header or (bold_first and j == 0),
                 color=color, fill=fill, align=al)
    return row


def kv_table(doc, rows, *, label_w=4.6, value_w=12.8, size=9.3):
    widths = (label_w, value_w)
    table = make_table(doc, widths)
    for label, value, fill in rows:
        row = table.add_row()
        row_props(row)
        c0, c1 = row.cells
        c0.width = Cm(label_w)
        c1.width = Cm(value_w)
        set_cell(c0, label, size=size, bold=True, color=NAVY, fill="EAF1F8")
        set_cell(c1, value, size=size, fill=fill)
    return table


def spacer(doc, pts=4):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run("")
    style_run(r, size=1)
    return p


def add_figure(doc, img_path: Path, caption: str, *, width_cm=16.6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(5)
    pf.space_after = Pt(1.5)
    pf.keep_with_next = True
    p.add_run().add_picture(str(img_path), width=Cm(width_cm))
    cp = doc.add_paragraph()
    cpf = cp.paragraph_format
    cpf.space_before = Pt(0)
    cpf.space_after = Pt(9)
    cpf.left_indent = Cm(0.35)
    cpf.right_indent = Cm(0.35)
    cpf.line_spacing = 1.08
    cpf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if " — " in caption:
        label, rest = caption.split(" — ", 1)
        add_runs(cp, label + " — ", size=8.3, bold=True, color=TEAL)
        add_runs(cp, rest, size=8.3, italic=True, color=GREY)
    else:
        add_runs(cp, caption, size=8.3, italic=True, color=GREY)
    return p


def page_break(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_break(WD_BREAK.PAGE)


def add_field(paragraph, instr, size=8, color=GREY):
    def fld(kind):
        el = OxmlElement("w:fldChar")
        el.set(qn("w:fldCharType"), kind)
        return el

    r1 = paragraph.add_run()
    style_run(r1, size=size, color=color)
    r1._r.append(fld("begin"))
    r2 = paragraph.add_run()
    style_run(r2, size=size, color=color)
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    r2._r.append(it)
    r3 = paragraph.add_run()
    style_run(r3, size=size, color=color)
    r3._r.append(fld("separate"))
    r4 = paragraph.add_run("1")
    style_run(r4, size=size, color=color)
    r5 = paragraph.add_run()
    style_run(r5, size=size, color=color)
    r5._r.append(fld("end"))


# ---------------------------------------------------------------------------
# Document layout
# ---------------------------------------------------------------------------
doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(1.7)
sec.bottom_margin = Cm(1.6)
sec.left_margin = Cm(1.8)
sec.right_margin = Cm(1.8)
sec.header_distance = Cm(0.8)
sec.footer_distance = Cm(0.8)

normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(10)
rpr = normal.element.get_or_add_rPr()
rf = rpr.find(qn("w:rFonts"))
if rf is None:
    rf = OxmlElement("w:rFonts")
    rpr.insert(0, rf)
for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
    rf.set(qn(attr), FONT)

# running footer: title + page X of Y
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_runs(fp, "Lab 06 — FET Bias & Q-Point Analyzer · หลักฐานผลลัพธ์ตามคอมเมนต์ (EE01–EE09) · หน้า ", size=8, color=GREY)
add_field(fp, "PAGE")
add_runs(fp, " / ", size=8, color=GREY)
add_field(fp, "NUMPAGES")

doc.core_properties.title = "Lab 06 — FET Bias & Q-Point Analyzer: หลักฐานผลลัพธ์ตามคอมเมนต์ (EE01–EE09)"
doc.core_properties.subject = "ENG29 2121 · Projectlab5 · per-comment evidence captures"
doc.core_properties.author = "Projectlab5 (jfet-analyzer)"
doc.core_properties.keywords = "Lab 06, FET, JFET, d-MOSFET, e-MOSFET, Q-point, EE01-EE09"

# ---------------------------------------------------------------------------
# Title block
# ---------------------------------------------------------------------------
para(doc, "ENG29 2121 · LAB 06 · PROJECTLAB5 (JFET-ANALYZER) · FET BIAS & Q-POINT ANALYZER WEB UI",
     size=8.6, bold=True, color=TEAL, space_before=6, space_after=2)
para(doc, "Lab 06 — FET Bias & Q-Point Analyzer", size=21, bold=True, color=NAVY,
     space_before=2, space_after=2, line_spacing=1.0)
p = para(doc, "หลักฐานผลลัพธ์ตามตารางคอมเมนต์: แคปผลแต่ละข้อ EE01–EE09 พร้อมระบุว่าแต่ละภาพคือข้อไหน",
         size=12.5, bold=True, color=RGBColor(0x1F, 0x3A, 0x55), space_before=2, space_after=6)
set_para_border_bottom(p)
para(doc, "เว็บแอป: http://127.0.0.1:8001/ (py run.py fetweb --port 8001)  ·  โปรเจกต์: Projectlab5 (jfet-analyzer)  ·  "
          "วันที่เก็บหลักฐาน: 22 ธันวาคม 2569", size=8.8, color=GREY, space_before=4, space_after=8)

banner(doc, "สรุปสั้น ๆ สำหรับผู้ตรวจ (ข้อไหน = เคสไหน)", fill="0B6B5B", size=11.5, outline=0, before=6, after=5)
bullet(doc, "**ข้อ 1 = EE02** (JFET Self-Bias) · **ข้อ 2 = EE03** (JFET Voltage Divider) · **ข้อ 3 = EE04** (d-MOSFET Fixed, VGS > 0) · "
            "**ข้อ 4 = EE06** (d-MOSFET Voltage Divider) · **ข้อ 5 = EE07** (e-MOSFET Fixed + กรณีทดสอบย่อยลด VG < VT → CUTOFF) · "
            "**ข้อ 6 = EE08** (e-MOSFET Voltage Divider) · **ข้อ 7 = EE09** (e-MOSFET Drain-to-Gate Feedback)")
bullet(doc, "**เพิ่มเติม (นอกตารางคอมเมนต์ แต่ต้องครอบคลุมทั้ง 9 เคส): EE01** (JFET Fixed) และ **EE05** (d-MOSFET Self-Bias) — เลือกค่าพร้อมเหตุผลในหัวข้อ “เพิ่มเติม”")
bullet(doc, "ภาพทุกภาพแคปจากหน้า **/solve** ของเว็บแอปจริง (ไม่ตัดต่อตัวเลข) โดยกดปุ่ม preset ของเคสนั้น ๆ; กรณีลด VG ของ EE07 กรอกค่าเองในฟอร์ม; "
            "ภาพของแต่ละข้อแบ่งเป็น 3 ส่วน: **A** = อินพุต/วงจร/แผนภาพ, **B** = กราฟ + การ์ด Q-point & สถานะ, **C** = ขั้นตอนคำนวณ + รากสมการ + คำเตือน")
bullet(doc, "ผลรวม: **EE01–EE09 ผ่านทั้ง 9 เคส (9/9 PASS)** · model-limit cases **5/5 PASS** · unittest **40 tests OK** · selftest 7/7 PASS")

# ---------------------------------------------------------------------------
# Figure index (which figure belongs to which item / case)
# ---------------------------------------------------------------------------
subhead(doc, "ดัชนีภาพ: ภาพที่เท่าไร = ข้อไหน = เคสไหน", size=11, before=10, after=4)
IDX_W = [2.75, 2.25, 12.4]
idx = make_table(doc, IDX_W)
add_row(idx, IDX_W, ["ข้อ · เคส", "ภาพที่", "เนื้อหาหลักของภาพ (ผลที่เห็นในภาพ)"], header=True, size=8.2)
INDEX_ROWS = [
    ("ข้อ 1 · EE02", "1.1 – 1.3", "JFET Self-bias: Shockley ∩ Bias Line ที่ Q(−2 V, 2 mA); Drain Load Line ผ่าน Q(9 V, 2 mA); MODEL_VALID"),
    ("ข้อ 2 · EE03", "2.1 – 2.3", "JFET Voltage divider: VG = 3 V ≠ VGSQ = −1.127 V; ราก −8.873 V ถูก reject, ราก −1.127 V accepted; MODEL_VALID"),
    ("ข้อ 3 · EE04", "3.1 – 3.3", "d-MOSFET Fixed: VGSQ = +1 V (VGS บวก), IDQ = 12.5 mA; MODEL_VALID + คำเตือน W2, W8"),
    ("ข้อ 4 · EE06", "4.1 – 4.3", "d-MOSFET Divider: VG = 3 V, VS = 2.2532 V → VGSQ = +0.7468 V; VDSQ = 7.1138 V ≥ 4.7468 V → SATURATION (+W8)"),
    ("ข้อ 5 · EE07", "5.1 – 5.3", "e-MOSFET Fixed: ID = K(VGS − VT)² = 1 mA/V²·(4 − 2)² = 4 mA; VDSQ = 7 V; MODEL_VALID (W2)"),
    ("ข้อ 5 (ต่อ) · EE07", "5.4 – 5.6", "ลด VG = 1.5 V < VT = 2 V → CUTOFF, IDQ = 0 mA, VDSQ = 15 V (ไม่ใช้สมการ square-law ยืนยัน Q)"),
    ("ข้อ 6 · EE08", "6.1 – 6.3", "e-MOSFET Divider: VG = 5 V, RS = 0.5 kΩ → VS = 1 V, VGSQ = 4 V, IDQ = 2 mA, VDSQ = 10 V; MODEL_VALID"),
    ("ข้อ 7 · EE09", "7.1 – 7.3", "e-MOSFET Drain-to-gate feedback: VG = VD = VGSQ = VDSQ = 4 V, IDQ = 4 mA; Square-law ∩ Feedback Line; MODEL_VALID"),
    ("เพิ่มเติม · EE01", "8.1 – 8.3", "JFET Fixed (เลือกค่าเอง): VGG = −2 V → IDQ = 2 mA, VGSQ = −2 V, VDSQ = 11 V; MODEL_VALID (W2)"),
    ("เพิ่มเติม · EE05", "9.1 – 9.3", "d-MOSFET Self-bias (เลือกค่าเอง): RS = 0.5 kΩ, RD = 1 kΩ → IDQ = 3.0557 mA, VGSQ = −1.5279 V, VDSQ = 10.4164 V; MODEL_VALID"),
    ("ภาคผนวก ก · X1", "ก.1 – ก.3", "EE02 ที่ VDD = 6 V → VDSQ = 0 V < 2 V → REGION_FAIL (OHMIC) + W3 (ไม่ยืนยัน Q-point)"),
    ("ภาคผนวก ก · X3", "ก.4 – ก.6", "JFET Fixed ที่ VGG = +2 V → INPUT_INVALID + W7 (ไม่คำนวณ Q-point)"),
]
for k, (case, figs, desc) in enumerate(INDEX_ROWS):
    fill = "F2F7FB" if k % 2 == 0 else "FFFFFF"
    row = idx.add_row()
    row_props(row)
    for j, val in enumerate([case, figs, desc]):
        c = row.cells[j]
        c.width = Cm(IDX_W[j])
        if j == 0:
            set_cell(c, val, size=8.0, bold=True, color=NAVY, fill=fill)
        elif j == 1:
            set_cell(c, val, size=8.0, bold=True, color=TEAL, fill=fill, align=WD_ALIGN_PARAGRAPH.CENTER)
        else:
            set_cell(c, val, size=8.0, fill=fill)

# ---------------------------------------------------------------------------
# Summary table: item <-> case <-> result
# ---------------------------------------------------------------------------
page_break(doc)
banner(doc, "ตารางสรุป: ข้อไหน = เคสไหน = ผลที่ได้ และผลตรวจตามคอมเมนต์", fill="0F2D4C", size=11.5, outline=0, before=2, after=6)
SUM_W = [1.45, 3.15, 3.5, 2.85, 2.35, 4.1]
sum_table = make_table(doc, SUM_W)
add_row(sum_table, SUM_W,
        ["ข้อ", "เคส · FET / วิธีไบแอส", "ค่าที่กำหนด", "Q-point: IDQ, VGSQ, VDSQ", "สถานะ", "ผลตรวจตามคอมเมนต์ (สรุป)"],
        header=True, size=8.2)
SUMMARY_ROWS = [
    ("ข้อ 1", "EE02 · JFET N-channel / Self-bias",
     "VDD 15 V, RD 2 kΩ, RS 1 kΩ, IDSS 8 mA, VP −4 V",
     "2.0000 mA, −2.0000 V, 9.0000 V", "MODEL_VALID",
     "Shockley ตัด Bias Line VGS = −ID·RS ที่ Q(−2 V, 2 mA); Drain Load Line ผ่าน Q(9 V, 2 mA) — สอดคล้องกัน ✓", "ok"),
    ("ข้อ 2", "EE03 · JFET N-channel / Voltage divider",
     "VDD 15 V, RD 1 kΩ, RS 1 kΩ, R1 400 kΩ, R2 100 kΩ, IDSS 8 mA, VP −4 V",
     "4.1270 mA, −1.1270 V, 6.7460 V", "MODEL_VALID",
     "VG = 3 V (divider) ≠ VGSQ = −1.127 V เพราะ VS = 4.127 V; ราก −8.873 V ถูก reject, ราก −1.127 V accepted ✓", "ok"),
    ("ข้อ 3", "EE04 · d-MOSFET / Fixed bias",
     "VDD 15 V, RD 0.5 kΩ, VGG +1 V, IDSS 8 mA, VP −4 V",
     "12.5000 mA, +1.0000 V, 8.7500 V", "MODEL_VALID",
     "d-MOSFET ทำงานที่ VGSQ = +1 V → IDQ = 12.5 mA (> IDSS 8 mA); MODEL_VALID พร้อมเตือน W2, W8 ✓", "ok"),
    ("ข้อ 4", "EE06 · d-MOSFET / Voltage divider",
     "VDD 15 V, RD 0.5 kΩ, RS 0.2 kΩ, R1 400 kΩ, R2 100 kΩ, IDSS 8 mA, VP −4 V",
     "11.2660 mA, +0.7468 V, 7.1138 V", "MODEL_VALID",
     "VG = 3 V, VS = 2.2532 V → VGSQ = +0.7468 V; VDSQ = 7.1138 V ≥ 4.7468 V → SATURATION; W8 ✓", "ok"),
    ("ข้อ 5", "EE07 · e-MOSFET / Fixed bias",
     "VDD 15 V, RD 2 kΩ, VGG +4 V, VT 2 V, K 1 mA/V²",
     "4.0000 mA, +4.0000 V, 7.0000 V", "MODEL_VALID",
     "ID = K(VGS − VT)² = 1 mA/V²·(4 − 2)² = 4 mA ✓; ลด VG = 1.5 V < VT = 2 V → CUTOFF, IDQ = 0 mA ✓", "ok"),
    ("ข้อ 6", "EE08 · e-MOSFET / Voltage divider",
     "VDD 15 V, RD 2 kΩ, RS 0.5 kΩ, R1 200 kΩ, R2 100 kΩ, VT 2 V, K 0.5 mA/V²",
     "2.0000 mA, +4.0000 V, 10.0000 V", "MODEL_VALID",
     "VG = 5 V, RS = 0.5 kΩ → VS = 1 V, VGSQ = 4 V; ID = 0.5 mA/V²·(4 − 2)² = 2 mA ✓ สอดคล้องกับ VG และ RS ✓", "ok"),
    ("ข้อ 7", "EE09 · e-MOSFET / Drain-to-gate feedback",
     "VDD 12 V, RD 2 kΩ, RG 1 MΩ (Gate ต่อ Drain), VT 2 V, K 1 mA/V²",
     "4.0000 mA, +4.0000 V, 4.0000 V", "MODEL_VALID",
     "VG = VD = VGSQ = VDSQ = 4 V ✓ (IG = 0 คร่อม RG); Square-law ∩ Feedback Line VGS = 12 − 2000·ID ที่ Q(4 V, 4 mA) ✓", "ok"),
    ("เพิ่มเติม", "EE01 · JFET N-channel / Fixed bias (เลือกค่าเอง)",
     "VDD 15 V, RD 2 kΩ, VGG −2 V, IDSS 8 mA, VP −4 V",
     "2.0000 mA, −2.0000 V, 11.0000 V", "MODEL_VALID",
     "เลือก VGG เป็นลบให้ VGS อยู่ใน model window; IDQ = 2 mA, VDSQ = 11 V ≥ 2 V → SATURATION; W2 ✓", "ok"),
    ("เพิ่มเติม", "EE05 · d-MOSFET / Self-bias (เลือกค่าเอง)",
     "VDD 15 V, RD 1 kΩ, RS 0.5 kΩ, IDSS 8 mA, VP −4 V",
     "3.0557 mA, −1.5279 V, 10.4164 V", "MODEL_VALID",
     "เลือก RS = 0.5 kΩ, RD = 1 kΩ; Bias Line VGS = −500·ID ∩ Shockley → Q(−1.5279 V, 3.0557 mA); VDSQ = 10.4164 V ≥ 2.4721 V → SATURATION ✓", "ok"),
]
for k, (no, case, given, qp, status, verdict, st) in enumerate(SUMMARY_ROWS):
    fill_body = "F2F7FB" if k % 2 == 0 else "FFFFFF"
    row = sum_table.add_row()
    row_props(row)
    cells = row.cells
    for j, val in enumerate([no, case, given, qp, status, verdict]):
        cells[j].width = Cm(SUM_W[j])
        if j == 0:
            set_cell(cells[j], val, size=7.9, bold=True, color=NAVY, fill=fill_body, align=WD_ALIGN_PARAGRAPH.CENTER)
        elif j == 4:
            set_cell(cells[j], val, size=7.6, bold=True, color=GREEN, fill="DDF2E6", align=WD_ALIGN_PARAGRAPH.CENTER)
        else:
            set_cell(cells[j], val, size=7.9, fill=fill_body)
para(doc, "หมายเหตุ: ค่า VGSQ/VDSQ ในตารางเป็นค่าที่โปรแกรมคำนวณ (4 ตำแหน่งทศนิยม); บนการ์ด Q-point ของเว็บจะแสดงค่าปัดเศษตามหลักเลขนัยสำคัญ "
          "(เช่น EE06 แสดง IDQ = 11.27 mA) — ตัวเลขในภาพ กราฟ และตารางมาจากชุดอินพุตเดียวกันทั้งหมด (ER-03, ER-04)",
     size=8.2, italic=True, color=GREY, space_before=4, space_after=4)

# ---------------------------------------------------------------------------
# Per-item evidence sections
# ---------------------------------------------------------------------------
ITEMS = [
    dict(
        fig="1", tag="ข้อ 1", img="EE02",
        title="ข้อ 1 — EE02 · JFET N-channel: Self-bias",
        case_row="ข้อ 1 / EE02 · JFET (N-channel) · Self-bias",
        given="VDD = 15 V · RD = 2 kΩ · RS = 1 kΩ · RG = 1 MΩ · IDSS = 8 mA · VP = −4 V",
        check="“เส้น Shockley ตัด Bias Line, ค่า Q และ Drain Load Line สัมพันธ์กัน”",
        q=Q["EE02"], warn=NO_WARN,
        verdict=[
            "**Bias Line ของ Self-bias:** VGS = −ID·RS = −(1000 Ω)·ID → รูปเส้น VGS = A − B·ID โดย A = 0 V, B = 1000 V/A "
            "(ส่วน C: “Bias relation: VGS = −ID*RS (VG = 0 V)”, “Line form: VGS = A − B*ID with A = 0 V, B = 1000 V/A”)",
            "**จุดตัดกับเส้น Shockley:** ID = IDSS(1 − VGS/VP)² = 8 mA·(1 − VGS/(−4))² ∩ VGS = −1000·ID → "
            "IDQ = 2.0000 mA, VGSQ = −2.0000 V; ตรวจ: VGSQ = 0 − 1000 × 0.002 = −2 V ✓ และ ID = 8 mA·(1 − (−2)/(−4))² = 8 × 0.25 = 2 mA ✓ "
            "(กราฟ A แสดงจุด Q ที่ (−2 V, 2 mA) — จุดตัดของเส้นทั้งสอง; ราก −8 V ถูก reject เพราะอยู่นอก model window −4 V < VGS ≤ 0 V)",
            "**Drain Load Line สอดคล้องกับค่า Q:** กราฟ B คือ VDS = VDD − ID(RD + RS) = 15 − ID·3 kΩ ผ่าน Q ที่ (VDSQ = 9.0000 V, IDQ = 2.0000 mA); "
            "ตรวจ: 15 − 2 mA × 3 kΩ = 9 V ✓; โหนด: VD = 15 − 2 mA × 2 kΩ = 11 V, VS = 2 mA × 1 kΩ = 2 V → VDS = VD − VS = 11 − 2 = 9 V ✓ "
            "(กราฟ B ไม่ได้นำเส้น Shockley มาวาดทับ แต่ใช้ DC drain load line คู่กับจุด Q เดียวกัน)",
            "**Region / ความสอดคล้อง:** VDSQ = 9 V ≥ VGSQ − VP = 2 V → SATURATION, MODEL_VALID; residuals: device ≈ 1.3×10⁻¹⁸ A · bias line 0.00×10⁰ V; "
            "ส่วน Parameter study (Sweep RS) แสดงว่าจุด Q ขยับจริง: RS = 0.8 kΩ → IDQ = 2.312 mA, RS = 1.2 kΩ → IDQ = 1.767 mA",
        ],
        captions=[
            "ภาพที่ 1.1 — ข้อ 1 (EE02) ส่วน A: แถบ preset เลือก EE02 · JFET - Self-bias (ปุ่มสีเขียว), ค่าที่กรอก VDD = 15 V, RD = 2 kΩ, "
            "RS = 1 kΩ, RG = 1 MΩ, IDSS = 8 mA, VP = −4 V และแผนภาพวงจร Self-bias (Bias relation: VGS = −ID*RS (VG = 0 V))",
            "ภาพที่ 1.2 — ข้อ 1 (EE02) ส่วน B: กราฟ A — เส้น Shockley ตัด Bias Line VGS = −ID·RS ที่ Q(−2 V, 2 mA); กราฟ B — DC Drain Load Line "
            "VDS = VDD − ID(RD+RS) ผ่าน Q เดียวกันที่ (9 V, 2 mA); การ์ด Q-point: IDQ = 2 mA, VGSQ = −2.0000 V, VDSQ = 9.0000 V, VG = +0.0000 V, "
            "VS = 2.0000 V, VD = 11.0000 V, VDS(sat,min) = 2.0000 V, สถานะ MODEL_VALID",
            "ภาพที่ 1.3 — ข้อ 1 (EE02) ส่วน C: ขั้นตอนคำนวณ (Bias relation VGS = −ID*RS, Line form VGS = A − B*ID (A = 0 V, B = 1000 V/A), "
            "Intersection IDQ = 2 mA, VGSQ = −2 V, Node voltages VS = 2 V, VD = 11 V, VDSQ = 9 V, Region check 9 V ≥ 2 V → SATURATION — model valid), "
            "ตาราง Algebraic roots (−8.0000 V rejected / −2.0000 V accepted) และ Warnings: ไม่มีคำเตือน",
        ],
    ),
    dict(
        fig="2", tag="ข้อ 2", img="EE03",
        title="ข้อ 2 — EE03 · JFET N-channel: Voltage divider",
        case_row="ข้อ 2 / EE03 · JFET (N-channel) · Voltage divider",
        given="VDD = 15 V · RD = 1 kΩ · RS = 1 kΩ · R1 = 400 kΩ · R2 = 100 kΩ · IDSS = 8 mA · VP = −4 V",
        check="“VG จาก Divider ไม่เท่ากับ VGS ของ Q; เลือก Physical Root ถูกต้อง”",
        q=Q["EE03"], warn=NO_WARN,
        verdict=[
            "**VG จาก Divider ≠ VGS ของ Q:** VG = VDD·R2/(R1 + R2) = 15 × 100 kΩ/(400 kΩ + 100 kΩ) = 3.0000 V (ส่วน C: “VG = VDD*R2/(R1+R2) = 15*100000/(400000+100000) = 3 V”) "
            "แต่การ์ด Q-point แสดง VGSQ = −1.1270 V ไม่เท่ากับ VG เพราะมีแรงดันตกคร่อม RS: VS = IDQ·RS = 4.1270 V → VGSQ = VG − VS = 3.0000 − 4.1270 = −1.1270 V ✓ "
            "และหน้าเว็บระบุตรงกันว่า “VG = 3 V comes from the divider, but the transistor sees VGSQ = −1.127 V because VS = 4.127 V.”",
            "**Bias Line และจุด Q:** VGS = 3 − 1000·ID (A = 3 V, B = 1000 V/A) ตัดเส้น Shockley ที่ Q = (−1.1270 V, 4.1270 mA); "
            "ตรวจ: VGSQ = 3 − 1000 × 0.0041270 = −1.1270 V ✓ และ IDQ = 8 mA·(1 − (−1.1270)/(−4))² = 4.1270 mA ✓",
            "**การเลือกรากกายภาพ (Physical Root):** สมการกำลังสองให้ 2 ราก — VGS = −8.8730 V (ID = 11.8730 mA) ถูก **rejected** เพราะ "
            "“VGS = −8.873 V is outside the model window (−4 V < VGS <= 0 V)”; ราก VGS = −1.1270 V (ID = 4.1270 mA) ถูก **accepted** เพราะ “inside the model window” "
            "→ ระบบเลือกราก −1.1270 V เป็นคำตอบ (ตาราง “Algebraic roots of the intersection (physical root selection)” ในส่วน C)",
            "**โหนดและ Region:** VD = 15 − 4.1270 mA × 1 kΩ = 10.8730 V, VS = 4.1270 V → VDSQ = VD − VS = 6.7460 V ≥ VGSQ − VP = 2.8730 V → SATURATION, MODEL_VALID ✓; "
            "กราฟ B: Drain Load Line VDS = 15 − ID(RD + RS) = 15 − ID·2 kΩ ผ่าน Q(6.746 V, 4.127 mA): 15 − 4.1270 mA × 2 kΩ = 6.746 V ✓",
        ],
        captions=[
            "ภาพที่ 2.1 — ข้อ 2 (EE03) ส่วน A: preset EE03 · JFET - Voltage divider, ค่า VDD = 15 V, RD = 1 kΩ, RS = 1 kΩ, R1 = 400 kΩ, R2 = 100 kΩ, "
            "IDSS = 8 mA, VP = −4 V (Bias relation: VGS = VDD*R2/(R1+R2) − ID*RS) และแผนภาพวงจร Voltage divider",
            "ภาพที่ 2.2 — ข้อ 2 (EE03) ส่วน B: กราฟ A — Shockley ตัด Bias Line VGS = 3 − 1000·ID ที่ Q(−1.127 V, 4.127 mA); กราฟ B — Drain Load Line "
            "ผ่าน Q(6.746 V, 4.127 mA); การ์ด Q-point: IDQ = 4.127 mA, VGSQ = −1.1270 V, VDSQ = 6.7460 V, VG = +3.0000 V, VS = 4.1270 V, VD = 10.8730 V, "
            "VDS(sat,min) = 2.8730 V, MODEL_VALID พร้อมข้อความ “VG = 3 V comes from the divider, but the transistor sees VGSQ = −1.127 V because VS = 4.127 V.”",
            "ภาพที่ 2.3 — ข้อ 2 (EE03) ส่วน C: ขั้นตอนคำนวณ VG = VDD*R2/(R1+R2) = 3 V, Line form VGS = A − B*ID (A = 3 V, B = 1000 V/A), "
            "Intersection IDQ = 4.12702 mA, VGSQ = −1.12702 V, Node voltages VS = 4.12702 V, VD = 10.873 V, VDSQ = 6.74597 V, Region check 6.74597 V ≥ 2.87298 V → SATURATION; "
            "ตาราง Algebraic roots: VGS = −8.8730 V (rejected — outside the model window) และ VGS = −1.1270 V (accepted — inside the model window); Warnings: ไม่มี",
        ],
    ),
    dict(
        fig="3", tag="ข้อ 3", img="EE04",
        title="ข้อ 3 — EE04 · d-MOSFET (Depletion MOSFET): Fixed bias, VGS > 0",
        case_row="ข้อ 3 / EE04 · d-MOSFET (N-channel, depletion) · Fixed bias",
        given="VDD = 15 V · RD = 0.5 kΩ · RS = 0 Ω (source ต่อกราวด์) · VGG = +1 V · IDSS = 8 mA · VP = −4 V",
        check="“d-MOSFET ทำงานเมื่อ VGS บวกภายใต้แบบจำลองที่ใช้”",
        q=Q["EE04"],
        warn="W2 — RS = 0 Ω: fixed gate bias ไม่มี source feedback, ID ขึ้นกับ IDSS/VP โดยตรง; W8 — VGSQ = 1 V > 0.5 V: depletion MOSFET จริง forward-bias gate junction (IG ≠ 0), สมมติฐาน IG = 0 เป็น optimistic",
        verdict=[
            "**d-MOSFET ทำงานที่ VGS เป็นบวกภายใต้แบบจำลอง:** d-MOSFET ใช้กฎ Shockley เดียวกับ JFET แต่ model window ครอบคลุม VGS > 0 ด้วย "
            "(−4 V < VGS ≤ +4 V) ดังนั้น VGSQ = VGG = +1.0000 V จึงแก้สมการได้: IDQ = IDSS(1 − VGS/VP)² = 8 mA × (1 − 1/(−4))² = 8 × 1.5625 = 12.5000 mA "
            "(มากกว่า IDSS = 8 mA — เป็นการทำงานโหมด enhancement ของ depletion MOSFET) → โปรแกรมรายงาน MODEL_VALID (SATURATION)",
            "**โหนดและ Load Line:** VS = 0 V (RS = 0 Ω), VD = VDD − IDQ·RD = 15 − 12.5 mA × 0.5 kΩ = 8.7500 V → VDSQ = 8.7500 V ≥ VGSQ − VP = 1 − (−4) = 5.0000 V → SATURATION ✓; "
            "กราฟ B: Drain Load Line VDS = 15 − ID·0.5 kΩ ผ่าน Q(8.75 V, 12.5 mA) ✓; กราฟ A: Bias Line VGS = VGG = +1 V ตัดเส้น Shockley ที่ Q(+1 V, 12.5 mA) ฝั่ง VGS บวก",
            "**คำเตือนที่โปรแกรมแสดง (ส่วน C) — “ภายใต้แบบจำลองที่ใช้”:** W2 — RS = 0 Ω เป็น fixed gate bias ไม่มี source feedback จึงไม่มีเสถียรภาพของ Q ต่อการกระจายตัวของ IDSS/VP; "
            "W8 — VGSQ = 1 V > 0.5 V ทำให้ depletion MOSFET จริง forward-bias gate junction (IG ไม่เป็น 0 อีกต่อไป) สมมติฐาน IG = 0 จึงเป็น optimistic — "
            "โปรแกรมจึงเตือนผู้ใช้และไม่ยืนยันว่า Q นี้ใช้ได้กับอุปกรณ์จริงโดยไม่มีการตรวจสอบเพิ่ม (ER-02, ER-05)",
        ],
        captions=[
            "ภาพที่ 3.1 — ข้อ 3 (EE04) ส่วน A: preset EE04 · d-MOSFET - Fixed bias (VGS > 0), ค่า VDD = 15 V, RD = 0.5 kΩ, VGG = +1 V, IDSS = 8 mA, VP = −4 V "
            "(ช่อง RS ถูกซ่อนเพราะ fixed bias ต่อ source ลงกราวด์) และแผนภาพวงจร Fixed bias",
            "ภาพที่ 3.2 — ข้อ 3 (EE04) ส่วน B: กราฟ A — เส้น Shockley ตัด Bias Line VGS = VGG = +1 V (เส้นประ) ที่ Q(+1 V, 12.5 mA) ซึ่งอยู่ฝั่ง VGS บวก; "
            "กราฟ B — Drain Load Line ผ่าน Q(8.75 V, 12.5 mA); การ์ด Q-point: IDQ = 12.5 mA, VGSQ = +1.0000 V, VDSQ = 8.7500 V, VG = +1.0000 V, VS = 0.0000 V, "
            "VD = 8.7500 V, VDS(sat,min) = 5.0000 V, สถานะ MODEL_VALID",
            "ภาพที่ 3.3 — ข้อ 3 (EE04) ส่วน C: ขั้นตอนคำนวณ VGSQ = VGG = 1 V, ID from law: IDQ = 8 mA·(1 − (1)/(−4))² = 12.5 mA, Node voltages VD = 8.75 V, "
            "VDSQ = 8.75 V, Region check 8.75 V ≥ 5 V → SATURATION; Warnings แสดง W2 (RS = 0 Ω: fixed gate bias ไม่มี source feedback) และ "
            "W8 (VGSQ = 1 V > 0.5 V: depletion MOSFET จริง forward-bias gate junction — IG = 0 เป็นสมมติฐาน optimistic, square law ยังแสดงแนวโน้ม)",
        ],
    ),
    dict(
        fig="4", tag="ข้อ 4", img="EE06",
        title="ข้อ 4 — EE06 · d-MOSFET (Depletion MOSFET): Voltage divider",
        case_row="ข้อ 4 / EE06 · d-MOSFET (N-channel, depletion) · Voltage divider",
        given="VDD = 15 V · RD = 0.5 kΩ · RS = 0.2 kΩ · R1 = 400 kΩ · R2 = 100 kΩ · IDSS = 8 mA · VP = −4 V",
        check="“ผลคำนวณจาก Divider/Source Voltage และ Region”",
        q=Q["EE06"],
        warn="W8 — VGSQ = 0.7468 V > 0.5 V: depletion MOSFET จริง forward-bias gate junction ได้ (IG ≠ 0), สมการ Shockley ยังแสดงแนวโน้มแต่ผลเชิงปริมาณเป็น optimistic",
        verdict=[
            "**Divider Voltage:** VG = VDD·R2/(R1 + R2) = 15 × 100 kΩ/(400 kΩ + 100 kΩ) = 3.0000 V (การ์ด Q-point: VG = +3.0000 V)",
            "**Source Voltage:** VS = IDQ·RS = 11.2660 mA × 0.2 kΩ = 2.2532 V → VGSQ = VG − VS = 3.0000 − 2.2532 = +0.7468 V; "
            "ตรวจกับ Bias Line VGS = A − B·ID = 3 − 200·ID: 3 − 200 × 0.011266 = 0.7468 V ✓ (A = 3 V, B = 200 V/A เพราะ RS = 0.2 kΩ)",
            "**ตรวจสมการอุปกรณ์และรากสมการ:** IDQ = 8 mA·(1 − (0.7468)/(−4))² = 8 × (1.1867)² = 11.2660 mA ✓ (มากกว่า IDSS เพราะ VGSQ เป็นบวก — d-MOSFET ทำงานโหมด enhancement ได้); "
            "รากที่สอง VGS = −18.7468 V (ID = 108.73 mA) ถูก reject เพราะอยู่นอก model window (−4 V < VGS ≤ 4 V); ราก +0.7468 V ถูก accepted",
            "**Region:** VD = VDD − IDQ·RD = 15 − 11.2660 mA × 0.5 kΩ = 9.3670 V → VDSQ = VD − VS = 9.3670 − 2.2532 = 7.1138 V; "
            "เงื่อนไขอิ่มตัว VDSQ ≥ VGSQ − VP = 0.7468 − (−4) = 4.7468 V → 7.1138 V ≥ 4.7468 V → **SATURATION, MODEL_VALID** ✓ "
            "และหน้าเว็บระบุ “VG = 3 V comes from the divider, but the transistor sees VGSQ = +0.7468 V because VS = 2.253 V.”",
            "**คำเตือน W8:** VGSQ = +0.7468 V > 0.5 V → depletion MOSFET จริง forward-bias gate junction ได้ (IG ≠ 0) สมการ Shockley ยังแสดงแนวโน้มถูกต้องแต่ผลเชิงปริมาณเป็น optimistic "
            "— สอดคล้องกับคอมเมนต์ “ภายใต้แบบจำลองที่ใช้”",
        ],
        captions=[
            "ภาพที่ 4.1 — ข้อ 4 (EE06) ส่วน A: preset EE06 · d-MOSFET - Voltage divider, ค่า VDD = 15 V, RD = 0.5 kΩ, RS = 0.2 kΩ, R1 = 400 kΩ, R2 = 100 kΩ, "
            "IDSS = 8 mA, VP = −4 V และแผนภาพวงจร Voltage divider",
            "ภาพที่ 4.2 — ข้อ 4 (EE06) ส่วน B: กราฟ A — Shockley ตัด Bias Line VGS = 3 − 200·ID ที่ Q(+0.7468 V, 11.266 mA); กราฟ B — Drain Load Line "
            "VDS = 15 − ID(RD+RS) ผ่าน Q(7.1138 V, 11.266 mA); การ์ด Q-point: IDQ = 11.27 mA, VGSQ = +0.7468 V, VDSQ = 7.1138 V, VG = +3.0000 V, VS = 2.2532 V, "
            "VD = 9.3670 V, VDS(sat,min) = 4.7468 V, MODEL_VALID และข้อความ “VG = 3 V comes from the divider, but the transistor sees VGSQ = +0.7468 V because VS = 2.253 V.”",
            "ภาพที่ 4.3 — ข้อ 4 (EE06) ส่วน C: ขั้นตอนคำนวณ VG = VDD*R2/(R1+R2) = 15*100000/(400000+100000) = 3 V, Line form VGS = A − B*ID (A = 3 V, B = 200 V/A), "
            "Intersection IDQ = 11.266 mA, VGSQ = 0.746794 V, Check VGSQ = 3 − 200·0.011266 = 0.746794 V, Node voltages VS = 2.25321 V, VD = 9.36699 V, VDSQ = 7.11378 V, "
            "Region check 7.11378 V ≥ 4.74679 V → SATURATION; ตาราง Algebraic roots (−18.7468 V rejected / +0.7468 V accepted); Warnings: W8",
        ],
    ),
    dict(
        fig="5", tag="ข้อ 5", img="EE07",
        title="ข้อ 5 — EE07 · e-MOSFET (Enhancement MOSFET): Fixed bias + กรณีลด VG ต่ำกว่า VT",
        case_row="ข้อ 5 / EE07 · e-MOSFET (N-channel, enhancement) · Fixed bias",
        given="VDD = 15 V · RD = 2 kΩ · RS = 0 Ω (source ต่อกราวด์) · VGG = +4 V · VT = 2 V · K = 1 mA/V²",
        check="“Square-law พร้อม Threshold; ลด VG ต่ำกว่า VT แล้วเป็น Cutoff”",
        q=Q["EE07"],
        warn="W2 — RS = 0 Ω: fixed gate bias ไม่มี source feedback, ID ขึ้นกับ K และ VT ของอุปกรณ์โดยตรง",
        verdict=[
            "**Square-law พร้อม Threshold:** e-MOSFET ใช้ ID = K·(VGS − VT)² เมื่อ VGS > VT (และ ID = 0 เมื่อ VGS ≤ VT); ที่ VGSQ = VGG = +4 V: "
            "IDQ = K(VGSQ − VT)² = 1 mA/V² × (4 V − 2 V)² = 1 × 4 = 4.0000 mA ✓ (ส่วน C: “Device law: ID = K*(VGS − VT)^2, K = 1 mA/V^2, VT = 2 V” และ "
            "“ID from law: IDQ = 1 mA/V^2 * (4 − 2)^2 = 4 mA”)",
            "**โหนดและ Region:** VS = 0 V, VD = VDD − IDQ·RD = 15 − 4 mA × 2 kΩ = 7.0000 V → VDSQ = 7.0000 V ≥ VGSQ − VT = 4 − 2 = 2.0000 V → **SATURATION, MODEL_VALID** ✓; "
            "กราฟ A แสดงเส้น Bias Line VGS = VGG = +4 V ตัดกราฟพาราโบลาที่ Q(4 V, 4 mA) และกราฟ B แสดง Drain Load Line VDS = 15 − ID·2 kΩ ผ่าน Q(7 V, 4 mA)",
            "**คำเตือน W2:** fixed gate bias ไม่มี source feedback → ค่า Q ขึ้นกับ K และ VT ของอุปกรณ์ตรง ๆ (เหมือน EE01)",
            "**กรณีทดสอบย่อยตามคอมเมนต์ — ลด VG ต่ำกว่า VT:** ปรับ VGG = 1.5 V (< VT = 2 V) โดยคง VDD = 15 V, RD = 2 kΩ, VT = 2 V, K = 1 mA/V² (ภาพที่ 5.4–5.6) → "
            "โปรแกรมตรวจว่า VGSQ = +1.5000 V ไม่ทำให้อุปกรณ์นำกระแส (VGS ≤ VT = 2 V) จึงรายงาน **CUTOFF, IDQ = 0 mA, VDSQ = 15.0000 V** (VD = 15 V เพราะไม่มีกระแสไหลผ่าน RD, VS = 0 V) "
            "และไม่ฝืนใช้สมการ square-law — สอดคล้อง ER-02 (ไม่ยืนยัน Q-point เมื่อแบบจำลองไม่ครอบคลุมสถานะนั้น)",
        ],
        captions=[
            "ภาพที่ 5.1 — ข้อ 5 (EE07) ส่วน A: preset EE07 · e-MOSFET - Fixed bias, ค่า VDD = 15 V, RD = 2 kΩ, VGG = +4 V, VT = 2 V, K = 1 mA/V² "
            "(Device law: ID = K*(VGS − VT)^2; Bias relation: VGS = VGG (source grounded)) และแผนภาพวงจร Fixed bias",
            "ภาพที่ 5.2 — ข้อ 5 (EE07) ส่วน B: กราฟ A — เส้น Transfer characteristic ID = K(VGS − VT)² เริ่มนำที่ VGS = VT = 2 V และตัด Bias Line VGS = +4 V ที่ Q(4 V, 4 mA) "
            "(จุด Q อยู่เหนือ VGS = VT); กราฟ B — Drain Load Line VDS = 15 − ID·2 kΩ ผ่าน Q(7 V, 4 mA); การ์ด Q-point: IDQ = 4 mA, VGSQ = +4.0000 V, VDSQ = 7.0000 V, "
            "VG = +4.0000 V, VS = 0.0000 V, VD = 7.0000 V, VDS(sat,min) = VGSQ − VT = 2.0000 V, สถานะ MODEL_VALID",
            "ภาพที่ 5.3 — ข้อ 5 (EE07) ส่วน C: ขั้นตอนคำนวณ Device law ID = K*(VGS − VT)^2, K = 1 mA/V^2, VT = 2 V; ID from law: IDQ = 1 mA/V^2 * (4 − 2)^2 = 4 mA; "
            "Node voltages VS = 0 V, VD = 7 V, VDSQ = 7 V; Region check 7 V ≥ 2 V → SATURATION — model valid; Warnings: W2",
        ],
        cutoff=dict(
            sub="กรณีทดสอบย่อยตามคอมเมนต์: ลด VG ต่ำกว่า VT — VGG = 1.5 V < VT = 2 V (กรอกในฟอร์มเอง ไม่ได้กด preset เพราะต้องแก้ค่า VGG)",
            given="device = e-MOSFET · method = Fixed bias · VDD = 15 V · RD = 2 kΩ · VGG = 1.5 V (< VT = 2 V) · VT = 2 V · K = 1 mA/V²",
            q=Q["CUT"],
            warn="W2 — RS = 0 Ω: fixed gate bias ไม่มี source feedback (เหมือน EE07 ปกติ)",
            verdict=[
                "**ผลที่ได้:** VGSQ = +1.5000 V ≤ VT = 2 V → ช่องนำกระแสไม่เปิด; การ์ด Q-point แสดงป้าย **CUTOFF** และข้อความ "
                "“VGSQ = 1.5 V does not turn the device on (VGS <= VT = 2 V) → IDQ = 0 A.” — IDQ = 0 mA, VDSQ = 15.0000 V, VG = +1.5000 V, VS = 0 V, VD = 15.0000 V",
                "**ขั้นตอน (ส่วน C):** “Cutoff check: at ID = 0, VGS = A = 1.5 V and VGS <= VT = 2 V → the channel is off, IDQ = 0 A” — โปรแกรมตรวจเงื่อนไข cutoff ก่อน "
                "จึงไม่นำสมการ square-law มาคำนวณหาคำตอบที่ผิด (ER-02); กราฟ B แสดง Q ที่ (15 V, 0 mA) ซึ่งเป็นปลายล่างของ Drain Load Line",
                "**สรุปตามคอมเมนต์:** EE07 ปกติ (VG = 4 V > VT) เป็น SATURATION, IDQ = 4 mA; เมื่อลด VG เหลือ 1.5 V (< VT) เป็น CUTOFF, IDQ = 0 mA — ตรงตาม “ลด VG ต่ำกว่า VT แล้วเป็น Cutoff”",
            ],
            captions=[
                "ภาพที่ 5.4 — ข้อ 5 (EE07) กรณีทดสอบย่อย “ลด VG ต่ำกว่า VT” ส่วน A: กรอก device = e-MOSFET, Bias method = Fixed bias, VDD = 15 V, RD = 2 kΩ, "
                "VGG = 1.5 V (< VT = 2 V), VT = 2 V, K = 1 mA/V² พร้อมแผนภาพวงจร Fixed bias",
                "ภาพที่ 5.5 — ข้อ 5 (EE07) กรณี VG = 1.5 V < VT ส่วน B: สถานะเปลี่ยนเป็น CUTOFF (ป้ายสีเทา); การ์ด Q-point ระบุ “VGSQ = 1.5 V does not turn the device on "
                "(VGS <= VT = 2 V) → IDQ = 0 A”, IDQ = 0 mA, VGSQ = +1.5000 V, VDSQ = 15.0000 V, VG = +1.5000 V, VS = 0.0000 V, VD = 15.0000 V, "
                "VDS(sat,min) = VGSQ − VT = −0.5000 V; กราฟ B แสดง Q ที่ (15 V, 0 mA) บนปลายล่างของ Drain Load Line",
                "ภาพที่ 5.6 — ข้อ 5 (EE07) กรณี VG = 1.5 V < VT ส่วน C: ขั้นตอน “Line form: VGS = A − B*ID with A = 1.5 V, B = 0 V/A” และ "
                "“Cutoff check: at ID = 0, VGS = A = 1.5 V and VGS <= VT = 2 V -> the channel is off, IDQ = 0 A” (ไม่มีการใช้สมการ square-law หาคำตอบ) "
                "Node voltages VD = 15 V, VG = 1.5 V; Warnings: W2",
            ],
            imgs=["EE07_cutoff_A.jpg", "EE07_cutoff_B.jpg", "EE07_cutoff_C.jpg"],
        ),
    ),
    dict(
        fig="6", tag="ข้อ 6", img="EE08",
        title="ข้อ 6 — EE08 · e-MOSFET (Enhancement MOSFET): Voltage divider",
        case_row="ข้อ 6 / EE08 · e-MOSFET (N-channel, enhancement) · Voltage divider",
        given="VDD = 15 V · RD = 2 kΩ · RS = 0.5 kΩ · R1 = 200 kΩ · R2 = 100 kΩ · VT = 2 V · K = 0.5 mA/V²",
        check="“สมการและ Q-point ต้องสอดคล้องกับ VG และ RS”",
        q=Q["EE08"], warn=NO_WARN,
        verdict=[
            "**Divider Voltage และ Bias Line:** VG = VDD·R2/(R1 + R2) = 15 × 100 kΩ/(200 kΩ + 100 kΩ) = 5.0000 V; "
            "VGS = VG − ID·RS = 5 − 500·ID (A = 5 V, B = 500 V/A เพราะ RS = 0.5 kΩ); ที่ Q: VGSQ = 5 − 500 × 0.002 = 4.0000 V ✓",
            "**Source Voltage และความสอดคล้องกับ RS:** VS = IDQ·RS = 2.0000 mA × 0.5 kΩ = 1.0000 V → VGSQ = VG − VS = 5.0000 − 1.0000 = 4.0000 V ✓; "
            "ตรวจสมการอุปกรณ์: IDQ = K(VGSQ − VT)² = 0.5 mA/V² × (4 − 2)² = 0.5 × 4 = 2.0000 mA ✓ "
            "(ราก −4.0000 V ถูก reject เพราะ “outside the model window (2 V < VGS <= 7 V)” — ต่ำกว่า VT = 2 V ด้วย; ราก +4.0000 V ถูก accepted)",
            "**โหนดและ Region:** VD = VDD − IDQ·RD = 15 − 2 mA × 2 kΩ = 11.0000 V → VDSQ = VD − VS = 11.0000 − 1.0000 = 10.0000 V ≥ VGSQ − VT = 4 − 2 = 2.0000 V → "
            "**SATURATION, MODEL_VALID** ✓; การ์ด Q-point ยืนยัน “VDSQ = 10 V ≥ VGSQ − VT = 2 V → the square-law saturation model is valid for this Q-point.” "
            "และ “VG = 5 V comes from the divider, but the transistor sees VGSQ = +4 V because VS = 1 V.”",
            "**กราฟ:** กราฟ A — เส้น ID = 0.5 mA/V²(VGS − 2)² ตัด Bias Line VGS = 5 − 500·ID ที่ Q(4 V, 2 mA); กราฟ B — Drain Load Line VDS = 15 − ID(RD + RS) = 15 − ID·2.5 kΩ ผ่าน Q(10 V, 2 mA) "
            "(ตรวจ: 15 − 2 mA × 2.5 kΩ = 10 V ✓); Parameter study (Sweep VDD) แสดงจุด Q ขยับตาม VDD จริง",
        ],
        captions=[
            "ภาพที่ 6.1 — ข้อ 6 (EE08) ส่วน A: preset EE08 · e-MOSFET - Voltage divider, ค่า VDD = 15 V, RD = 2 kΩ, RS = 0.5 kΩ, R1 = 200 kΩ, R2 = 100 kΩ, "
            "VT = 2 V, K = 0.5 mA/V² และแผนภาพวงจร Voltage divider",
            "ภาพที่ 6.2 — ข้อ 6 (EE08) ส่วน B: กราฟ A — เส้น ID = K(VGS − VT)² = 0.5 mA/V²(VGS − 2)² ตัด Bias Line VGS = 5 − 500·ID ที่ Q(4 V, 2 mA); "
            "กราฟ B — Drain Load Line VDS = 15 − ID(2 kΩ + 0.5 kΩ) ผ่าน Q(10 V, 2 mA); การ์ด Q-point: IDQ = 2 mA, VGSQ = +4.0000 V, VDSQ = 10.0000 V, "
            "VG = +5.0000 V, VS = 1.0000 V, VD = 11.0000 V, VDS(sat,min) = 2.0000 V, MODEL_VALID พร้อมข้อความ “VG = 5 V comes from the divider, but the transistor sees VGSQ = +4 V because VS = 1 V.”",
            "ภาพที่ 6.3 — ข้อ 6 (EE08) ส่วน C: ขั้นตอนคำนวณ VG = VDD*R2/(R1+R2) = 15*100000/(200000+100000) = 5 V, Line form VGS = A − B*ID (A = 5 V, B = 500 V/A), "
            "Intersection IDQ = 2 mA, VGSQ = 4 V, Check VGSQ = 5 − 500·0.002 = 4 V, Node voltages VS = 1 V, VD = 11 V, VDSQ = 10 V, Region check 10 V ≥ 2 V → SATURATION; "
            "ตาราง Algebraic roots (−4.0000 V rejected — outside the model window / +4.0000 V accepted); Warnings: ไม่มีคำเตือน",
        ],
    ),
    dict(
        fig="7", tag="ข้อ 7", img="EE09",
        title="ข้อ 7 — EE09 · e-MOSFET (Enhancement MOSFET): Drain-to-Gate Feedback bias",
        case_row="ข้อ 7 / EE09 · e-MOSFET (N-channel, enhancement) · Drain-to-gate feedback",
        given="VDD = 12 V · RD = 2 kΩ · RS = 0 Ω (source ต่อกราวด์) · RG = 1 MΩ (Gate ต่อ Drain ผ่าน RG) · VT = 2 V · K = 1 mA/V²",
        check="“VG≈VD และได้จุด Q จาก Square-law ร่วมกับ Feedback Line”",
        q=Q["EE09"], warn=NO_WARN,
        verdict=[
            "**VG ≈ VD (เท่ากันในแบบจำลอง IG = 0):** Gate ต่อกับ Drain ผ่าน RG = 1 MΩ และ IG = 0 → ไม่มีแรงดันตกคร่อม RG ดังนั้น VG = VD; การ์ด Q-point ระบุ "
            "“The gate is tied to the drain through RG, so VG = VD = 4 V and VGSQ = VDSQ.”; เพราะ VS = 0 V (RS = 0 Ω) จึงได้ VGSQ = VG − VS = +4.0000 V = VD = VDSQ = +4.0000 V ✓",
            "**Square-law ร่วมกับ Feedback Line:** Feedback Line (Bias relation) คือ VGS = VD = VDD − ID(RD + RS) = 12 − 2000·ID (A = 12 V, B = 2000 V/A); "
            "แก้พร้อม ID = K(VGS − VT)² = 1 mA/V²·(VGS − 2)² → IDQ = 4.0000 mA, VGSQ = +4.0000 V; "
            "ตรวจ: VGSQ = 12 − 2000 × 0.004 = 4 V ✓ และ IDQ = 1 mA/V² × (4 − 2)² = 4 mA ✓ (ส่วน C: “Intersection: solve ID = K*(VGS − VT)^2 together with VGS = A − B*ID → IDQ = 4 mA, VGSQ = 4 V”)",
            "**การเลือกรากกายภาพ:** รากที่สอง VGS = −0.5000 V (ID = 6.2500 mA) ถูก reject เพราะ “VGS = −0.5 V is outside the model window (2 V < VGS <= 7 V)” "
            "(ต่ำกว่า VT = 2 V); ราก VGS = +4.0000 V (ID = 4.0000 mA) ถูก accepted (“inside the model window”) → ระบบเลือก Q นี้",
            "**โหนดและ Region:** VS = 0 V, VD = 12 − 4 mA × 2 kΩ = 4.0000 V = VG ✓; VDSQ = 4.0000 V ≥ VGSQ − VT = 2.0000 V → **SATURATION, MODEL_VALID** ✓; "
            "กราฟ A — Feedback Line VGS = VD = VDD − ID(RD+RS) ตัดกราฟพาราโบลาที่ Q(4 V, 4 mA); กราฟ B — Drain Load Line VDS = 12 − ID·2 kΩ ผ่าน Q(4 V, 4 mA); "
            "ไม่มีคำเตือน (VGSQ = 4 V ≤ 7 V อยู่ใน model window)",
        ],
        captions=[
            "ภาพที่ 7.1 — ข้อ 7 (EE09) ส่วน A: preset EE09 · e-MOSFET - Drain-to-gate feedback, ค่า VDD = 12 V, RD = 2 kΩ, RG = 1 MΩ, VT = 2 V, K = 1 mA/V² "
            "(ช่อง RS ถูกซ่อนเพราะ source ต่อลงกราวด์; Bias relation: VGS = VD = VDD − ID*(RD+RS) (IG = 0)) และแผนภาพวงจร Drain-to-gate feedback (RG ต่อจาก Drain ไป Gate)",
            "ภาพที่ 7.2 — ข้อ 7 (EE09) ส่วน B: กราฟ A — เส้น Square-law ID = 1 mA/V²(VGS − 2)² ตัดเส้น Feedback Line VGS = VD = 12 − 2000·ID ที่ Q(4 V, 4 mA); "
            "กราฟ B — Drain Load Line VDS = 12 − 2000·ID ผ่าน Q(4 V, 4 mA); การ์ด Q-point: IDQ = 4 mA, VGSQ = +4.0000 V, VDSQ = 4.0000 V, VG = +4.0000 V, "
            "VD = 4.0000 V, VS = 0.0000 V, VDS(sat,min) = 2.0000 V, สถานะ MODEL_VALID พร้อมข้อความ “The gate is tied to the drain through RG, so VG = VD = 4 V and VGSQ = VDSQ.”",
            "ภาพที่ 7.3 — ข้อ 7 (EE09) ส่วน C: ขั้นตอนคำนวณ Device law ID = K*(VGS − VT)^2, Bias relation VGS = VD = VDD − ID*(RD+RS) (IG = 0), "
            "“gate tied to drain through RG, IG = 0 → VG = VD = 4 V”, Line form VGS = A − B*ID (A = 12 V, B = 2000 V/A), Intersection IDQ = 4 mA, VGSQ = 4 V, "
            "Check VGSQ = 12 − 2000·0.004 = 4 V, Node voltages VS = 0 V, VD = 4 V, VG = 4 V, VGSQ = VDSQ = 4 V, Region check 4 V ≥ 2 V → SATURATION; "
            "ตาราง Algebraic roots (−0.5000 V rejected / +4.0000 V accepted); Warnings: ไม่มีคำเตือน",
        ],
    ),
]

EXTRA_ITEMS = [
    dict(
        fig="8", tag="เพิ่มเติม", img="EE01",
        title="เพิ่มเติม — EE01 · JFET N-channel: Fixed bias (เลือกค่าพร้อมเหตุผล)",
        case_row="เพิ่มเติม / EE01 · JFET (N-channel) · Fixed bias",
        given="VDD = 15 V · RD = 2 kΩ · RS = 0 Ω (source ต่อกราวด์) · VGG = −2 V · IDSS = 8 mA · VP = −4 V",
        check="เพิ่มเติม (นอกตารางคอมเมนต์): ต้องครอบคลุมทั้ง 9 เคส EE01–EE09 — เลือกค่าเองพร้อมเหตุผล",
        q=Q["EE01"],
        warn="W2 — RS = 0 Ω: fixed gate bias ไม่มี source feedback, ID ขึ้นกับ IDSS/VP โดยตรง",
        reason="**เหตุผลการเลือกค่า:** JFET N-channel ต้องใช้ VGG เป็นลบ (−2 V) เพื่อให้ VGS อยู่ใน model window (−4 V < VGS ≤ 0 V); "
               "เลือก RD = 2 kΩ เพื่อให้ VDSQ สูงกว่า VGSQ − VP = 2 V อย่างมาก จึงอยู่ใน saturation ชัดเจน และ IDQ = 2 mA ไม่สูงเกินขอบเขตของอุปกรณ์",
        verdict=[
            "**VGS จาก fixed bias:** VGSQ = VGG = −2.0000 V (ไม่ขึ้นกับ ID); ตรวจสอบว่าอยู่ใน model window −4 V < VGS ≤ 0 V ✓",
            "**ID จาก Shockley:** IDQ = IDSS(1 − VGSQ/VP)² = 8 mA × (1 − (−2)/(−4))² = 8 × (0.5)² = 2.0000 mA ✓",
            "**โหนดและ Region:** VS = 0 V, VD = VDD − IDQ·RD = 15 − 2 mA × 2 kΩ = 11.0000 V → VDSQ = 11.0000 V ≥ VGSQ − VP = −2 − (−4) = 2.0000 V → **SATURATION, MODEL_VALID** ✓; "
            "กราฟ A: Bias Line VGS = −2 V (เส้นตั้ง) ตัดเส้น Shockley ที่ Q(−2 V, 2 mA); กราฟ B: Drain Load Line VDS = 15 − ID·2 kΩ ผ่าน Q(11 V, 2 mA) ✓",
            "**คำเตือน W2:** fixed gate bias ไม่มี source feedback → ค่า Q ขึ้นกับ IDSS และ VP ของอุปกรณ์โดยตรง (โปรแกรมแจ้งเตือนแล้ว)",
        ],
        captions=[
            "ภาพที่ 8.1 — เพิ่มเติม (EE01) ส่วน A: preset EE01 · JFET - Fixed bias, ค่า VDD = 15 V, RD = 2 kΩ, VGG = −2 V, IDSS = 8 mA, VP = −4 V "
            "(ช่อง RS ถูกซ่อนเพราะ fixed bias ต่อ source ลงกราวด์) และแผนภาพวงจร Fixed bias",
            "ภาพที่ 8.2 — เพิ่มเติม (EE01) ส่วน B: กราฟ A — เส้น Shockley ตัด Bias Line VGS = VGG = −2 V ที่ Q(−2 V, 2 mA); กราฟ B — Drain Load Line "
            "VDS = 15 − ID·2 kΩ ผ่าน Q(11 V, 2 mA); การ์ด Q-point: IDQ = 2 mA, VGSQ = −2.0000 V, VDSQ = 11.0000 V, VG = −2.0000 V, VS = 0.0000 V, "
            "VD = 11.0000 V, VDS(sat,min) = 2.0000 V, สถานะ MODEL_VALID",
            "ภาพที่ 8.3 — เพิ่มเติม (EE01) ส่วน C: ขั้นตอนคำนวณ VGS fixed: VGSQ = VGG = −2 V, ID from law: IDQ = 8 mA·(1 − (−2)/(−4))² = 2 mA, "
            "Node voltages VD = 11 V, VDSQ = 11 V, Region check 11 V ≥ 2 V → SATURATION — model valid; Warnings: W2",
        ],
    ),
    dict(
        fig="9", tag="เพิ่มเติม", img="EE05",
        title="เพิ่มเติม — EE05 · d-MOSFET (Depletion MOSFET): Self-bias (เลือกค่าพร้อมเหตุผล)",
        case_row="เพิ่มเติม / EE05 · d-MOSFET (N-channel, depletion) · Self-bias",
        given="VDD = 15 V · RD = 1 kΩ · RS = 0.5 kΩ · RG = 1 MΩ · IDSS = 8 mA · VP = −4 V ( handout เปิดให้นักศึกษาเลือกค่าเอง)",
        check="เพิ่มเติม (นอกตารางคอมเมนต์): ต้องครอบคลุมทั้ง 9 เคส EE01–EE09 — เลือกค่าเองพร้อมเหตุผล",
        q=Q["EE05"], warn=NO_WARN,
        reason="**เหตุผลการเลือกค่า:** Self-bias ให้ VGS = −ID·RS โดยอัตโนมัติ; เลือก RS = 0.5 kΩ และ RD = 1 kΩ เพื่อให้ได้ Q กลางกราฟ "
               "(IDQ ≈ 3.06 mA < IDSS = 8 mA, VDSQ ≈ 10.42 V > VGSQ − VP ≈ 2.47 V) มี headroom ทั้งฝั่ง VD และ VDS และ VGSQ ยังเป็นลบจึงไม่ trigger คำเตือน W8",
        verdict=[
            "**Bias Line:** VGS = −ID·RS = −500·ID (A = 0 V, B = 500 V/A); Intersection กับ Shockley ID = 8 mA·(1 − VGS/(−4))² → "
            "IDQ = 3.0557 mA, VGSQ = −1.5279 V; ตรวจ: VGSQ = 0 − 500 × 0.00305573 = −1.52786 V ✓",
            "**การเลือกรากกายภาพ:** ราก VGS = −10.4721 V (ID = 20.9443 mA) ถูก reject เพราะอยู่นอก model window (−4 V < VGS ≤ 4 V); "
            "ราก VGS = −1.5279 V (ID = 3.0557 mA) ถูก accepted (“inside the model window”)",
            "**โหนดและ Region:** VS = IDQ·RS = 3.0557 mA × 0.5 kΩ = 1.5279 V, VD = VDD − IDQ·RD = 15 − 3.0557 mA × 1 kΩ = 11.9443 V → "
            "VDSQ = VD − VS = 10.4164 V ≥ VGSQ − VP = −1.5279 − (−4) = 2.4721 V → **SATURATION, MODEL_VALID** ✓; "
            "กราฟ B: Drain Load Line VDS = 15 − ID(RD + RS) = 15 − ID·1.5 kΩ ผ่าน Q(10.416 V, 3.056 mA) ✓",
            "**คำเตือน:** ไม่มี — VGSQ = −1.53 V ≤ 0.5 V จึงไม่อยู่ในเงื่อนไข W8 และ Q-point อยู่ในขอบเขตแบบจำลองทุกข้อ",
        ],
        captions=[
            "ภาพที่ 9.1 — เพิ่มเติม (EE05) ส่วน A: preset EE05 · d-MOSFET - Self-bias, ค่า VDD = 15 V, RD = 1 kΩ, RS = 0.5 kΩ, RG = 1 MΩ, "
            "IDSS = 8 mA, VP = −4 V และแผนภาพวงจร Self-bias",
            "ภาพที่ 9.2 — เพิ่มเติม (EE05) ส่วน B: กราฟ A — Shockley ตัด Bias Line VGS = −500·ID ที่ Q(−1.5279 V, 3.056 mA); กราฟ B — Drain Load Line "
            "VDS = 15 − ID·1.5 kΩ ผ่าน Q(10.416 V, 3.056 mA); การ์ด Q-point: IDQ = 3.056 mA, VGSQ = −1.5279 V, VDSQ = 10.4164 V, VG = +0.0000 V, "
            "VS = 1.5279 V, VD = 11.9443 V, VDS(sat,min) = 2.4721 V, สถานะ MODEL_VALID",
            "ภาพที่ 9.3 — เพิ่มเติม (EE05) ส่วน C: ขั้นตอนคำนวณ Bias relation VGS = −ID*RS, Line form VGS = A − B*ID (A = 0 V, B = 500 V/A), "
            "Intersection IDQ = 3.05573 mA, VGSQ = −1.52786 V, Check VGSQ = 0 − 500·0.00305573 = −1.52786 V, Node voltages VS = 1.52786 V, VD = 11.9443 V, "
            "VDSQ = 10.4164 V, Region check 10.4164 V ≥ 2.47214 V → SATURATION; ตาราง Algebraic roots (−10.4721 V rejected / −1.5279 V accepted); Warnings: ไม่มีคำเตือน",
        ],
    ),
]


def render_item(doc, item, *, new_page=True):
    fig = item["fig"]
    if new_page:
        page_break(doc)
    banner(doc, item["title"], fill="0F2D4C", size=12.5, outline=0, before=2, after=6)
    q = item["q"]
    rows = [
        ("ข้อ / เคส / วงจร", item["case_row"], None),
        ("ค่าที่กำหนด (input)", item["given"], None),
        ("สิ่งที่คอมเมนต์ให้ตรวจ", item["check"], "FFF6DC"),
        ("ผลจากโปรแกรม (Q-point)", fmt_q(q), "E9F6EF"),
        ("สถานะ / คำเตือน", fmt_status(q) + "\nคำเตือน: " + item["warn"], None),
    ]
    if item.get("reason"):
        rows.insert(3, ("เหตุผลการเลือกค่า", item["reason"], "EEF3F9"))
    kv_table(doc, rows)
    subhead(doc, "ผลตรวจตามคอมเมนต์ — " + item["tag"] + " (" + item["img"] + ")")
    if item.get("reason"):
        pass
    for v in item["verdict"]:
        bullet(doc, v)
    for idx, (img_name, cap) in enumerate(zip(
        [f"{item['img']}_A.jpg", f"{item['img']}_B.jpg", f"{item['img']}_C.jpg"], item["captions"]
    )):
        path = CROPS / img_name
        if not path.exists():
            raise FileNotFoundError(path)
        add_figure(doc, path, cap, width_cm=16.6 if idx == 0 else 16.3)

    cut = item.get("cutoff")
    if cut:
        page_break(doc)
        banner(doc, cut["sub"], fill="0B6B5B", size=11, outline=1, before=2, after=6)
        qc = cut["q"]
        kv_table(doc, [
            ("ค่าที่กรอก (input)", cut["given"], None),
            ("ผลจากโปรแกรม (Q-point)", fmt_q(qc), "E9F6EF"),
            ("สถานะ / คำเตือน", fmt_status(qc) + "\nคำเตือน: " + cut["warn"], None),
        ])
        subhead(doc, "ผลตรวจตามคอมเมนต์ — ข้อ 5 (EE07) กรณีลด VG < VT")
        for v in cut["verdict"]:
            bullet(doc, v)
        for idx, (img_name, cap) in enumerate(zip(cut["imgs"], cut["captions"])):
            path = CROPS / img_name
            if not path.exists():
                raise FileNotFoundError(path)
            add_figure(doc, path, cap, width_cm=16.6 if idx == 0 else 16.3)


# ---------------------------------------------------------------------------
# Section: per-comment items
# ---------------------------------------------------------------------------
page_break(doc)
banner(doc, "ส่วนที่ 1 — รายละเอียดรายข้อ (ข้อ 1–7 ตามตารางคอมเมนต์)", fill="0B6B5B", size=13, outline=0, before=2, after=4)
para(doc, "ทุกข้อมีหัวข้อสีน้ำเงินเข้มระบุ “ข้อ n — EE0x” ชัดเจน (ข้อ 2–7 และกรณีทดสอบย่อยเริ่มที่หน้าใหม่; ข้อ 1 เริ่มต่อจากคำนำนี้); "
          "ตารางด้านบนของแต่ละข้อสรุปค่าที่กรอก สิ่งที่คอมเมนต์ให้ตรวจ ผลจากโปรแกรม และสถานะ/คำเตือน; ตามด้วยเหตุผลการตรวจและภาพแคป 3 ส่วน (A, B, C) "
          "ที่มีเลขภาพ “ภาพที่ n.1, n.2, n.3” ตรงกับข้อนั้น — ดูดัชนีภาพรวมได้ที่หน้า 1",
     size=9, color=GREY, space_after=6)
para(doc, "ข้อ 1 = EE02 · ข้อ 2 = EE03 · ข้อ 3 = EE04 · ข้อ 4 = EE06 · ข้อ 5 = EE07 (+ กรณีลด VG < VT) · ข้อ 6 = EE08 · ข้อ 7 = EE09",
     size=9.5, bold=True, color=NAVY, space_after=4)

for i, it in enumerate(ITEMS):
    render_item(doc, it, new_page=(i > 0))

# ---------------------------------------------------------------------------
# Section: extra coverage (EE01, EE05)
# ---------------------------------------------------------------------------
page_break(doc)
banner(doc, "ส่วนที่ 2 — เพิ่มเติม: EE01 และ EE05 (เลือกค่าพร้อมเหตุผล) เพื่อให้ครอบคลุมทั้ง 9 เคส", fill="0B6B5B", size=13, outline=0, before=2, after=4)
para(doc, "ตารางคอมเมนต์กล่าวถึงเฉพาะ 7 เคสในตาราง แต่ handout กำหนดให้โปรแกรมรองรับทั้ง 9 เคส (EE01–EE09) — ส่วนนี้จึงเพิ่มหลักฐานของ "
          "EE01 (JFET Fixed bias) และ EE05 (d-MOSFET Self-bias) ซึ่งเป็นเคสที่ handout เปิดให้นักศึกษาเลือกค่าเอง พร้อมเหตุผลการเลือกค่าและผลจากเว็บแอป",
     size=9.5, color=GREY, space_after=4)
for i, it in enumerate(EXTRA_ITEMS):
    render_item(doc, it, new_page=(i > 0))

# ---------------------------------------------------------------------------
# Section: 9/9 coverage table from `py run.py ee`
# ---------------------------------------------------------------------------
page_break(doc)
banner(doc, "ส่วนที่ 3 — การครอบคลุมทั้ง 9 เคส (EE01–EE09): ผลจาก py run.py ee", fill="0F2D4C", size=13, outline=0, before=2, after=4)
para(doc, "ตารางด้านล่างคัดลอกจากผลรันจริงของคำสั่ง py run.py ee (expected = คำนวณมือ, observed = ผลจากโปรแกรม) — ทุกแถวเป็น PASS; "
          "ตอนท้ายคำสั่งสรุป “EE cases: 9/9 PASS | limit cases: 5/5 PASS”", size=9.3, color=GREY, space_after=5)
COV_W = [1.35, 3.55, 5.2, 5.2, 1.3]
cov = make_table(doc, COV_W)
add_row(cov, COV_W, ["เคส", "FET / วิธีไบแอส", "ค่าที่คำนวณด้วยมือ (expected)", "ผลจากโปรแกรม (observed)", "ผล"], header=True, size=8.2)
for k, res in enumerate(run_all()):
    fill = "F2F7FB" if k % 2 == 0 else "FFFFFF"
    row = cov.add_row()
    row_props(row)
    vals = [res.case_id, res.name, res.expected, res.observed, "PASS" if res.passed else "FAIL"]
    for j, val in enumerate(vals):
        c = row.cells[j]
        c.width = Cm(COV_W[j])
        if j == 0:
            set_cell(c, val, size=8.2, bold=True, color=NAVY, fill=fill, align=WD_ALIGN_PARAGRAPH.CENTER)
        elif j == 4:
            set_cell(c, val, size=8.2, bold=True, color=GREEN, fill="DDF2E6", align=WD_ALIGN_PARAGRAPH.CENTER)
        else:
            set_cell(c, mm(val), size=8.0, fill=fill)

subhead(doc, "Model-limit cases (ER-02): โปรแกรมต้องปฏิเสธ/เตือน ไม่ฝืนรายงาน Q-point", before=12)
para(doc, "ผลรันจริงจาก py run.py ee — 5/5 PASS; X2 คือกรณี EE07 ที่ลด VG < VT ซึ่งแคปไว้ในข้อ 5 (ภาพที่ 5.4–5.6), X4 คือการเลือกรากกายภาพของ EE03 "
          "ซึ่งแคปไว้ในข้อ 2 (ภาพที่ 2.3), X1 และ X3 แสดงในภาคผนวก ก", size=9, color=GREY, space_after=5)
LIM_W = [1.3, 4.6, 4.6, 5.2, 1.3]
lim = make_table(doc, LIM_W)
add_row(lim, LIM_W, ["เคส", "เงื่อนไข / อินพุต", "ผลที่คาดหวัง (expected)", "ผลจากโปรแกรม (observed)", "ผล"], header=True, size=8.2)
for k, res in enumerate(run_limits()):
    fill = "F2F7FB" if k % 2 == 0 else "FFFFFF"
    row = lim.add_row()
    row_props(row)
    vals = [res.case_id, res.given, res.expected, res.observed, "PASS" if res.passed else "FAIL"]
    for j, val in enumerate(vals):
        c = row.cells[j]
        c.width = Cm(LIM_W[j])
        if j == 0:
            set_cell(c, val, size=8.2, bold=True, color=NAVY, fill=fill, align=WD_ALIGN_PARAGRAPH.CENTER)
        elif j == 4:
            set_cell(c, val, size=8.2, bold=True, color=GREEN, fill="DDF2E6", align=WD_ALIGN_PARAGRAPH.CENTER)
        else:
            set_cell(c, mm(val), size=8.0, fill=fill)

para(doc, "สรุปผลรัน: EE cases: 9/9 PASS   |   limit cases: 5/5 PASS   ·   py -m unittest discover -s tests → Ran 40 tests OK   ·   py run.py selftest → 7/7 PASS",
     size=9.5, bold=True, color=TEAL, space_before=10, space_after=4)

# ---------------------------------------------------------------------------
# Appendix A: model-limit screenshots X1 and X3
# ---------------------------------------------------------------------------
page_break(doc)
banner(doc, "ภาคผนวก ก — ตัวอย่างกรณีที่แบบจำลองไม่ครอบคลุม (X1 = REGION_FAIL/OHMIC, X3 = INPUT_INVALID)", fill="0F2D4C", size=12.5, outline=0, before=2, after=4)
para(doc, "หลักฐานเสริมตาม ER-02 (ไม่ยืนยัน Q-point เมื่อแบบจำลองไม่ครอบคลุมสถานะ): ทั้งสองกรณีแคปจากหน้า /solve ของเว็บแอปจริงเช่นเดียวกับข้อ 1–7",
     size=9.3, color=GREY, space_after=4)

subhead(doc, "X1 — EE02 แต่ลด VDD = 6 V (VDD = 6 V · RD = 2 kΩ · RS = 1 kΩ · IDSS = 8 mA · VP = −4 V)")
for v in [
    "**ผลจากโปรแกรม:** แก้สมการได้ IDQ = 2.0000 mA, VGSQ = −2.0000 V แต่ VDSQ = 0 V < VGSQ − VP = 2 V → อุปกรณ์อยู่ในโซน Ohmic ซึ่งแบบจำลอง saturation ไม่ครอบคลุม; "
    "สถานะที่แสดงคือ **REGION_FAIL (OHMIC — region not covered)** พร้อมข้อความ “VDSQ = 0 V < VGSQ − VP = 2 V → the device is in the ohmic region, so this model cannot confirm a Q-point.” "
    "และคำเตือน W3 (“VDSQ = 0 V < VGSQ − VP = 2 V: the device is in the ohmic/triode region, so this square-law model is NOT applicable and IDQ must not be reported as a valid Q-point.”)",
    "**Parameter study (Sweep RS):** ที่ RS = 1.0 kΩ (ค่าปัจจุบัน) และ 1.1–1.2 kΩ สถานะเป็น REGION_FAIL; ที่ RS = 0.8–0.9 kΩ สถานะเป็น NO_ROOT — โปรแกรมไม่รายงาน Q-point ที่ใช้ได้ในทุกแถว",
]:
    bullet(doc, v)
add_figure(doc, CROPS / "X1_ohmic_A.jpg",
           "ภาพที่ ก.1 — X1 (EE02 ที่ VDD = 6 V) ส่วน A: ค่าที่กรอก VDD = 6 V, RD = 2 kΩ, RS = 1 kΩ, RG = 1 MΩ, IDSS = 8 mA, VP = −4 V และแผนภาพวงจร Self-bias",
           width_cm=15.6)
add_figure(doc, CROPS / "X1_ohmic_B.jpg",
           "ภาพที่ ก.2 — X1 ส่วน B: กราฟ A — Shockley ตัด Bias Line ที่ (−2 V, 2 mA) แต่กราฟ B — Q ตกในพื้นที่ shade (ohmic region) ที่ (VDSQ = 0 V, IDQ = 2 mA); "
           "การ์ด Q-point แสดงป้าย REGION_FAIL (สีเหลือง) และข้อความ “VDSQ = 0 V < VGSQ − VP = 2 V → the device is in the ohmic region, so this model cannot confirm a Q-point.”",
           width_cm=16.0)
add_figure(doc, CROPS / "X1_ohmic_C.jpg",
           "ภาพที่ ก.3 — X1 ส่วน C: Region check: VDSQ < VGSQ − VP = 2 V → OHMIC — region not covered; Warnings: W3 (VDSQ = 0 V < VGSQ − VP = 2 V: … this square-law model is NOT applicable and IDQ must not be reported as a valid Q-point.)",
           width_cm=16.0)

page_break(doc)
subhead(doc, "X3 — JFET Fixed bias ที่ VGG = +2 V (VDD = 15 V · RD = 2 kΩ · VGG = +2 V · IDSS = 8 mA · VP = −4 V)")
for v in [
    "**ผลจากโปรแกรม:** ไบแอสนี้ขอ VGS = +2 V ซึ่งอยู่นอก model window ของ JFET (−4 V < VGS ≤ 0 V); โปรแกรมรายงานสถานะ **INPUT_INVALID** (ป้ายสีแดง) "
    "พร้อมข้อความ “Input invalid: the device model does not cover the gate bias this network asks for.” และไม่คำนวณ Q-point (IDQ = 0 A, VGSQ = +2.0000 V, VDSQ = 15.0000 V เป็นเพียงค่าโหนดจาก ID = 0)",
    "**คำเตือน W7:** “VGS would be 2 V > 0 V: a JFET gate junction would be forward biased, so the Shockley model does not cover this bias. Use a negative gate supply, or use the d-MOSFET / e-MOSFET when the gate bias is positive.” "
    "— ขั้นตอนในส่วน C ระบุ “Invalid input: … No drain current and no Q-point are computed; see the warning below.” (ER-02)",
]:
    bullet(doc, v)
add_figure(doc, CROPS / "X3_invalid_A.jpg",
           "ภาพที่ ก.4 — X3 (JFET Fixed bias, VGG = +2 V) ส่วน A: ค่าที่กรอก VDD = 15 V, RD = 2 kΩ, VGG = +2 V, IDSS = 8 mA, VP = −4 V และแผนภาพวงจร Fixed bias",
           width_cm=15.6)
add_figure(doc, CROPS / "X3_invalid_B.jpg",
           "ภาพที่ ก.5 — X3 ส่วน B: การ์ด Q-point แสดงป้าย INPUT_INVALID (สีแดง) และข้อความ “Input invalid: the device model does not cover the gate bias this network asks for.”; "
           "กราฟ A/B แสดงเฉพาะเส้นอุปกรณ์กับเส้น Bias Line โดยไม่มีจุด Q (Q ไม่ถูกยืนยัน)",
           width_cm=16.0)
add_figure(doc, CROPS / "X3_invalid_C.jpg",
           "ภาพที่ ก.6 — X3 ส่วน C: ขั้นตอน “Invalid input: the bias network asks for VGS = +2 V, but the JFET model is only valid for −4 V < VGS <= 0 V. No drain current and no Q-point are computed; see the warning below.” และ Warnings: W7",
           width_cm=16.0)

# ---------------------------------------------------------------------------
# Appendix B: how to reproduce + files
# ---------------------------------------------------------------------------
page_break(doc)
banner(doc, "ภาคผนวก ข — วิธีทำซ้ำและไฟล์หลักฐาน", fill="0F2D4C", size=12.5, outline=0, before=2, after=4)
for v in [
    "**เริ่มเว็บแอป:** ที่โฟลเดอร์ jfet-analyzer รัน `py run.py fetweb --port 8001` แล้วเปิด http://127.0.0.1:8001/ (ค่าเริ่มต้นแสดง EE02)",
    "**แคปเคส EE01–EE09:** กดปุ่ม preset ตามหมายเลขเคส (แถบ “REFERENCE CASES EE01–EE09”) เช่น ข้อ 1 กด “EE02 · JFET - Self-bias” → หน้า /solve แสดงผล → แคปหน้าจอเต็มหน้า (ภาพต้นฉบับอยู่ใน docs/evidence/lab06/EE01.jpeg … EE09.jpeg)",
    "**แคปกรณีลด VG < VT ของ EE07:** เลือก FET family = e-MOSFET, Bias method = Fixed bias, กรอก VDD = 15 V, RD = 2 kΩ, VGG = 1.5 V, VT = 2 V, K = 1 mA/V² แล้วกด “Analyze Q-point” (ภาพต้นฉบับ EE07_cutoff.jpeg)",
    "**แคปภาคผนวก ก:** X1 = JFET Self-bias ที่ VDD = 6 V, RD = 2 kΩ, RS = 1 kΩ, IDSS = 8 mA, VP = −4 V (X1_ohmic.jpeg); X3 = JFET Fixed bias ที่ VDD = 15 V, RD = 2 kΩ, VGG = +2 V, IDSS = 8 mA, VP = −4 V (X3_invalid.jpeg)",
    "**การแบ่งภาพ:** ภาพเต็มหน้าถูกตัดเป็น 3 ส่วนต่อเคสโดยไม่แก้ไขเนื้อหา: A = ชื่อเรื่อง + แถบ preset + ฟอร์มอินพุต + แผนภาพวงจร, B = กราฟทั้งสอง (Transfer characteristic ∩ Bias line และ DC Drain Load Line) + การ์ด Q-point & สถานะ, C = ขั้นตอนการคำนวณ + ตารางรากสมการ + Warnings",
    "**ไฟล์ในโปรเจกต์:** ภาพเต็มหน้า docs/evidence/lab06/*.jpeg · ภาพตัด docs/evidence/lab06/crops/*.jpg · ไฟล์ Word นี้ docs/Lab06_Evidence_Checklist.docx · สคริปต์สร้างภาพตัด docs/evidence/lab06/build_evidence.py และสคริปต์สร้างเอกสาร docs/evidence/lab06/build_docx.py",
    "**ตรวจทานตัวเลข:** `py run.py ee` (EE 9/9 PASS · limit 5/5 PASS) · `py -m unittest discover -s tests` (Ran 40 tests OK) · `py run.py selftest` (7/7 PASS) · `py run.py fetweb --port 8001`",
]:
    bullet(doc, v)

para(doc, "หมายเหตุ: ตัวเลขในภาพแคปเป็นผลจากหน้า /solve ในรอบที่แคป โดยใช้หน่วยตามที่กรอกในฟอร์ม (V, kΩ, mA, mA/V²) และหน้าจอแสดงหน่วยที่แปลงเป็น SI แล้ว; "
          "ค่าที่แสดงในตารางของเอกสารนี้คำนวณจากตัวแก้สมการตัวเดียวกับเว็บ (src/fetbias.py) ด้วยชุดอินพุตเดียวกันทุกประการ",
     size=8.4, italic=True, color=GREY, space_before=8, space_after=2)

OUT_REPO.parent.mkdir(parents=True, exist_ok=True)
doc.save(str(OUT_REPO))
print("saved:", OUT_REPO, OUT_REPO.stat().st_size)
