
import csv
import requests
from pathlib import Path
from bs4 import BeautifulSoup
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = BASE_DIR / "data" / "products_final.csv"

SPECIAL_PRODUCTS = {
    "Cleansing Travel Kit (6pcs per set)",
    "Atomy Korean Beauty Pack",
}

EXPECTED_CATEGORIES = [
    "Absolute Series",
    "Skin Care",
    "Makeup",
    "Oral Care",
    "Hair and Body",
    "Lip Care",
]

with open(CSV_FILE, encoding="utf-8") as file:
    products = list(csv.DictReader(file))

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0"})

counts = Counter()

for i, product in enumerate(products, start=1):
    name = product["name"]

    if name in SPECIAL_PRODUCTS:
        counts["Special Set"] += 1
        continue

    print(f"[{i}/{len(products)}] Checking {name}")

    try:
        response = session.get(
            product["product_url"],
            timeout=30
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        text = soup.get_text(" ", strip=True)

        index = text.find(name, 300)

        breadcrumb = (
            text[max(0, index - 200):index]
            if index >= 0 else ""
        )

        category = "UNCLASSIFIED"

        for expected in EXPECTED_CATEGORIES:
            if expected.lower() in breadcrumb.lower():
                category = expected
                break

        # Normalize the website's category label
        if category == "Hair and Body":
            category = "Hair & Body"

        counts[category] += 1

        print(f"    Category: {category}")

    except requests.RequestException as error:
        print(f"    ERROR: {error}")

print("\n" + "=" * 45)
print("CATEGORY AUDIT SUMMARY")
print("=" * 45)

for category, count in counts.items():
    print(f"{category}: {count}")

