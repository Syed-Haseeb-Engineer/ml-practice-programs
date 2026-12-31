#this is separate file to scrap ambitionbox
import random
import time
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

BASE_URL = "https://www.ambitionbox.com/list-of-companies?page={}"
TOTAL_PAGES = 3  # Test with 3 pages (~60 companies) first

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def parse_page(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select('div[data-impression-tracker="true"]')
    records = []

    for card in cards:
        # 1. Company name
        name_el = card.select_one("h2")
        name = name_el.get_text(strip=True) if name_el else None

        # 2. Rating (first short span matching the star badge)
        rating_el = card.select_one('span[class*="leading-[14px]"]')
        rating = rating_el.get_text(strip=True) if rating_el else None

        # 3. Review count (e.g., "(52.3k)") & Industry | Location
        reviews_count = None
        industry = None
        location = None
        highly_rated_for = None

        for span in card.find_all("span"):
            text = span.get_text(strip=True)
            if not text:
                continue

            if text.startswith("(") and text.endswith(")") and reviews_count is None:
                reviews_count = text.strip("()")
            elif " | " in text and industry is None:
                parts = text.split(" | ", 1)
                industry = parts[0].strip()
                location = parts[1].strip()
            elif text.lower() == "highly rated for":
                parent_div = span.find_parent("div")
                if parent_div:
                    next_span = parent_div.find_next_sibling("span")
                    if next_span:
                        highly_rated_for = next_span.get_text(strip=True)

        # 4. Award badge (optional)
        award = None
        award_p = card.find("p", string=lambda s: s and "Award" in s)
        if award_p:
            award = award_p.get_text(strip=True)

        records.append({
            "name": name,
            "rating": rating,
            "reviews_count": reviews_count,
            "industry": industry,
            "location": location,
            "highly_rated_for": highly_rated_for,
            "award": award,
        })

    return records


def scrape_ambitionbox(pages: int = TOTAL_PAGES) -> pd.DataFrame:
    all_rows = []

    with sync_playwright() as p:
        # Change headless=False while debugging if you want to watch Chromium
        browser = p.chromium.launch(headless=False) 
        context = browser.new_context(
            user_agent=USER_AGENT,
            viewport={"width": 1366, "height": 768},
        )
        page = context.new_page()

        for page_num in range(1, pages + 1):
            url = BASE_URL.format(page_num)
            print(f"Fetching page {page_num}: {url}")

            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            try:
                page.wait_for_selector('div[data-impression-tracker="true"]', timeout=12000)
            except Exception:
                print(f"Warning: cards did not load on page {page_num}.")

            rows = parse_page(page.content())
            print(f"  -> Found {len(rows)} companies")
            all_rows.extend(rows)

            if page_num < pages:
                time.sleep(random.uniform(3.0, 6.0))

        browser.close()

    return pd.DataFrame(all_rows).drop_duplicates()


if __name__ == "__main__":
    df = scrape_ambitionbox(TOTAL_PAGES)
    output_path = Path(__file__).resolve().parent / "data" / "raw" / "ambitionbox_companies.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\nSaved {len(df)} rows and {len(df.columns)} columns to {output_path}")
    print(df.head(5))