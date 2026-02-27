"""Screenshot cropper and annotator.

Crops full-page screenshots to the relevant section around each issue,
producing large, readable images for the PDF. Optionally adds a subtle
highlight to draw the eye.
"""

import os

from PIL import Image, ImageDraw, ImageFilter


# Viewport height used for screenshots (matches config)
VIEWPORT_H = 800


def crop_issue_section(
    image_path: str,
    issue: dict,
    output_path: str,
    context_ratio: float = 0.8,
) -> str:
    """Crop a full-page screenshot to the section around an issue.

    Extracts roughly one viewport-height of content centered on the issue's
    y_pct coordinate, full width. Adds a subtle red border at the bottom
    to visually separate from the description below.

    Args:
        image_path: Path to the full-page screenshot.
        issue: Issue dict with at least x_pct and y_pct.
        output_path: Where to save the cropped image.
        context_ratio: How much of the viewport height to show (0.8 = 80%).

    Returns:
        The output_path.
    """
    img = Image.open(image_path)
    img_w, img_h = img.size

    # Issue center in pixels
    y_center = int(issue.get("y_pct", 50) / 100 * img_h)

    # Crop height = roughly one viewport worth of content
    # For a 1280-wide screenshot, viewport is 800px tall
    crop_h = int(img_w * (VIEWPORT_H / 1280) * context_ratio)
    # Minimum crop height
    crop_h = max(crop_h, 400)

    # Center the crop on the issue, clamp to image bounds
    y_top = y_center - crop_h // 2
    y_bottom = y_center + crop_h // 2

    if y_top < 0:
        y_top = 0
        y_bottom = min(crop_h, img_h)
    if y_bottom > img_h:
        y_bottom = img_h
        y_top = max(0, img_h - crop_h)

    cropped = img.crop((0, y_top, img_w, y_bottom))

    # Add a thin subtle shadow/line at the bottom edge for visual separation
    draw = ImageDraw.Draw(cropped)
    cw, ch = cropped.size
    for i in range(3):
        alpha = 80 - i * 25
        draw.line([(0, ch - 1 - i), (cw, ch - 1 - i)], fill=(200, 200, 200), width=1)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cropped.save(output_path, "PNG")
    return output_path


def select_top_issues(all_analyses: list[dict], count: int = 3) -> list[dict]:
    """Pick the top N issues across all pages by severity.

    Returns a list of dicts, each with the issue + source page info:
        {"issue": {...}, "page_name": str, "url": str, "screenshot_path": str}
    """
    severity_rank = {"high": 0, "medium": 1, "low": 2}
    candidates = []

    for analysis in all_analyses:
        page_name = analysis.get("page_name", "")
        url = analysis.get("url", "")
        screenshot_path = analysis.get("screenshot_path", "")
        for issue in analysis.get("issues", []):
            candidates.append({
                "issue": issue,
                "page_name": page_name,
                "url": url,
                "screenshot_path": screenshot_path,
            })

    # Sort by severity (high first), then by y_pct (above-fold issues first)
    candidates.sort(key=lambda c: (
        severity_rank.get(c["issue"].get("severity", "low"), 2),
        c["issue"].get("y_pct", 50),
    ))

    return candidates[:count]
