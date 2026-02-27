"""Cold email draft generator.

Creates personalized outreach emails based on the website audit results.
Short, casual tone — not salesy.
"""

import os


def _pick_top_issues(all_page_issues: list[list[dict]], count: int = 3) -> list[dict]:
    """Select the top N highest-severity issues across all pages."""
    severity_rank = {"high": 0, "medium": 1, "low": 2}
    flat = []
    for page_issues in all_page_issues:
        flat.extend(page_issues)
    flat.sort(key=lambda i: severity_rank.get(i.get("severity", "low"), 2))
    return flat[:count]


def _format_issue_bullet(issue: dict) -> str:
    """Format a single issue as a casual email bullet point."""
    note = issue.get("short_note", issue.get("description", "Design issue"))
    rec = issue.get("recommendation", "")
    # Keep it short and conversational
    if rec:
        return f"  - {note} — {rec.rstrip('.')}"
    return f"  - {note}"


SUBJECT_TEMPLATES = [
    "Quick look at {company}'s website",
    "Spotted a few things on {company}'s site",
    "{name} — quick website markup for {company}",
]

EMAIL_TEMPLATE = """Hey {name},

I took a quick look at {url} and spotted a few things that might be costing them leads:

{issue_bullets}

I put together a short visual markup (attached) showing exactly where these are and what I'd change.

Happy to walk through it on a 15-min call if it'd be useful — no pitch, just showing you what I found.

Best,
{sender_name}"""

EMAIL_TEMPLATE_NO_NAME = """Hey there,

I took a quick look at {url} and spotted a few things that might be costing the site leads:

{issue_bullets}

I put together a short visual markup (attached) showing exactly where these are and what I'd change.

Happy to walk through it on a 15-min call if it'd be useful — no pitch, just showing you what I found.

Best,
{sender_name}"""


def draft_email(
    name: str,
    company: str,
    url: str,
    all_page_issues: list[list[dict]],
    output_dir: str,
    sender_name: str = "[Your Name]",
) -> dict:
    """Generate a cold email draft and save it to disk.

    Args:
        name: Prospect's first name (can be empty).
        company: Company name.
        url: Website URL.
        all_page_issues: List of issue lists (one per page).
        output_dir: Where to save the draft files.
        sender_name: Name to sign off with.

    Returns:
        Dict with "subject", "body", "subject_path", "body_path".
    """
    top = _pick_top_issues(all_page_issues, count=3)
    bullets = "\n".join(_format_issue_bullet(i) for i in top)

    # Pick template
    if name and name.strip():
        body = EMAIL_TEMPLATE.format(
            name=name.split()[0],  # First name only
            url=url,
            issue_bullets=bullets,
            sender_name=sender_name,
        )
        subject = SUBJECT_TEMPLATES[0].format(name=name.split()[0], company=company)
    else:
        body = EMAIL_TEMPLATE_NO_NAME.format(
            url=url,
            issue_bullets=bullets,
            sender_name=sender_name,
        )
        subject = SUBJECT_TEMPLATES[1].format(company=company)

    # Save files
    os.makedirs(output_dir, exist_ok=True)

    subject_path = os.path.join(output_dir, "email_subject.txt")
    with open(subject_path, "w") as f:
        f.write(subject)

    body_path = os.path.join(output_dir, "email_draft.txt")
    with open(body_path, "w") as f:
        f.write(body)

    print(f"  Email draft saved: {body_path}")
    return {
        "subject": subject,
        "body": body,
        "subject_path": subject_path,
        "body_path": body_path,
    }


if __name__ == "__main__":
    # Quick test
    test_issues = [
        [
            {"id": 1, "short_note": "No clear CTA above the fold", "severity": "high",
             "recommendation": "Add a bold CTA button in the hero section"},
            {"id": 2, "short_note": "Missing social proof", "severity": "high",
             "recommendation": "Add client logos or testimonials above the fold"},
        ],
        [
            {"id": 1, "short_note": "Contact form buried at bottom", "severity": "medium",
             "recommendation": "Move contact form or add a sticky CTA"},
        ],
    ]
    os.makedirs("output/test", exist_ok=True)
    result = draft_email("John", "Acme Plumbing", "https://acmeplumbing.com", test_issues, "output/test")
    print(f"\nSubject: {result['subject']}")
    print(f"\n{result['body']}")
