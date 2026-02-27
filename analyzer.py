"""AI Vision analyzer for website screenshots.

Sends each screenshot to OpenAI GPT-5 (or Claude) and returns structured
design/UX/conversion issues with approximate coordinates.
"""

import base64
import json
import os
import re

import config

ANALYSIS_PROMPT = """You are an expert web designer and UX consultant performing a website audit.

Analyze this screenshot and identify design, UX, and conversion issues.

Look for:
- Weak or missing CTAs (calls to action)
- No social proof above the fold (testimonials, logos, reviews)
- Poor visual hierarchy — unclear what the user should do first
- Buried contact info — hard to find phone/email/form
- Slow-loading hero indicators (huge images, no lazy loading hints)
- Mobile layout concerns visible in desktop (elements that would break)
- Color/contrast accessibility issues
- Missing trust signals (SSL badge, guarantees, certifications)
- Generic stock photos instead of real business photos
- Walls of text with no visual breaks
- Outdated design patterns (sliders, auto-play video, cluttered footer)

For EACH issue found, return a JSON object with:
- "id": sequential number starting at 1
- "x_pct": horizontal position as percentage of image width (0-100) where the issue is located
- "y_pct": vertical position as percentage of image height (0-100) where the issue is located
- "type": category (e.g. "weak_cta", "no_social_proof", "poor_hierarchy", "buried_contact", "contrast", "trust_signals", "outdated_design", "wall_of_text")
- "severity": "high", "medium", or "low"
- "short_note": very brief label for the annotation (5-8 words max, e.g. "No clear call-to-action above fold")
- "description": 1-2 sentence explanation of the issue and what to fix
- "recommendation": specific actionable fix (1 sentence)

Return EXACTLY 3 issues per screenshot — the 3 highest-impact, most persuasive issues that would make a business owner want to hire a web designer. Focus on things that are clearly costing them leads or money.

IMPORTANT: Return ONLY valid JSON — an array of exactly 3 objects. No markdown, no code fences, no explanation outside the JSON.
"""


def _encode_image(image_path: str) -> str:
    """Read an image file and return its base64 encoding."""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def _parse_issues_json(raw: str) -> list[dict]:
    """Robustly extract a JSON array from the model's response text."""
    if not raw:
        raise ValueError("Empty response from model")

    # Try direct parse first
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # Strip markdown code fences: ```json ... ``` or ``` ... ```
    fenced = re.search(r"```(?:json)?\s*\n?(.*?)```", raw, re.DOTALL)
    if fenced:
        try:
            return json.loads(fenced.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Find the first [ ... ] block in the text
    bracket = re.search(r"\[.*\]", raw, re.DOTALL)
    if bracket:
        try:
            return json.loads(bracket.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not parse JSON from model response: {raw[:200]}...")


def _analyze_with_openai(image_path: str) -> list[dict]:
    """Send screenshot to OpenAI GPT-5 vision and parse structured response."""
    from openai import OpenAI

    client = OpenAI(api_key=config.OPENAI_API_KEY)
    b64 = _encode_image(image_path)

    response = client.chat.completions.create(
        model=config.AI_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": ANALYSIS_PROMPT},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{b64}", "detail": "high"},
                    },
                ],
            }
        ],
        max_completion_tokens=16000,
    )

    msg = response.choices[0].message
    raw = msg.content or ""
    raw = raw.strip()
    if not raw:
        # Check for refusal or other fields
        refusal = getattr(msg, "refusal", None)
        if refusal:
            raise ValueError(f"Model refused: {refusal}")
        raise ValueError(f"Empty response. Finish reason: {response.choices[0].finish_reason}")
    return _parse_issues_json(raw)


def _analyze_with_anthropic(image_path: str) -> list[dict]:
    """Send screenshot to Claude vision and parse structured response."""
    import anthropic

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    b64 = _encode_image(image_path)

    # Detect media type
    ext = os.path.splitext(image_path)[1].lower()
    media_type = "image/png" if ext == ".png" else "image/jpeg"

    response = client.messages.create(
        model=config.AI_MODEL,
        max_tokens=2000,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "base64", "media_type": media_type, "data": b64},
                    },
                    {"type": "text", "text": ANALYSIS_PROMPT},
                ],
            }
        ],
    )

    raw = response.content[0].text or ""
    raw = raw.strip()
    return _parse_issues_json(raw)


def analyze_screenshot(image_path: str) -> list[dict]:
    """Analyze a screenshot using the configured AI provider.

    Returns a list of issue dicts with coordinates and descriptions.
    """
    print(f"  Analyzing: {os.path.basename(image_path)} with {config.AI_PROVIDER}/{config.AI_MODEL}")

    if config.AI_PROVIDER == "anthropic":
        issues = _analyze_with_anthropic(image_path)
    else:
        issues = _analyze_with_openai(image_path)

    print(f"    Found {len(issues)} issues")
    return issues


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python analyzer.py <screenshot.png>")
        sys.exit(1)

    issues = analyze_screenshot(sys.argv[1])
    print(json.dumps(issues, indent=2))
