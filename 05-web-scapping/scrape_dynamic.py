import time
import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

def fetch_rendered_html(url: str) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, timeout=30000)
        # Wait until JavaScript finishes loading data
        page.wait_for_load_state("networkidle")
        time.sleep(2)  # Extra buffer for lazy-loaded cards
        html = page.content()
        browser.close()
        return html

html = fetch_rendered_html("https://example-site.com/smartphones")
soup = BeautifulSoup(html, "html.parser")

# Inspect element in Chrome (F12) to find the real class/tag names
cards = soup.select(".product-card")  # Replace with target selector
rows = []
for card in cards:
    name = card.select_one("h2")
    price = card.select_one(".price")
    rows.append({
        "name": name.get_text(strip=True) if name else None,
        "price": price.get_text(strip=True) if price else None,
    })

df = pd.DataFrame(rows)
df.to_csv("data/raw/smartphones.csv", index=False, encoding="utf-8-sig")
print(f"Saved {len(df)} rows!")