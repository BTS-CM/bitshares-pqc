#!/usr/bin/env python3
"""
Convert BitShares PQC Build Specification markdown to PDF using fpdf2
with styling matching the original BitShares_PQC_Build_Specification.pdf
"""

import markdown2
from fpdf import FPDF
import re
import html

class SpecPDF(FPDF):
    def __init__(self):
        super().__init__('P', 'mm', 'A4')
        self.set_auto_page_break(auto=True, margin=20)
        # Use built-in Helvetica fonts (no external files needed)
        # For Unicode support, add DejaVu from matplotlib cache
        font_dir = '/home/oracle/.cache/uv/archive-v0/S0ejtQexguwSXMlv/matplotlib/mpl-data/fonts/ttf/'
        self.add_font('DejaVu', '', font_dir + 'DejaVuSans.ttf')
        self.add_font('DejaVu', 'B', font_dir + 'DejaVuSans-Bold.ttf')
        self.add_font('DejaVu', 'I', font_dir + 'DejaVuSans-Oblique.ttf')
        self.add_font('DejaVu', 'BI', font_dir + 'DejaVuSans-BoldOblique.ttf')
        self.add_font('DejaVuMono', '', font_dir + 'DejaVuSansMono.ttf')
        self.add_font('DejaVuMono', 'B', font_dir + 'DejaVuSansMono-Bold.ttf')
        
        self.page_count = 0
        self.in_title_page = False
        self.in_toc = False
        
    def header(self):
        if self.in_title_page or self.in_toc:
            return
        self.set_font('DejaVu', '', 7)
        self.set_text_color(100, 100, 100)
        self.cell(0, 5, 'BitShares Post-Quantum Migration - Build Specification BTS-PQ-1', 0, 0, 'C')
        self.ln(8)
    
    def footer(self):
        if self.in_title_page or self.in_toc:
            return
        self.set_y(-15)
        self.set_font('DejaVu', '', 7)
        self.set_text_color(100, 100, 100)
        self.cell(0, 5, f'BTS-PQ-1', 0, 0, 'L')
        self.cell(0, 5, f'Revision 2.0 - December 2026  {self.page_no()}', 0, 0, 'R')
    
    def title_page(self):
        self.in_title_page = True
        self.add_page()
        
        # Center everything
        self.set_y(40)
        
        # Title label
        self.set_font('DejaVu', '', 9)
        self.set_text_color(68, 68, 68)
        self.cell(0, 6, 'B U I L D  S P E C I F I C A T I O N  &  R O L L O U T  P L A N', 0, 1, 'C')
        self.ln(4)
        
        # Main title
        self.set_font('DejaVu', 'B', 36)
        self.set_text_color(26, 26, 46)
        self.cell(0, 18, 'B T S - P Q', 0, 1, 'C')
        self.ln(2)
        
        # Subtitle
        self.set_font('DejaVu', '', 14)
        self.set_text_color(51, 51, 51)
        self.cell(0, 8, 'BitShares Post-Quantum Migration', 0, 1, 'C')
        self.ln(8)
        
        # Description
        self.set_font('DejaVu', '', 9)
        self.set_text_color(85, 85, 85)
        desc_lines = [
            'A hard-fork build program carrying bitshares-core, fc,',
            'graphene, bitshares-js and python-bitshares from secp256k1',
            'to CNSA 2.0-aligned ML-DSA-87 and ML-KEM-1024 --',
            'specified as a reviewable series of feature branches and',
            'commits for an agentic build system, on the NSA / NIST 2026-2035 schedule.'
        ]
        for line in desc_lines:
            self.cell(0, 5, line, 0, 1, 'C')
        self.ln(12)
        
        # Meta info
        self.set_font('DejaVu', '', 8)
        self.set_text_color(85, 85, 85)
        meta = [
            ('Target suite', 'ML-DSA-87 \u00b7 ML-KEM-1024 \u00b7 AES-256-GCM \u00b7 SHA-384 \u00b7 LMS'),
            ('Repositories', 'bitshares-core / fc / graphene / bitshares-js / python-bitshares'),
            ('Status', 'Revision 2.0 \u00b7 December 2026'),
        ]
        for label, value in meta:
            self.set_font('DejaVu', '', 8)
            self.cell(45, 5, label, 0, 0, 'R')
            self.set_font('DejaVu', 'B', 8)
            self.set_text_color(51, 51, 51)
            self.cell(0, 5, '  ' + value, 0, 1, 'L')
        self.ln(16)
        
        # Footer
        self.set_font('DejaVu', 'B', 8)
        self.set_text_color(136, 136, 136)
        self.cell(0, 6, 'H A R D F O R K  B T S - P Q - 1  \u00b7  L E G A C Y  S U N S E T  2 0 3 0  \u00b7  D I S A L L O W E D  2 0 3 5', 0, 1, 'C')
        
        self.in_title_page = False
    
    def toc_page(self, toc_entries):
        self.in_toc = True
        self.add_page()
        
        self.set_font('DejaVu', 'B', 14)
        self.set_text_color(26, 26, 46)
        self.cell(0, 10, 'Contents', 0, 1, 'L')
        self.set_draw_color(26, 26, 46)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(8)
        
        self.set_font('DejaVu', '', 9)
        self.set_text_color(26, 26, 46)
        
        for level, title, page in toc_entries:
            indent = level * 8
            x = 15 + indent
            self.set_x(x)
            # Dot leader
            dots = '.' * max(3, 60 - len(title) - indent // 2)
            self.cell(0, 6, f'  {title}  {dots}  {page}', 0, 1, 'L')
        
        self.in_toc = False
    
    def write_html_content(self, html):
        """Parse HTML and write to PDF"""
        # Simple HTML to PDF conversion
        # This is a basic implementation - for production use a proper HTML renderer
        
        # Split by block elements
        blocks = re.split(r'(<h[1-4]>.*?</h[1-4]>|<p>.*?</p>|<pre>.*?</pre>|<table>.*?</table>|<ul>.*?</ul>|<ol>.*?</ol>|<blockquote>.*?</blockquote>|<hr>)', html, flags=re.DOTALL)
        
        for block in blocks:
            if not block.strip():
                continue
            self.process_block(block.strip())
    
    def process_block(self, block):
        # Headers
        if block.startswith('<h1>'):
            text = self.strip_tags(block)
            self.set_font('DejaVu', 'B', 12)
            self.set_text_color(26, 26, 46)
            self.set_draw_color(26, 26, 46)
            self.set_line_width(0.5)
            y = self.get_y()
            self.cell(0, 8, text, 0, 1, 'L')
            self.line(10, self.get_y(), 200, self.get_y())
            self.ln(4)
        elif block.startswith('<h2>'):
            text = self.strip_tags(block)
            self.set_font('DejaVu', 'B', 11)
            self.set_text_color(26, 26, 46)
            self.cell(0, 7, text, 0, 1, 'L')
            self.ln(3)
        elif block.startswith('<h3>'):
            text = self.strip_tags(block)
            self.set_font('DejaVu', 'B', 10)
            self.set_text_color(42, 42, 78)
            self.cell(0, 6, text, 0, 1, 'L')
            self.ln(2)
        elif block.startswith('<h4>'):
            text = self.strip_tags(block)
            self.set_font('DejaVu', 'B', 9)
            self.set_text_color(51, 51, 51)
            self.cell(0, 5, text, 0, 1, 'L')
            self.ln(2)
        elif block.startswith('<p>'):
            text = self.strip_tags(block)
            self.set_font('DejaVu', '', 8.5)
            self.set_text_color(26, 26, 46)
            self.multi_cell(0, 4.5, text, 0, 'J')
            self.ln(2)
        elif block.startswith('<pre>'):
            code = self.strip_tags(block)
            self.set_font('DejaVuMono', '', 7)
            self.set_fill_color(30, 30, 46)
            self.set_text_color(212, 212, 212)
            # Split into lines
            lines = code.split('\n')
            for line in lines:
                if line.strip() == '' and len(lines) > 1:
                    self.ln(3.5)
                    continue
                self.set_x(15)
                self.cell(180, 3.5, line, 0, 1, 'L', fill=True)
            self.set_text_color(26, 26, 46)
            self.ln(4)
        elif block.startswith('<ul>') or block.startswith('<ol>'):
            items = re.findall(r'<li>(.*?)</li>', block, re.DOTALL)
            for i, item in enumerate(items):
                self.set_font('DejaVu', '', 8.5)
                self.set_text_color(26, 26, 46)
                bullet = '\u2022' if block.startswith('<ul>') else f'{i+1}.'
                self.set_x(18)
                self.cell(5, 4.5, bullet, 0, 0)
                self.multi_cell(0, 4.5, self.strip_tags(item), 0, 'L')
                self.ln(1)
            self.ln(2)
        elif block.startswith('<table>'):
            self.process_table(block)
        elif block.startswith('<blockquote>'):
            text = self.strip_tags(block)
            self.set_font('DejaVu', 'I', 8.5)
            self.set_text_color(85, 85, 85)
            self.set_x(18)
            self.multi_cell(170, 4.5, text, 0, 'L')
            self.ln(4)
        elif block.startswith('<hr>'):
            self.set_draw_color(200, 200, 200)
            self.line(10, self.get_y()+2, 200, self.get_y()+2)
            self.ln(6)
        else:
            # Inline content
            self.write_inline(block)
    
    def process_table(self, table_html):
        # Extract rows
        rows = re.findall(r'<tr>(.*?)</tr>', table_html, re.DOTALL)
        if not rows:
            return
        
        # Parse cells for each row
        table_data = []
        for row in rows:
            cells = re.findall(r'<t[dh]>(.*?)</t[dh]>', row, re.DOTALL)
            table_data.append([self.strip_tags(c).strip() for c in cells])
        
        if not table_data:
            return
        
        # Calculate column widths
        num_cols = max(len(row) for row in table_data)
        col_width = 180 / num_cols
        
        self.set_font('DejaVu', '', 7.5)
        
        for row_idx, row in enumerate(table_data):
            # Check if we need a page break
            if self.get_y() > 260:
                self.add_page()
            
            if row_idx == 0:
                # Header row
                self.set_font('DejaVu', 'B', 7.5)
                self.set_fill_color(26, 26, 46)
                self.set_text_color(255, 255, 255)
                self.set_draw_color(51, 51, 51)
            else:
                self.set_font('DejaVu', '', 7.5)
                self.set_text_color(26, 26, 46)
                if row_idx % 2 == 0:
                    self.set_fill_color(249, 249, 252)
                else:
                    self.set_fill_color(255, 255, 255)
                self.set_draw_color(221, 221, 221)
            
            x_start = self.get_x()
            y_start = self.get_y()
            max_h = 5
            
            # Calculate row height
            for col_idx, cell in enumerate(row):
                if col_idx >= num_cols:
                    break
                self.set_x(x_start + col_idx * col_width)
                # Estimate lines needed
                lines = self.multi_cell(col_width, 3.5, cell, 0, 'L', split_only=True)
                h = len(lines) * 3.5
                max_h = max(max_h, h)
            
            # Draw cells
            for col_idx, cell in enumerate(row):
                if col_idx >= num_cols:
                    break
                self.set_xy(x_start + col_idx * col_width, y_start)
                self.cell(col_width, max_h, '', 1, 0, 'L', fill=True)
                self.set_xy(x_start + col_idx * col_width + 1, y_start + 1)
                self.multi_cell(col_width - 2, 3.5, cell, 0, 'L')
            
            self.set_y(y_start + max_h)
        
        self.set_text_color(26, 26, 46)
        self.ln(4)
    
    def write_inline(self, text):
        # Handle inline formatting
        text = self.strip_tags(text)
        if text.strip():
            self.set_font('DejaVu', '', 8.5)
            self.set_text_color(26, 26, 46)
            self.multi_cell(0, 4.5, text, 0, 'J')
            self.ln(2)
    
    def strip_tags(self, html):
        # Remove HTML tags but keep content
        # Handle code tags
        html = re.sub(r'<code>(.*?)</code>', r'\1', html, flags=re.DOTALL)
        # Handle bold
        html = re.sub(r'<strong>(.*?)</strong>', r'\1', html, flags=re.DOTALL)
        html = re.sub(r'<b>(.*?)</b>', r'\1', html, flags=re.DOTALL)
        # Handle italic
        html = re.sub(r'<em>(.*?)</em>', r'\1', html, flags=re.DOTALL)
        html = re.sub(r'<i>(.*?)</i>', r'\1', html, flags=re.DOTALL)
        # Remove all other tags
        html = re.sub(r'<[^>]+>', '', html)
        # Decode HTML entities
        html = html.unescape(html) if hasattr(html, 'unescape') else html
        html = html.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&#39;', "'")
        return html.strip()


def convert_md_to_pdf(md_path, pdf_path):
    # Read markdown
    with open(md_path, 'r') as f:
        md_content = f.read()
    
    # Convert to HTML with extensions
    html = markdown2.markdown(md_content, extras=[
        'tables', 'fenced-code-blocks', 'header-ids', 'toc', 'cuddled-lists',
        'metadata', 'wiki-tables', 'break-on-newline'
    ])
    
    # Extract TOC
    toc_entries = []
    # Find headers for TOC
    for match in re.finditer(r'<h([1-3]) id="([^"]+)">(.*?)</h\1>', html):
        level = int(match.group(1))
        title = re.sub(r'<[^>]+>', '', match.group(3))
        toc_entries.append((level, title, 0))  # Page numbers will be approximate
    
    pdf = SpecPDF()
    pdf.title_page()
    pdf.toc_page(toc_entries)
    
    # Write content
    pdf.write_html_content(html)
    
    pdf.output(pdf_path)
    print(f"PDF generated: {pdf_path}")
    print(f"Pages: {pdf.pages_count}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3:
        print("Usage: python3 md_to_pdf_fpdf.py <input.md> <output.pdf>")
        sys.exit(1)
    convert_md_to_pdf(sys.argv[1], sys.argv[2])