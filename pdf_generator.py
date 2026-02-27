"""ReportLab PDF generator.

Each body page = one large cropped screenshot filling the top ~65% of the page,
then a bold issue title + 2-3 line conversational description below.
Max 3 body pages (one per top issue). Cover + CTA bookends.
"""

import os
from datetime import date

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

PAGE_W, PAGE_H = letter
MARGIN = 0.5 * inch
USABLE_W = PAGE_W - 2 * MARGIN


def generate_pdf(
    company_name: str,
    company_slug: str,
    issue_pages: list[dict],
    output_dir: str,
) -> str:
    """Generate the website audit PDF.

    Args:
        company_name: Display name.
        company_slug: Filesystem-safe slug.
        issue_pages: List of dicts from the pipeline, each with:
            - cropped_path: str (path to cropped screenshot PNG)
            - short_note: str (bold title)
            - description: str (2-3 sentence explanation)
            - page_name: str (which page this is from)
        output_dir: Where to save.

    Returns:
        Path to the PDF.
    """
    pdf_path = os.path.join(output_dir, f"{company_slug}-website-audit.pdf")
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "Title", parent=styles["Title"],
        fontSize=30, spaceAfter=4,
        textColor=colors.Color(0.12, 0.12, 0.12),
    )
    company_style = ParagraphStyle(
        "Company", parent=styles["Title"],
        fontSize=20, textColor=colors.Color(0.35, 0.35, 0.35),
    )
    date_style = ParagraphStyle(
        "Date", parent=styles["Normal"],
        fontSize=12, textColor=colors.Color(0.5, 0.5, 0.5),
        spaceBefore=12,
    )
    # Issue title — big and bold
    issue_title_style = ParagraphStyle(
        "IssueTitle", parent=styles["Normal"],
        fontSize=16, leading=20,
        textColor=colors.Color(0.1, 0.1, 0.1),
        spaceBefore=10, spaceAfter=6,
    )
    # Issue description — conversational
    issue_desc_style = ParagraphStyle(
        "IssueDesc", parent=styles["Normal"],
        fontSize=13, leading=18,
        textColor=colors.Color(0.25, 0.25, 0.25),
        spaceAfter=4,
    )
    # Page label
    page_label_style = ParagraphStyle(
        "PageLabel", parent=styles["Normal"],
        fontSize=9, textColor=colors.Color(0.5, 0.5, 0.5),
        spaceBefore=0, spaceAfter=2,
    )
    cta_heading = ParagraphStyle(
        "CTAHead", parent=styles["Title"],
        fontSize=22, alignment=1,
        textColor=colors.Color(0.12, 0.12, 0.12),
    )
    cta_body = ParagraphStyle(
        "CTABody", parent=styles["Normal"],
        fontSize=14, alignment=1,
        textColor=colors.Color(0.3, 0.3, 0.3),
        spaceBefore=14,
    )

    elements = []

    # ---- Cover ----
    elements.append(Spacer(1, 2.5 * inch))
    elements.append(Paragraph("Website Audit", title_style))
    elements.append(Paragraph(company_name, company_style))
    elements.append(Paragraph(date.today().strftime("%B %d, %Y"), date_style))
    elements.append(PageBreak())

    # ---- Issue pages ----
    for item in issue_pages:
        cropped = item.get("cropped_path", "")
        title = item.get("short_note", "")
        desc = item.get("description", "")
        page_name = item.get("page_name", "").replace("_", " ").title()

        # Page label (small, gray — e.g. "Homepage")
        if page_name:
            elements.append(Paragraph(page_name, page_label_style))

        # Big cropped screenshot — fill the page width
        if cropped and os.path.exists(cropped):
            with PILImage.open(cropped) as pil_img:
                iw, ih = pil_img.size
            img_width = USABLE_W
            img_height = img_width * (ih / iw)
            # Leave room for title + description (~2.5 inches)
            max_img_h = PAGE_H - 2 * MARGIN - 2.5 * inch
            if img_height > max_img_h:
                img_height = max_img_h
                img_width = img_height * (iw / ih)
            elements.append(Image(cropped, width=img_width, height=img_height))

        # Bold title + description
        elements.append(Paragraph(f"<b>{title}</b> — {desc}", issue_title_style))

        elements.append(PageBreak())

    # ---- CTA ----
    elements.append(Spacer(1, 3 * inch))
    elements.append(Paragraph("Want me to walk through these?", cta_heading))
    elements.append(Paragraph(
        "Reply to this email and we can hop on a quick 15-minute call.",
        cta_body,
    ))

    doc.build(elements)
    print(f"  PDF saved: {pdf_path}")
    return pdf_path
