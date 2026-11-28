
import csv
import requests
from bs4 import BeautifulSoup

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = BASE_DIR / "data" / "products.csv"

headers = {
    "User-Agent": "Mozilla/5.0"
}

with open(CSV_FILE, encoding="utf-8") as file:
    products = list(csv.DictReader(file))

session = requests.Session()
session.headers.update(headers)

for product in products[:3]:
    print("\n" + "=" * 60)
    print(product["name"])
    print("=" * 60)

    try:
        response = session.get(
            product["product_url"],
            timeout=30
        )

        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        print("Page title:", soup.title.get_text(strip=True) if soup.title else "None")

        description = soup.find("meta", attrs={"name": "description"})

        if description:
            print("Meta description:", description.get("content"))

        print("\nPage text:")
        print(soup.get_text(" ", strip=True)[:1200])

    except requests.RequestException as error:
        print("Error:", error)
