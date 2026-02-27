"""Playwright-based website screenshotter.

Takes a base URL, discovers key pages (homepage, about, services/contact),
and captures full-page screenshots at 1280x800 viewport.
"""

import os
import re
import asyncio
from urllib.parse import urljoin, urlparse

from playwright.async_api import async_playwright

import config


def slugify(text: str) -> str:
    """Turn a string into a filesystem-safe slug."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


async def _find_nav_links(page) -> list[dict]:
    """Extract links from the page's navigation area."""
    links = await page.evaluate("""
        () => {
            const navEls = document.querySelectorAll('nav, header, [role="navigation"]');
            const anchors = [];
            for (const nav of navEls) {
                for (const a of nav.querySelectorAll('a[href]')) {
                    anchors.push({ href: a.href, text: a.textContent.trim().toLowerCase() });
                }
            }
            return anchors;
        }
    """)
    return links


async def _try_page(page, url: str, timeout: int) -> bool:
    """Navigate to a URL and return True if it loaded successfully (non-404)."""
    try:
        resp = await page.goto(url, wait_until="domcontentloaded", timeout=timeout)
        if resp and resp.status < 400:
            # Best-effort wait for network to settle — don't fail if it times out
            try:
                await page.wait_for_load_state("networkidle", timeout=10000)
            except Exception:
                pass  # Page loaded fine, just has ongoing network activity
            return True
    except Exception:
        pass
    return False


async def _discover_about_page(page, base_url: str) -> str | None:
    """Try common about paths, then fall back to nav link detection."""
    for path in config.COMMON_ABOUT_PATHS:
        url = urljoin(base_url, path)
        if await _try_page(page, url, config.PAGE_LOAD_TIMEOUT):
            return url

    # Fall back: look for "about" in nav links
    await page.goto(base_url, wait_until="domcontentloaded", timeout=config.PAGE_LOAD_TIMEOUT)
    nav_links = await _find_nav_links(page)
    for link in nav_links:
        if "about" in link["text"]:
            return link["href"]
    return None


async def _discover_services_page(page, base_url: str) -> str | None:
    """Try common services/contact paths, then fall back to nav link detection."""
    for path in config.COMMON_SERVICES_PATHS:
        url = urljoin(base_url, path)
        if await _try_page(page, url, config.PAGE_LOAD_TIMEOUT):
            return url

    # Fall back: look for services/contact in nav links
    await page.goto(base_url, wait_until="domcontentloaded", timeout=config.PAGE_LOAD_TIMEOUT)
    nav_links = await _find_nav_links(page)
    for link in nav_links:
        if any(kw in link["text"] for kw in ["service", "contact", "work", "portfolio"]):
            return link["href"]
    return None


async def screenshot_site(base_url: str, company_slug: str) -> list[dict]:
    """Screenshot up to 3 pages of a website.

    Returns a list of dicts: [{"page_name": str, "url": str, "path": str}, ...]
    """
    # Ensure base URL has a scheme
    if not base_url.startswith("http"):
        base_url = "https://" + base_url
    base_url = base_url.rstrip("/")

    # Prepare output directory
    out_dir = os.path.join(config.OUTPUT_DIR, company_slug, "screenshots")
    os.makedirs(out_dir, exist_ok=True)

    results = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            viewport={"width": config.VIEWPORT_WIDTH, "height": config.VIEWPORT_HEIGHT},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        )
        page = await ctx.new_page()

        # 1. Homepage
        print(f"  Screenshotting homepage: {base_url}")
        if await _try_page(page, base_url, config.PAGE_LOAD_TIMEOUT):
            path = os.path.join(out_dir, "homepage.png")
            await page.screenshot(path=path, full_page=True)
            results.append({"page_name": "homepage", "url": base_url, "path": path})

        # 2. About page
        about_url = await _discover_about_page(page, base_url)
        if about_url:
            print(f"  Screenshotting about page: {about_url}")
            if await _try_page(page, about_url, config.PAGE_LOAD_TIMEOUT):
                path = os.path.join(out_dir, "about.png")
                await page.screenshot(path=path, full_page=True)
                results.append({"page_name": "about", "url": about_url, "path": path})

        # 3. Services/Contact page
        services_url = await _discover_services_page(page, base_url)
        if services_url:
            print(f"  Screenshotting services/contact page: {services_url}")
            if await _try_page(page, services_url, config.PAGE_LOAD_TIMEOUT):
                path = os.path.join(out_dir, "services.png")
                await page.screenshot(path=path, full_page=True)
                results.append({"page_name": "services", "url": services_url, "path": path})

        await browser.close()

    print(f"  Captured {len(results)} page(s)")
    return results


if __name__ == "__main__":
    import sys

    url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    slug = slugify(urlparse(url).netloc)
    shots = asyncio.run(screenshot_site(url, slug))
    for s in shots:
        print(f"  {s['page_name']}: {s['path']}")
