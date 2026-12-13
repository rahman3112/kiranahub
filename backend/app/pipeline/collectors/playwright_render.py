"""Render a JavaScript page with Playwright, for sources where browser automation is permitted.

Optional: install with `pip install playwright && playwright install chromium`.
Use only on sites whose terms allow automated access. This helper does not attempt to
bypass CAPTCHAs, logins or bot detection.
"""


def render_html(url: str, wait_for: str, timeout_ms: int = 15000) -> str:  # pragma: no cover - needs a browser
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url, timeout=timeout_ms)
        page.wait_for_selector(wait_for, timeout=timeout_ms)
        html = page.content()
        browser.close()
    return html
