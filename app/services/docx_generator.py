import os
import re
import logging
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from datetime import datetime
from typing import List, Dict, Any

logger = logging.getLogger("fluid_agent")

# Colors
COLOR_PRIMARY_HEX = "1B365D"  # Deep Navy
COLOR_SECONDARY_HEX = "4A779D"  # Slate Blue
COLOR_TEXT_HEX = "333333"  # Charcoal
COLOR_LIGHT_BG_HEX = "F0F4F8"  # Very Light Blue-Gray

COLOR_PRIMARY = RGBColor(0x1B, 0x36, 0x5D)
COLOR_SECONDARY = RGBColor(0x4A, 0x77, 0x9D)
COLOR_TEXT = RGBColor(0x33, 0x33, 0x33)

def set_cell_background(cell, fill_hex):
    """
    Sets the background color of a table cell.
    """
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """
    Sets cell margins (padding) in twentieths of a point (dxa).
    """
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def add_inline_runs(paragraph, text):
    """
    Parses a string for simple markdown formatting (**bold** and *italic*) and adds runs.
    """
    # Regex to split text by **bold** and *italic*
    # Group 1: bold text, Group 2: italic text
    pattern = r"(\*\*.*?\*\*|\*.*?\*)"
    parts = re.split(pattern, text)
    
    for part in parts:
        if not part:
            continue
        run = paragraph.add_run()
        run.font.name = 'Calibri'
        
        if part.startswith("**") and part.endswith("**"):
            run.text = part[2:-2]
            run.bold = True
        elif part.startswith("*") and part.endswith("*"):
            run.text = part[1:-1]
            run.italic = True
        else:
            run.text = part

class DocxGenerator:
    @staticmethod
    def create_document(
        user_request: str,
        doc_type: str,
        assumptions: List[str],
        tasks: List[Dict[str, Any]],
        output_dir: str
    ) -> str:
        """
        Creates a beautifully styled .docx document from the generated sections and metadata.
        Returns the path to the created file.
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Create unique filename
        safe_title = re.sub(r'[^a-zA-Z0-9_\-]', '_', doc_type.lower())
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{safe_title}_{timestamp}.docx"
        file_path = os.path.join(output_dir, filename)
        
        doc = Document()
        
        # 1. Page Setup (1 inch margins)
        for section in doc.sections:
            section.top_margin = Inches(1.0)
            section.bottom_margin = Inches(1.0)
            section.left_margin = Inches(1.0)
            section.right_margin = Inches(1.0)
            
        # 2. TITLE PAGE
        DocxGenerator._build_title_page(doc, doc_type, user_request)
        doc.add_page_break()
        
        # 3. METADATA & TASK PLAN TABLE SECTION
        DocxGenerator._build_metadata_section(doc, assumptions, tasks)
        doc.add_page_break()
        
        # 4. CONTENT SECTIONS
        for task in tasks:
            title = task.get("title", "Untitled Section")
            result = task.get("result", "")
            
            # Section Heading
            h = doc.add_heading(level=1)
            h_run = h.add_run(title)
            h_run.font.name = 'Calibri'
            h_run.font.size = Pt(18)
            h_run.font.bold = True
            h_run.font.color.rgb = COLOR_PRIMARY
            h.paragraph_format.space_before = Pt(18)
            h.paragraph_format.space_after = Pt(8)
            h.paragraph_format.keep_with_next = True
            
            # Parse Markdown Content
            DocxGenerator._parse_markdown_to_docx(doc, result)
            
        doc.save(file_path)
        logger.info(f"DocxGenerator: Document successfully written to {file_path}")
        return filename

    @staticmethod
    def _build_title_page(doc: Any, doc_type: str, user_request: str):
        # Spacing to push title down
        for _ in range(3):
            doc.add_paragraph()
            
        # Document Type (e.g. "BUSINESS PROPOSAL")
        p_type = doc.add_paragraph()
        p_type.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_type = p_type.add_run(doc_type.upper())
        run_type.font.name = 'Calibri'
        run_type.font.size = Pt(12)
        run_type.font.bold = True
        run_type.font.color.rgb = COLOR_SECONDARY
        p_type.paragraph_format.space_after = Pt(12)
        
        # Document Title (from original request context)
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        run_title = p_title.add_run(user_request)
        run_title.font.name = 'Calibri'
        run_title.font.size = Pt(26)
        run_title.font.bold = True
        run_title.font.color.rgb = COLOR_PRIMARY
        p_title.paragraph_format.space_after = Pt(6)
        
        # Subtitle
        p_sub = doc.add_paragraph()
        p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_sub = p_sub.add_run("Generated Autonomously by Fluid AI Agent")
        run_sub.font.name = 'Calibri'
        run_sub.font.size = Pt(12)
        run_sub.font.italic = True
        run_sub.font.color.rgb = COLOR_TEXT
        
        # Push metadata block to bottom
        for _ in range(12):
            doc.add_paragraph()
            
        # Metadata Block
        p_meta = doc.add_paragraph()
        p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        run_meta = p_meta.add_run(
            f"Prepared on: {datetime.now().strftime('%B %d, %Y')}\n"
            f"Author: Fluid AI Agent (LLM: Gemini)\n"
            f"Status: Professional Draft"
        )
        run_meta.font.name = 'Calibri'
        run_meta.font.size = Pt(10)
        run_meta.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
        p_meta.paragraph_format.space_before = Pt(24)

    @staticmethod
    def _build_metadata_section(doc: Any, assumptions: List[str], tasks: List[Dict[str, Any]]):
        # Section Heading
        h = doc.add_heading(level=1)
        h_run = h.add_run("Executive Overview & Execution Plan")
        h_run.font.name = 'Calibri'
        h_run.font.size = Pt(18)
        h_run.font.bold = True
        h_run.font.color.rgb = COLOR_PRIMARY
        h.paragraph_format.space_after = Pt(12)
        
        # Assumptions Block (if any)
        if assumptions:
            p_assump_title = doc.add_paragraph()
            run_at = p_assump_title.add_run("Key Planning Assumptions")
            run_at.font.name = 'Calibri'
            run_at.font.size = Pt(12)
            run_at.font.bold = True
            run_at.font.color.rgb = COLOR_SECONDARY
            p_assump_title.paragraph_format.space_after = Pt(4)
            p_assump_title.paragraph_format.keep_with_next = True
            
            for a in assumptions:
                p = doc.add_paragraph(style='List Bullet')
                p.paragraph_format.space_after = Pt(4)
                add_inline_runs(p, a)
                
            doc.add_paragraph()  # spacing
            
        # Agent Tasks Table
        p_tbl_title = doc.add_paragraph()
        run_tt = p_tbl_title.add_run("Agent Autonomous Task Checklist")
        run_tt.font.name = 'Calibri'
        run_tt.font.size = Pt(12)
        run_tt.font.bold = True
        run_tt.font.color.rgb = COLOR_SECONDARY
        p_tbl_title.paragraph_format.space_after = Pt(6)
        p_tbl_title.paragraph_format.keep_with_next = True
        
        # Create Table
        table = doc.add_table(rows=1, cols=3)
        table.style = 'Light Shading Accent 1'
        
        # Header Row
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = 'Task ID'
        hdr_cells[1].text = 'Planned Section / Title'
        hdr_cells[2].text = 'Execution Status'
        
        for cell in hdr_cells:
            set_cell_background(cell, COLOR_PRIMARY_HEX)
            set_cell_margins(cell, top=120, bottom=120)
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                    run.font.name = 'Calibri'
                    
        # Populate Table Rows
        for task in tasks:
            row_cells = table.add_row().cells
            row_cells[0].text = f"Task {task.get('id')}"
            row_cells[1].text = task.get('title', '')
            row_cells[2].text = task.get('status', 'completed').capitalize()
            
            # Apply padding & set text font size
            for i, cell in enumerate(row_cells):
                set_cell_margins(cell, top=100, bottom=100)
                # Alternating row background for professional look
                if int(task.get('id', 0)) % 2 == 0:
                    set_cell_background(cell, COLOR_LIGHT_BG_HEX)
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(10)
                        run.font.name = 'Calibri'
                        run.font.color.rgb = COLOR_TEXT

    @staticmethod
    def _parse_markdown_to_docx(doc: Any, md_content: str):
        """
        Parses limited markdown sections (Headings, Bullets, Tables, Paragraphs)
        and adds them to the docx object.
        """
        lines = md_content.split('\n')
        in_table = False
        table_rows = []
        
        for line in lines:
            line_stripped = line.strip()
            
            # Table processing
            if in_table:
                # If we hit an empty line or line that doesn't look like table, compile table
                if not line_stripped.startswith('|'):
                    DocxGenerator._render_markdown_table(doc, table_rows)
                    in_table = False
                    table_rows = []
                    # Process current non-table line
                else:
                    table_rows.append(line_stripped)
                    continue
                    
            if line_stripped.startswith('|'):
                in_table = True
                table_rows.append(line_stripped)
                continue
                
            # Headings
            if line_stripped.startswith('#### '):
                h = doc.add_heading(level=4)
                h_run = h.add_run(line_stripped[5:])
                h_run.font.name = 'Calibri'
                h_run.font.size = Pt(11)
                h_run.font.bold = True
                h_run.font.color.rgb = COLOR_TEXT
                h.paragraph_format.space_before = Pt(8)
                h.paragraph_format.space_after = Pt(2)
                h.paragraph_format.keep_with_next = True
            elif line_stripped.startswith('### '):
                h = doc.add_heading(level=3)
                h_run = h.add_run(line_stripped[4:])
                h_run.font.name = 'Calibri'
                h_run.font.size = Pt(12)
                h_run.font.bold = True
                h_run.font.color.rgb = COLOR_SECONDARY
                h.paragraph_format.space_before = Pt(10)
                h.paragraph_format.space_after = Pt(4)
                h.paragraph_format.keep_with_next = True
            elif line_stripped.startswith('## '):
                h = doc.add_heading(level=2)
                h_run = h.add_run(line_stripped[3:])
                h_run.font.name = 'Calibri'
                h_run.font.size = Pt(14)
                h_run.font.bold = True
                h_run.font.color.rgb = COLOR_SECONDARY
                h.paragraph_format.space_before = Pt(12)
                h.paragraph_format.space_after = Pt(6)
                h.paragraph_format.keep_with_next = True
            elif line_stripped.startswith('# '):
                h = doc.add_heading(level=2) # Map sub heading in markdown to H2 to not conflict with section headers
                h_run = h.add_run(line_stripped[2:])
                h_run.font.name = 'Calibri'
                h_run.font.size = Pt(14)
                h_run.font.bold = True
                h_run.font.color.rgb = COLOR_PRIMARY
                h.paragraph_format.space_before = Pt(12)
                h.paragraph_format.space_after = Pt(6)
                h.paragraph_format.keep_with_next = True
                
            # Bullet Lists
            elif line_stripped.startswith('- ') or line_stripped.startswith('* '):
                p = doc.add_paragraph(style='List Bullet')
                p.paragraph_format.space_after = Pt(4)
                p_text = line_stripped[2:]
                add_inline_runs(p, p_text)
                
            # Numbered Lists
            elif re.match(r'^\d+\.\s', line_stripped):
                match = re.match(r'^(\d+)\.\s(.*)', line_stripped)
                if match:
                    p = doc.add_paragraph(style='List Number')
                    p.paragraph_format.space_after = Pt(4)
                    p_text = match.group(2)
                    add_inline_runs(p, p_text)
                
            # Normal Paragraphs
            elif line_stripped:
                p = doc.add_paragraph()
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.space_after = Pt(6)
                add_inline_runs(p, line_stripped)
                
        # If text ends while in a table
        if in_table and table_rows:
            DocxGenerator._render_markdown_table(doc, table_rows)

    @staticmethod
    def _render_markdown_table(doc: Any, rows_lines: List[str]):
        """
        Renders list of markdown table lines into a docx Table.
        """
        parsed_rows = []
        for line in rows_lines:
            # Split by | and filter out empty first/last elements
            cells = [c.strip() for c in line.split('|')]
            if len(cells) >= 2:
                # Remove first and last empty elements if they were created by outer pipes
                if cells[0] == "":
                    cells.pop(0)
                if cells and cells[-1] == "":
                    cells.pop()
                parsed_rows.append(cells)
                
        if not parsed_rows:
            return
            
        # Check if row 1 is separator (e.g. |---|---|)
        if len(parsed_rows) > 1 and all(re.match(r'^:?-+:?$', c) for c in parsed_rows[1]):
            parsed_rows.pop(1) # remove separator
            
        num_rows = len(parsed_rows)
        num_cols = max(len(r) for r in parsed_rows)
        
        if num_rows == 0 or num_cols == 0:
            return
            
        table = doc.add_table(rows=num_rows, cols=num_cols)
        table.style = 'Light Shading Accent 1'
        
        for r_idx, row_data in enumerate(parsed_rows):
            row = table.rows[r_idx]
            is_header = (r_idx == 0)
            
            for c_idx in range(num_cols):
                # Handle cell bounds safely
                cell_text = row_data[c_idx] if c_idx < len(row_data) else ""
                cell = row.cells[c_idx]
                
                # Format cell padding and background
                set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
                if is_header:
                    set_cell_background(cell, COLOR_SECONDARY_HEX)
                else:
                    if r_idx % 2 == 0:
                        set_cell_background(cell, COLOR_LIGHT_BG_HEX)
                        
                # Add text to cell
                cell.paragraphs[0].text = "" # Clear default paragraph text
                p = cell.paragraphs[0]
                add_inline_runs(p, cell_text)
                
                # Format fonts
                for run in p.runs:
                    run.font.name = 'Calibri'
                    run.font.size = Pt(9.5)
                    if is_header:
                        run.font.bold = True
                        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                    else:
                        run.font.color.rgb = COLOR_TEXT
                        
        # Add spacing after table
        doc.add_paragraph().paragraph_format.space_before = Pt(8)
