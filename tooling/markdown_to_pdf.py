#!/usr/bin/env python3
"""
Convert BitShares PQC Build Specification markdown to PDF with styling
matching the original BitShares_PQC_Build_Specification.pdf
"""

import markdown
from weasyprint import HTML, CSS
from weasyprint.text.fonts import FontConfiguration
import tempfile
import os

def convert_md_to_pdf(md_path, pdf_path):
    # Read the markdown
    with open(md_path, 'r') as f:
        md_content = f.read()
    
    # Configure markdown extensions
    md = markdown.Markdown(extensions=[
        'tables',
        'fenced_code',
        'codehilite',
        'toc',
        'attr_list',
        'def_list',
        'footnotes',
        'md_in_html',
    ], extension_configs={
        'codehilite': {
            'css_class': 'highlight',
            'use_pygments': True,
            'noclasses': False,
        }
    })
    
    html_content = md.convert(md_content)
    
    # Get the TOC if generated
    toc_html = md.toc if hasattr(md, 'toc') else ''
    
    # Build complete HTML with styling
    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>BitShares PQC Build Specification Version 2.0</title>
    <style>
{get_css()}
    </style>
</head>
<body>
    <div class="title-page">
        <div class="title-content">
            <div class="title-label">B U I L D S P E C I F I C AT I O N &amp; R O L L O U T P L A N</div>
            <div class="title-main">BT S - P Q</div>
            <div class="title-sub">BitShares Post-Quantum Migration</div>
            <div class="title-desc">A hard-fork build program carrying bitshares-core, fc,<br>graphene, bitshares-js and python-bitshares from secp256k1<br>to CNSA 2.0-aligned ML-DSA-87 and ML-KEM-1024 —<br>specified as a reviewable series of feature branches and<br>commits for an agentic build system, on the NSA / NIST 2026–2035 schedule.</div>
            <div class="title-meta">
                <div>Target suite<span>ML-DSA-87 · ML-KEM-1024 · AES-256-GCM · SHA-384 · LMS</span></div>
                <div>Repositories<span>bitshares-core / fc / graphene / bitshares-js / python-bitshares</span></div>
                <div>Status<span>Revision 2.0 · December 2026</span></div>
            </div>
            <div class="title-footer">H A R D F O R K B T S - P Q - 1 · L E G A C Y S U N S E T 2 0 3 0 · D I S A L L O W E D 2 0 3 5</div>
        </div>
    </div>
    
    <div class="toc-page">
        <h1>Contents</h1>
        {toc_html}
    </div>
    
    <div class="content">
{html_content}
    </div>
</body>
</html>"""
    
    # Write to temp file and convert
    with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False) as f:
        f.write(full_html)
        html_file = f.name
    
    try:
        font_config = FontConfiguration()
        HTML(filename=html_file).write_pdf(
            pdf_path,
            font_config=font_config,
            stylesheets=[CSS(string=get_css(), font_config=font_config)]
        )
        print(f"PDF generated: {pdf_path}")
    finally:
        os.unlink(html_file)

def get_css():
    return """
@page {
    size: A4;
    margin: 2.5cm 2cm 2cm 2cm;
    @top-center {
        content: "BitShares Post-Quantum Migration - Build Specification BTS-PQ-1";
        font-family: "DejaVu Sans", sans-serif;
        font-size: 8pt;
        color: #666;
    }
    @bottom-center {
        content: "Revision 2.0 - December 2026  " counter(page);
        font-family: "DejaVu Sans", sans-serif;
        font-size: 8pt;
        color: #666;
    }
    @bottom-left {
        content: "BTS-PQ-1";
        font-family: "DejaVu Sans", sans-serif;
        font-size: 8pt;
        color: #666;
    }
    @bottom-right {
        content: "Revision 2.0 - December 2026";
        font-family: "DejaVu Sans", sans-serif;
        font-size: 8pt;
        color: #666;
    }
}

@page title-page {
    @top-center { content: none; }
    @bottom-center { content: none; }
    @bottom-left { content: none; }
    @bottom-right { content: none; }
}

@page toc-page {
    @top-center { content: none; }
}

.title-page {
    page: title-page;
    page-break-after: always;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    height: 100vh;
    min-height: 297mm;
    text-align: center;
    font-family: "DejaVu Sans", sans-serif;
    color: #1a1a2e;
}

.title-label {
    font-size: 10pt;
    letter-spacing: 2px;
    font-weight: 500;
    color: #444;
    margin-bottom: 8px;
    text-transform: uppercase;
}

.title-main {
    font-size: 48pt;
    font-weight: 700;
    letter-spacing: 4px;
    color: #1a1a2e;
    margin: 8px 0;
    line-height: 1.1;
}

.title-sub {
    font-size: 18pt;
    font-weight: 400;
    color: #333;
    margin: 12px 0 24px 0;
}

.title-desc {
    font-size: 11pt;
    line-height: 1.6;
    color: #555;
    margin: 16px 0 32px 0;
    max-width: 600px;
}

.title-meta {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin: 24px 0;
    font-size: 10pt;
    color: #555;
}

.title-meta div {
    display: flex;
    justify-content: center;
    gap: 16px;
}

.title-meta span {
    font-weight: 500;
    color: #333;
}

.title-footer {
    font-size: 9pt;
    letter-spacing: 3px;
    font-weight: 600;
    color: #888;
    margin-top: 32px;
    text-transform: uppercase;
}

.toc-page {
    page: toc-page;
    page-break-after: always;
    font-family: "DejaVu Sans", sans-serif;
}

.toc-page h1 {
    font-size: 18pt;
    font-weight: 600;
    color: #1a1a2e;
    border-bottom: 2px solid #1a1a2e;
    padding-bottom: 8px;
    margin-bottom: 24px;
}

.toc-page ul {
    list-style: none;
    padding-left: 0;
}

.toc-page li {
    margin: 6px 0;
    padding-left: 20px;
    position: relative;
}

.toc-page li::before {
    content: "";
    position: absolute;
    left: 0;
    top: 8px;
    width: 8px;
    height: 1px;
    background: #1a1a2e;
}

.toc-page a {
    color: #1a1a2e;
    text-decoration: none;
    font-size: 10.5pt;
}

.toc-page a:hover {
    text-decoration: underline;
}

.content {
    font-family: "DejaVu Sans", sans-serif;
    font-size: 10pt;
    line-height: 1.55;
    color: #1a1a2e;
}

.content h1 {
    font-size: 16pt;
    font-weight: 700;
    color: #1a1a2e;
    border-bottom: 2px solid #1a1a2e;
    padding-bottom: 6px;
    margin: 32px 0 16px 0;
    page-break-after: avoid;
}

.content h2 {
    font-size: 13pt;
    font-weight: 600;
    color: #1a1a2e;
    margin: 24px 0 12px 0;
    page-break-after: avoid;
}

.content h3 {
    font-size: 11pt;
    font-weight: 600;
    color: #2a2a4e;
    margin: 18px 0 10px 0;
    page-break-after: avoid;
}

.content h4 {
    font-size: 10pt;
    font-weight: 600;
    color: #333;
    margin: 14px 0 8px 0;
    page-break-after: avoid;
}

.content p {
    margin: 8px 0;
    text-align: justify;
    hyphens: auto;
}

.content ul, .content ol {
    margin: 8px 0;
    padding-left: 24px;
}

.content li {
    margin: 4px 0;
}

.content code {
    font-family: "DejaVu Sans Mono", monospace;
    font-size: 9pt;
    background: #f4f4f8;
    padding: 1px 4px;
    border-radius: 3px;
}

.content pre {
    font-family: "DejaVu Sans Mono", monospace;
    font-size: 8.5pt;
    background: #1e1e2e;
    color: #d4d4d4;
    padding: 12px;
    border-radius: 5px;
    overflow-x: auto;
    margin: 12px 0;
    page-break-inside: avoid;
}

.content pre code {
    background: none;
    padding: 0;
    color: inherit;
    font-size: inherit;
}

.content table {
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0;
    font-size: 9pt;
    page-break-inside: avoid;
}

.content th {
    background: #1a1a2e;
    color: white;
    font-weight: 600;
    padding: 8px 10px;
    text-align: left;
    border: 1px solid #333;
}

.content td {
    padding: 6px 10px;
    border: 1px solid #ddd;
    vertical-align: top;
}

.content tr:nth-child(even) td {
    background: #f9f9fc;
}

.content tr:hover td {
    background: #f0f0f8;
}

/* Special styling for the first column in tables */
.content td:first-child {
    font-weight: 500;
    font-family: "DejaVu Sans Mono", monospace;
    font-size: 8.5pt;
}

/* Code blocks in tables */
.content td code {
    font-size: 8.5pt;
    background: #f0f0f8;
    padding: 2px 5px;
}

/* Blockquotes */
.content blockquote {
    border-left: 3px solid #1a1a2e;
    padding-left: 16px;
    margin: 12px 0;
    color: #555;
    font-style: italic;
}

/* Horizontal rule */
.content hr {
    border: none;
    border-top: 1px solid #ddd;
    margin: 24px 0;
}

/* Page break hints */
.page-break {
    page-break-before: always;
}

.avoid-break {
    page-break-inside: avoid;
}

/* Title page table of contents style */
.toc-page .toc-level-1 { margin-left: 0; }
.toc-page .toc-level-2 { margin-left: 20px; }
.toc-page .toc-level-3 { margin-left: 40px; }

/* Appendix styling */
.content .appendix {
    border-top: 3px double #1a1a2e;
    padding-top: 24px;
    margin-top: 32px;
}

/* Small caps for headers */
.small-caps {
    font-variant: small-caps;
    letter-spacing: 1px;
}

/* Mono font for specific elements */
.mono { font-family: "DejaVu Sans Mono", monospace; }
"""

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3:
        print("Usage: python3 markdown_to_pdf.py <input.md> <output.pdf>")
        sys.exit(1)
    convert_md_to_pdf(sys.argv[1], sys.argv[2])