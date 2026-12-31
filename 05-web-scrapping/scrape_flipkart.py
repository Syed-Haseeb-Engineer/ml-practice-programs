from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
from bs4 import BeautifulSoup
from scraper_utils import fetch_pages

BASE_URL = "https://www.flipkart.com"
QUERY = "overear headphone"  # Change to anything you want to search
PAGES = 3  # Start with 2-3 pages (~40 items/page = ~120 products)

URLS = [
    f"{BASE_URL}/search?q={quote_plus(QUERY)}&page={p}"
    for p in range(1, PAGES + 1)
]


def parse_card(card, scraped_at: str) -> dict:
    data_id = card.get("data-id")

    # 1. Title & full product URL (use title attribute to avoid "..." truncation)
    link_el = card.select_one("a.pIpigb") or card.select_one("a[href*='/p/']")
    title = None
    product_url = None
    if link_el:
        title = link_el.get("title") or link_el.get_text(strip=True)
        href = link_el.get("href")
        if href:
            product_url = href if href.startswith("http") else BASE_URL + href

    # 2. Rating & review count
    rating_el = card.select_one("div.MKiFS6")
    rating = rating_el.get_text(strip=True) if rating_el else None

    reviews_el = card.select_one("span.PvbNMB")
    reviews_raw = reviews_el.get_text(strip=True).strip("()") if reviews_el else None

    # 3. Price, MRP, Discount
    price_el = card.select_one("div.hZ3P6w")
    mrp_el = card.select_one("div.kRYCnD")
    discount_el = card.select_one("div.HQe8jr span")

    # 4. Optional badge / tagline (e.g., "Value 365", "Bank Offer")
    tag_el = card.select_one("div.HZ0E6r")

    return {
        "scraped_at": scraped_at,
        "data_id": data_id,
        "title": title,
        "price": price_el.get_text(strip=True) if price_el else None,
        "mrp": mrp_el.get_text(strip=True) if mrp_el else None,
        "discount": discount_el.get_text(strip=True) if discount_el else None,
        "rating": rating,
        "reviews_count": reviews_raw,
        "tagline": tag_el.get_text(strip=True) if tag_el else None,
        "product_url": product_url,
    }


if __name__ == "__main__":
    scraped_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Keep delay_range polite (3–6s) so Flipkart doesn't rate-limit you
    pages_html = fetch_pages(
        urls=URLS,
        wait_selector="div[data-id]",
        block_assets=True,
        stop_if_missing='a:has-text("Next")',
        delay_range=(3.0, 6.0),
    )

    rows = []
    for html in pages_html:
        soup = BeautifulSoup(html, "html.parser")
        for card in soup.select("div[data-id]"):
            row = parse_card(card, scraped_at)
            if row["title"]:  # Skip empty ad/placeholder slots
                rows.append(row)

    df = pd.DataFrame(rows).drop_duplicates(subset=["data_id"])

    out_path = Path(__file__).resolve().parent / "data" / "raw" / "flipkart_headphones.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Append mode if you want to build your own price-history tracker over time
    if out_path.exists():
        df.to_csv(out_path, mode="a", header=False, index=False, encoding="utf-8-sig")
    else:
        df.to_csv(out_path, index=False, encoding="utf-8-sig")

    print(f"\nSaved {len(df)} products to {out_path}")
    print(df[["title", "price", "mrp", "rating", "reviews_count"]].head(5))