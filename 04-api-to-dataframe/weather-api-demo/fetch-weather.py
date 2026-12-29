import os
from pathlib import Path
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()  # Reads WEATHER_API_KEY from .env
API_KEY = os.getenv("WEATHER_API_KEY")

if not API_KEY:
    raise ValueError("WEATHER_API_KEY not found in .env file")

# Option A: Works permanently on the Free plan (3 days x 24 hours = 72 rows)
URL = "https://api.weatherapi.com/v1/forecast.json"
params = {
    "key": API_KEY,
    "q": "Bengaluru",
    "days": 3,
    "aqi": "yes",
    "alerts": "no",
}

# # Option B: Uncomment ONLY if your 7-day Business trial is still active
# URL = "https://api.weatherapi.com/v1/history.json"
# params = {
#     "key": API_KEY,
#     "q": "Bengaluru",
#     "dt": "2026-12-01",
#     "end_dt": "2026-12-28",
# }

resp = requests.get(URL, params=params, timeout=15)
resp.raise_for_status()
data = resp.json()

# Extract every hourly record across all returned days
rows = []
for day in data["forecast"]["forecastday"]:
    for hour in day["hour"]:
        hour["city"] = data["location"]["name"]
        hour["country"] = data["location"]["country"]
        rows.append(hour)

# Flatten nested JSON (like condition.text) into clean columns
df = pd.json_normalize(rows).drop_duplicates()

#free version 3 days data
output_path = Path("data") / "raw" / "bengaluru_weather_hourly.csv"
output_path.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(output_path, index=False, encoding="utf-8-sig")

#business free version 7 days data
# output_path = Path("data") / "raw" / "bengaluru_weather_hourly_business.csv"
# output_path.parent.mkdir(parents=True, exist_ok=True)
# df.to_csv(output_path, index=False, encoding="utf-8-sig")

print(f"Saved {len(df)} rows and {len(df.columns)} columns to {output_path}")