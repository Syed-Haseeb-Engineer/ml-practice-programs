from pathlib import Path
import pandas as pd
from bs4 import BeautifulSoup
from scraper_utils import fetch_pages

BASE_URL = "https://savesage.club"
URLS = [f"{BASE_URL}/credit-cards?page={i}" for i in range(1, 41)]


def parse_card(card) -> dict:
    # 1. Name, URL, Bank
    name_el = card.select_one("h3.name a")
    card_name = name_el.get_text(strip=True) if name_el else None
    card_url = (BASE_URL + name_el["href"]) if name_el and name_el.has_attr("href") else None

    bank_el = card.select_one("span.bank-chip")
    bank = bank_el.get_text(strip=True) if bank_el else None

    # 2. Badges & Redeem options
    is_popular = card.select_one("span.badge.pop") is not None
    redeem_for = ", ".join(el.get_text(strip=True) for el in card.select("span.tg")) or None

    # 3. Facts (Annual fee, Reward rate, Forex markup, Airport lounge)
    annual_fee_total = None
    annual_fee_base = None
    reward_rate = None
    forex_markup = None
    airport_lounge = None

    for fact in card.select("dl.facts div.fact"):
        dt = fact.select_one("dt")
        dd = fact.select_one("dd")
        if not dt or not dd:
            continue

        label = dt.get_text(strip=True).lower()
        small_el = dd.select_one("small")
        small_text = small_el.get_text(strip=True) if small_el else None

        dd_copy = BeautifulSoup(str(dd), "html.parser")
        if dd_copy.small:
            dd_copy.small.decompose()
        main_val = dd_copy.get_text(strip=True)

        if "annual fee" in label:
            annual_fee_total = main_val
            annual_fee_base = small_text
        elif "reward rate" in label:
            reward_rate = main_val
        elif "forex" in label:
            forex_markup = main_val
        elif "lounge" in label:
            airport_lounge = main_val

    # 4. Welcome offer
    wel_el = card.select_one("p.wel")
    welcome_offer = None
    if wel_el:
        spans = wel_el.select("span:not(.mk)")
        welcome_offer = spans[0].get_text(strip=True) if spans else None

    # 5. Highlights ("Earns most on" & "Everything else")
    earns_most_on = None
    everything_else = None
    for span in card.select("p.hl span"):
        b = span.select_one("b")
        if not b:
            continue
        key = b.get_text(strip=True).lower()
        val = span.get_text(strip=True).replace(b.get_text(strip=True), "", 1).strip()
        if "earns most on" in key:
            earns_most_on = val
        elif "everything else" in key:
            everything_else = val

    return {
        "card_name": card_name,
        "bank": bank,
        "annual_fee_incl_gst": annual_fee_total,
        "annual_fee_base": annual_fee_base,
        "reward_rate": reward_rate,
        "forex_markup": forex_markup,
        "airport_lounge": airport_lounge,
        "is_popular": is_popular,
        "redeem_for": redeem_for,
        "welcome_offer": welcome_offer,
        "earns_most_on": earns_most_on,
        "everything_else": everything_else,
        "card_url": card_url,
    }


if __name__ == "__main__":
    pages_html = fetch_pages(
        urls=URLS,
        wait_selector="article.card",
        block_assets=True,
        stop_if_missing='a.apply.quiet[href*="?page="]',
        delay_range=(1.0, 2.0),
    )

    rows = []
    for html in pages_html:
        soup = BeautifulSoup(html, "html.parser")
        rows.extend(parse_card(card) for card in soup.select("article.card"))

    df = pd.DataFrame(rows).drop_duplicates(subset=["card_name", "bank"])
    out_path = Path(__file__).resolve().parent / "data" / "raw" / "india_credit_cards_dec2026.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"\nSaved {len(df)} cards and {len(df.columns)} columns to {out_path}")