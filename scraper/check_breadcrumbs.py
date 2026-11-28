
import csv
import requests
from pathlib import Path
from bs4 import BeautifulSoup

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = BASE_DIR / "data" / "products.csv"

with open(CSV_FILE, encoding="utf-8") as file:
    products = list(csv.DictReader(file))

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0"})

# Check products currently assigned to Oral Care
oral_products = [
    p for p in products if "Oral Care" in p["collection"]
]

for product in oral_products[:8]:
    print("\n" + "=" * 55)
    print("PRODUCT:", product["name"])

    try:
        response = session.get(product["product_url"], timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        text = soup.get_text(" ", strip=True)

        # Find the product name after the category breadcrumb
        index = text.find(product["name"], 300)

        if index != -1:
            print("PAGE CONTEXT:", text[max(0, index - 180):index + 100])
        else:
            print("Page title:", soup.title.get_text(strip=True))

    except requests.RequestException as error:
        print("ERROR:", error)
