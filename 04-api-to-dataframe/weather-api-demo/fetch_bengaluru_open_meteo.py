from pathlib import Path
import requests
import pandas as pd


#used https://open-meteo.com/ website without any api key
URL = "https://archive-api.open-meteo.com/v1/archive"
params = {
    "latitude": 12.9716,
    "longitude": 77.5946,
    "start_date": "2024-01-01",
    "end_date": "2025-12-31",
    "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
    "timezone": "Asia/Kolkata",
}

resp = requests.get(URL, params=params, timeout=30)
resp.raise_for_status()
data = resp.json()

# Because Open-Meteo returns parallel lists under data["hourly"],
# pd.DataFrame() converts it directly into clean rows and columns!
df = pd.DataFrame(data["hourly"])
df["city"] = "Bengaluru"

# Anchor path to this script's folder
BASE_DIR = Path(__file__).resolve().parent
output_path = BASE_DIR / "data" / "raw" / "bengaluru_weather_2024_2025.csv"
output_path.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(output_path, index=False, encoding="utf-8-sig")

print(f"Saved {len(df)} rows and {len(df.columns)} columns to {output_path}")