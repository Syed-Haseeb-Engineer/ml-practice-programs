#this is the generic module we will reuse this wherever possible
import random
import time
from playwright.sync_api import sync_playwright

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def fetch_pages(
    urls: list[str],
    wait_selector: str,
    headless: bool = True,
    block_assets: bool = True,
    stop_if_missing: str | None = None,
    delay_range: tuple[float, float] = (1.5, 3.0),
) -> list[str]:
    """Generic Playwright fetcher reusable for any JS-heavy website."""
    html_pages = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            user_agent=USER_AGENT,
            viewport={"width": 1366, "height": 900},
        )
        page = context.new_page()

        if block_assets:
            page.route(
                "**/*.{png,jpg,jpeg,webp,gif,svg,woff,woff2}",
                lambda route: route.abort(),
            )

        for i, url in enumerate(urls, start=1):
            print(f"[{i}/{len(urls)}] Fetching: {url}")
            page.goto(url, wait_until="domcontentloaded", timeout=30000)

            try:
                page.wait_for_selector(wait_selector, timeout=12000)
            except Exception:
                print(f"  Warning: '{wait_selector}' timed out — stopping.")
                break

            html_pages.append(page.content())

            # Stop early if the "Next" / "Show more" link isn't on the page
            if stop_if_missing and page.locator(stop_if_missing).count() == 0:
                print("  No more pages left — stopping early.")
                break

            if i < len(urls):
                time.sleep(random.uniform(*delay_range))

        browser.close()
    return html_pages