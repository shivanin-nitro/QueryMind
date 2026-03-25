"""
Generate a demo FMCG sales Excel file for testing QueryMind AI.
Run:  python generate_demo.py
"""

import random
import pandas as pd
import numpy as np
from pathlib import Path

random.seed(42)
np.random.seed(42)

# ─── Product catalog ────────────────────────────────────────────
products = {
    "Dove":              ["Dove Beauty Bar 100g", "Dove Beauty Bar 50g", "Dove Body Wash 250ml", "Dove Shampoo 340ml", "Dove Cream 150ml"],
    "Lux":               ["Lux Soft Touch 100g", "Lux Soft Touch 150g", "Lux Body Wash 240ml", "Lux Soap 75g"],
    "Nivea":             ["Nivea Creme 200ml", "Nivea Body Lotion 400ml", "Nivea Lip Balm 4.8g", "Nivea Deo 150ml"],
    "Pears":             ["Pears Pure Gentle 125g", "Pears Oil Clear 125g", "Pears Body Wash 250ml"],
    "Lifebuoy":          ["Lifebuoy Total 125g", "Lifebuoy Lemon 100g", "Lifebuoy Handwash 190ml"],
    "Dettol":            ["Dettol Original 125g", "Dettol Cool 125g", "Dettol Handwash 200ml", "Dettol Sanitizer 200ml"],
    "Palmolive":         ["Palmolive Naturals 100g", "Palmolive Aroma 250ml"],
    "Himalaya":          ["Himalaya Neem Face Wash 150ml", "Himalaya Purifying Scrub 100g", "Himalaya Lip Balm 10g"],
    "Biotique":          ["Biotique Bio Neem 120ml", "Biotique Bio Morning 120ml"],
    "Mamaearth":         ["Mamaearth Vitamin C Wash 250ml", "Mamaearth Ubtan Wash 250ml", "Mamaearth Onion Shampoo 400ml"],
    "Colgate":           ["Colgate Strong Teeth 200g", "Colgate MaxFresh 150g", "Colgate Total 120g", "Colgate Visible White 100g"],
    "Pepsodent":         ["Pepsodent Germicheck 200g", "Pepsodent Centre Fresh 150g"],
    "Sensodyne":         ["Sensodyne Fresh Mint 150g", "Sensodyne Rapid Relief 80g"],
    "Oral-B":            ["Oral-B Pro Health 140g", "Oral-B All Rounder 140g"],
    "Closeup":           ["Closeup Red Hot 150g", "Closeup Menthol 150g"],
    "Head & Shoulders":  ["H&S Anti Dandruff 340ml", "H&S Smooth Silky 180ml", "H&S Cool Menthol 340ml"],
    "Pantene":           ["Pantene Hair Fall 340ml", "Pantene Smooth Strong 180ml", "Pantene Total Damage 340ml"],
    "Sunsilk":           ["Sunsilk Black Shine 340ml", "Sunsilk Hair Fall 180ml"],
    "TRESemme":          ["TRESemme Smooth 580ml", "TRESemme Keratin 340ml"],
    "Clinic Plus":       ["Clinic Plus Strong 340ml", "Clinic Plus Daily 175ml"],
    "Surf Excel":        ["Surf Excel Easy Wash 1kg", "Surf Excel Matic 1kg", "Surf Excel Quick Wash 500g"],
    "Tide":              ["Tide Plus 1kg", "Tide Naturals 800g", "Tide Ultra 500g"],
    "Ariel":             ["Ariel Matic 1kg", "Ariel Complete 500g"],
    "Rin":               ["Rin Advanced 1kg", "Rin Liquid 500ml"],
    "Wheel":             ["Wheel Active 1kg", "Wheel Blue 500g"],
    "Maggi":             ["Maggi 2-Min Noodles 70g", "Maggi 2-Min Masala 280g", "Maggi Atta Noodles 75g", "Maggi Cup 70g"],
    "Yippee":            ["Yippee Magic Masala 70g", "Yippee Power Up 70g"],
    "Top Ramen":         ["Top Ramen Curry 70g", "Top Ramen Masala 280g"],
    "Knorr":             ["Knorr Soupy Noodles 75g", "Knorr Classic 44g"],
    "Chings":            ["Chings Schezwan Noodles 75g", "Chings Manchurian 55g"],
}

cities = ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai", "Kolkata",
          "Pune", "Ahmedabad", "Jaipur", "Lucknow", "Chandigarh", "Indore",
          "Bhopal", "Nagpur", "Patna"]

regions = {"Mumbai": "West", "Delhi": "North", "Bangalore": "South",
           "Hyderabad": "South", "Chennai": "South", "Kolkata": "East",
           "Pune": "West", "Ahmedabad": "West", "Jaipur": "North",
           "Lucknow": "North", "Chandigarh": "North", "Indore": "West",
           "Bhopal": "West", "Nagpur": "West", "Patna": "East"}

channels = ["Modern Trade", "General Trade", "E-Commerce", "Wholesale"]

# ─── Generate rows ──────────────────────────────────────────────
rows = []
brands = list(products.keys())

for _ in range(2000):
    brand = random.choice(brands)
    product = random.choice(products[brand])

    city = random.choice(cities)
    region = regions[city]
    channel = random.choice(channels)

    # Extract pack size from product name
    pack_size = ""
    for token in product.split():
        if any(u in token.lower() for u in ["g", "ml", "kg"]):
            pack_size = token
            break

    units = random.randint(5, 500)
    price = round(random.uniform(15, 800), 2)
    revenue = round(units * price, 2)
    month = random.choice(
        pd.date_range("2025-01-01", "2025-12-01", freq="MS")
        .strftime("%Y-%m").tolist()
    )

    rows.append({
        "Month": month,
        "Region": region,
        "City": city,
        "Channel": channel,
        "Brand": brand,
        "Product": product,
        "Pack_Size": pack_size,
        "Units": units,
        "Price": price,
        "Revenue": revenue,
    })

df = pd.DataFrame(rows)
out = Path(__file__).parent / "demo" / "sample_fmcg_sales.xlsx"
out.parent.mkdir(exist_ok=True)
df.to_excel(out, index=False)
print(f"✅ Created {len(df)} rows → {out}")
print(df.head(5).to_string(index=False))
