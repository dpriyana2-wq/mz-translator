from pathlib import Path
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from .schemas import PageTranslation, TextBlock, TableBlock

ALIGN = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
         "right": WD_ALIGN_PARAGRAPH.RIGHT, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}

OUTPUT_FONT = "Arial"
OUTPUT_FONT_SIZE = Pt(11)

def format_paragraph(paragraph):
    """Apply no-spacing formatting: single line, 0 pt before and after."""
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.line_spacing_rule = WD_LINE_SPACING.SINGLE
    fmt.line_spacing = 1

def format_run(run):
    """Force all output text to Arial 11, including East Asian characters."""
    run.font.name = OUTPUT_FONT
    run.font.size = OUTPUT_FONT_SIZE
    run._element.rPr.rFonts.set(qn("w:ascii"), OUTPUT_FONT)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), OUTPUT_FONT)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), OUTPUT_FONT)
    run._element.rPr.rFonts.set(qn("w:cs"), OUTPUT_FONT)

def set_cell_shading(cell, fill="F2F2F2"):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), fill); tcPr.append(shd)

def set_repeat_table_header(row):
    trPr = row._tr.get_or_add_trPr(); tblHeader = OxmlElement('w:tblHeader'); tblHeader.set(qn('w:val'), "true"); trPr.append(tblHeader)

def configure_section(section, page: PageTranslation):
    section.orientation = WD_ORIENT.LANDSCAPE if page.orientation == "landscape" else WD_ORIENT.PORTRAIT
    section.page_width = Pt(page.page_width_pt)
    section.page_height = Pt(page.page_height_pt)
    section.top_margin = Pt(28); section.bottom_margin = Pt(28)
    section.left_margin = Pt(32); section.right_margin = Pt(32)

def add_text(doc, block: TextBlock):
    p = doc.add_paragraph(); p.alignment = ALIGN.get(block.alignment, WD_ALIGN_PARAGRAPH.LEFT)
    format_paragraph(p)
    run = p.add_run(block.text); run.bold = block.bold or block.type == "heading"; run.italic = block.italic
    format_run(run)

def add_table(doc, block: TableBlock):
    if not block.rows: return
    cols = max(len(r) for r in block.rows)
    table = doc.add_table(rows=len(block.rows), cols=cols)
    table.style = "Table Grid" if block.has_borders else "Table Normal"
    table.autofit = True
    occupied = set()
    for r_idx, row in enumerate(block.rows):
        c_idx = 0
        for cell_data in row:
            while (r_idx, c_idx) in occupied and c_idx < cols: c_idx += 1
            if c_idx >= cols: break
            cell = table.cell(r_idx, c_idx); cell.text = ""
            p = cell.paragraphs[0]; p.alignment = ALIGN.get(cell_data.alignment, WD_ALIGN_PARAGRAPH.LEFT)
            format_paragraph(p)
            run = p.add_run(cell_data.text); run.bold = cell_data.bold; format_run(run)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            rs, cs = max(1, cell_data.row_span), max(1, cell_data.col_span)
            end_r, end_c = min(len(block.rows)-1, r_idx+rs-1), min(cols-1, c_idx+cs-1)
            if end_r != r_idx or end_c != c_idx:
                cell.merge(table.cell(end_r, end_c))
                for rr in range(r_idx, end_r+1):
                    for cc in range(c_idx, end_c+1): occupied.add((rr,cc))
            c_idx += cs
    if table.rows: set_repeat_table_header(table.rows[0])
    spacer = doc.add_paragraph(); format_paragraph(spacer)

def build_docx(pages: list[PageTranslation], output_path: Path, source_name: str):
    doc = Document()
    normal = doc.styles["Normal"]; normal.font.name = OUTPUT_FONT; normal.font.size = OUTPUT_FONT_SIZE
    normal._element.rPr.rFonts.set(qn("w:ascii"), OUTPUT_FONT)
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), OUTPUT_FONT)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), OUTPUT_FONT)
    normal._element.rPr.rFonts.set(qn("w:cs"), OUTPUT_FONT)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    normal.paragraph_format.line_spacing = 1
    for i, page in enumerate(pages):
        section = doc.sections[0] if i == 0 else doc.add_section(WD_SECTION.NEW_PAGE)
        configure_section(section, page)
        for block in page.blocks:
            if isinstance(block, TextBlock): add_text(doc, block)
            elif isinstance(block, TableBlock): add_table(doc, block)
        footer = section.footer.paragraphs[0]; footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        format_paragraph(footer)
        footer_run = footer.add_run(f"Terjemahan halaman {page.page_number} — sumber: {source_name}")
        format_run(footer_run)
    doc.save(output_path)
