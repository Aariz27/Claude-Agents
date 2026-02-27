"""Cold Email Outreach System — Main Orchestrator.

CLI entry point that runs the full pipeline:
  1. Screenshot the prospect's website (3 pages)
  2. Analyze each screenshot for design/UX issues
  3. Annotate screenshots with hand-drawn-style markups
  4. Generate a professional PDF audit report
  5. Draft a personalized cold email

Usage:
  Single prospect:
    python main.py --url https://acmeplumbing.com --name "John Smith" --company "Acme Plumbing"

  Batch from CSV:
    python main.py --csv prospects.csv

  Optional:
    --email john@example.com   (saved in output for reference)
    --sender "Your Name"       (sign-off name in emails)
"""

import argparse
import asyncio
import csv
import json
import os
import re
import sys
import time

import config
from screenshotter import screenshot_site
from analyzer import analyze_screenshot
from annotator import crop_issue_section, select_top_issues
from pdf_generator import generate_pdf
from email_drafter import draft_email


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def run_pipeline(
    url: str,
    name: str = "",
    email: str = "",
    company: str = "",
    sender_name: str = "[Your Name]",
) -> dict:
    """Run the full audit pipeline for one prospect.

    Returns a dict with all output paths and summary info.
    """
    # Derive company name from URL if not provided
    if not company:
        from urllib.parse import urlparse
        company = urlparse(url if url.startswith("http") else f"https://{url}").netloc
        company = company.replace("www.", "").split(".")[0].title()

    company_slug = slugify(company)
    out_dir = os.path.join(config.OUTPUT_DIR, company_slug)
    os.makedirs(out_dir, exist_ok=True)

    print(f"\n{'='*60}")
    print(f"  Processing: {company} ({url})")
    print(f"{'='*60}")

    start = time.time()

    # Step 1: Screenshots
    print("\n[1/5] Taking screenshots...")
    screenshots = asyncio.run(screenshot_site(url, company_slug))

    if not screenshots:
        print("  ERROR: Could not capture any screenshots. Skipping.")
        return {"company": company, "error": "no_screenshots"}

    # Step 2: Analyze each screenshot
    print("\n[2/5] Analyzing screenshots for issues...")
    all_analyses = []
    for shot in screenshots:
        try:
            issues = analyze_screenshot(shot["path"])
            all_analyses.append({"page_name": shot["page_name"], "url": shot["url"], "issues": issues})
        except Exception as e:
            print(f"  WARNING: Analysis failed for {shot['page_name']}: {e}")
            all_analyses.append({"page_name": shot["page_name"], "url": shot["url"], "issues": []})

    # Save raw analysis JSON for debugging
    analysis_path = os.path.join(out_dir, "analysis.json")
    with open(analysis_path, "w") as f:
        json.dump(all_analyses, f, indent=2)
    print(f"  Raw analysis saved: {analysis_path}")

    # Step 3: Select top 3 issues and crop screenshots
    print("\n[3/5] Cropping screenshots for top issues...")
    # Attach screenshot paths to analyses for the selector
    for shot, analysis in zip(screenshots, all_analyses):
        analysis["screenshot_path"] = shot["path"]

    top_issues = select_top_issues(all_analyses, count=3)
    crop_dir = os.path.join(out_dir, "crops")
    issue_pages = []
    for i, item in enumerate(top_issues, 1):
        issue = item["issue"]
        crop_path = os.path.join(crop_dir, f"issue_{i}.png")
        crop_issue_section(item["screenshot_path"], issue, crop_path)
        issue_pages.append({
            "cropped_path": crop_path,
            "short_note": issue.get("short_note", ""),
            "description": issue.get("description", ""),
            "page_name": item["page_name"],
        })
        print(f"  Cropped issue {i}: {issue.get('short_note', '')}")

    # Step 4: Generate PDF
    print("\n[4/5] Generating PDF report...")
    pdf_path = generate_pdf(company, company_slug, issue_pages, out_dir)

    # Step 5: Draft email
    print("\n[5/5] Drafting cold email...")
    all_page_issues = [a["issues"] for a in all_analyses]
    email_result = draft_email(name, company, url, all_page_issues, out_dir, sender_name)

    elapsed = time.time() - start
    total_issues = sum(len(a["issues"]) for a in all_analyses)

    print(f"\n{'='*60}")
    print(f"  Done! {company}")
    print(f"  Pages screenshotted: {len(screenshots)}")
    print(f"  Issues found: {total_issues}")
    print(f"  Time: {elapsed:.1f}s")
    print(f"  Output: {out_dir}/")
    print(f"{'='*60}\n")

    return {
        "company": company,
        "company_slug": company_slug,
        "url": url,
        "name": name,
        "email": email,
        "screenshots": len(screenshots),
        "total_issues": total_issues,
        "pdf_path": pdf_path,
        "email_subject": email_result["subject"],
        "email_body_path": email_result["body_path"],
        "output_dir": out_dir,
        "elapsed": elapsed,
    }


def run_batch(csv_path: str, sender_name: str = "[Your Name]") -> list[dict]:
    """Process a CSV file of prospects."""
    results = []
    with open(csv_path) as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    print(f"\nBatch processing {len(rows)} prospect(s) from {csv_path}\n")

    for i, row in enumerate(rows, 1):
        print(f"--- Prospect {i}/{len(rows)} ---")
        result = run_pipeline(
            url=row.get("website_url", row.get("url", "")),
            name=row.get("name", ""),
            email=row.get("email", ""),
            company=row.get("company_name", row.get("company", "")),
            sender_name=sender_name,
        )
        results.append(result)

    # Summary
    success = [r for r in results if "error" not in r]
    print(f"\n{'='*60}")
    print(f"  BATCH COMPLETE")
    print(f"  Processed: {len(results)} | Success: {len(success)} | Failed: {len(results) - len(success)}")
    print(f"  Total issues found: {sum(r.get('total_issues', 0) for r in success)}")
    print(f"{'='*60}\n")

    return results


def main():
    parser = argparse.ArgumentParser(description="Cold Email Outreach — Website Audit System")
    parser.add_argument("--url", help="Prospect's website URL")
    parser.add_argument("--name", default="", help="Prospect's name")
    parser.add_argument("--email", default="", help="Prospect's email")
    parser.add_argument("--company", default="", help="Company name")
    parser.add_argument("--csv", dest="csv_path", help="Path to prospects CSV file")
    parser.add_argument("--sender", default="[Your Name]", help="Your name for email sign-off")

    args = parser.parse_args()

    if args.csv_path:
        run_batch(args.csv_path, sender_name=args.sender)
    elif args.url:
        run_pipeline(
            url=args.url,
            name=args.name,
            email=args.email,
            company=args.company,
            sender_name=args.sender,
        )
    else:
        parser.print_help()
        print("\nExamples:")
        print('  python main.py --url https://acmeplumbing.com --name "John" --company "Acme Plumbing"')
        print("  python main.py --csv prospects.csv --sender \"Mike\"")
        sys.exit(1)


if __name__ == "__main__":
    main()
