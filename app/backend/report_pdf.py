"""Converts the markdown skepticism report into a downloadable, paginated PDF.

Uses PyMuPDF's Story API (already a project dependency) rather than adding a
heavier HTML-to-PDF stack like weasyprint, which needs system-level
Cairo/Pango libraries that are awkward to install on Windows.
"""

import io

import fitz
import markdown as markdown_lib

REPORT_CSS = """
body { font-family: Georgia, serif; font-size: 11px; line-height: 1.5; color: #1a202c; }
h1 { font-size: 20px; color: #1a365d; margin-bottom: 4px; }
h2 { font-size: 16px; color: #1a365d; border-bottom: 2px solid #2b6cb0; padding-bottom: 4px; margin-top: 22px; }
h3 { font-size: 13px; color: #2b6cb0; margin-top: 14px; }
table { width: 100%; border-collapse: collapse; margin: 10px 0; }
th { background-color: #2b6cb0; color: white; padding: 6px; text-align: left; }
td { padding: 6px; border-bottom: 1px solid #cbd5e0; }
tr:nth-child(even) td { background-color: #f7fafc; }
hr { border: none; border-top: 1px solid #cbd5e0; margin: 16px 0; }
"""


def markdown_to_pdf_bytes(markdown_text: str, title: str) -> bytes:
    """Render a markdown report into a multi-page A4 PDF, returned as bytes."""
    html_body = markdown_lib.markdown(markdown_text, extensions=["tables"])
    html = f"<h1>{title}</h1>\n{html_body}"

    story = fitz.Story(html=html, user_css=REPORT_CSS)
    buffer = io.BytesIO()
    writer = fitz.DocumentWriter(buffer)
    mediabox = fitz.paper_rect("a4")
    where = mediabox + (36, 36, -36, -36)

    more = True
    while more:
        device = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(device)
        writer.end_page()
    writer.close()

    return buffer.getvalue()
