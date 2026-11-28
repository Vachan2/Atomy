
import csv
import re
import requests

from pathlib import Path
from bs4 import BeautifulSoup

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = BASE_DIR / "data" / "products.csv"
OUTPUT_FILE = BASE_DIR / "data" / "products_final.csv"

HEADERS = {"User-Agent": "Mozilla/5.0"}

# Only these two products should appear in Special Set
SPECIAL_SET_PRODUCTS = {
    "Cleansing Travel Kit (6pcs per set)",
    "Atomy Korean Beauty Pack",
}


def get_product_details(session, product):
    try:
        response = session.get(
            product["product_url"],
            timeout=30
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        page_text = soup.get_text(" ", strip=True)

        # Extract product description
        meta = soup.find(
            "meta",
            attrs={"name": "description"}
        )

        description = (
            meta.get("content", "").strip()
            if meta else ""
        )

        # Determine category from product breadcrumb
        name = product["name"]
        index = page_text.find(name, 300)
        breadcrumb = page_text[max(0, index - 200):index] if index >= 0 else ""

        category = product["collection"]

        if "PERSONAL CARE" in breadcrumb:
            if "Oral Care" in breadcrumb:
                category = "Oral Care"
            elif "Hair and Body" in breadcrumb:
                category = "Hair & Body"
            elif "Lip Care" in breadcrumb:
                category = "Lip Care"

        return description, category

    except requests.RequestException as error:
        print(f"Failed: {name} - {error}")
        return product["description"], product["collection"]


def main():
    with open(CSV_FILE, encoding="utf-8") as file:
        products = list(csv.DictReader(file))

    session = requests.Session()
    session.headers.update(HEADERS)

    final_products = {}

    for number, product in enumerate(products, start=1):
        name = product["name"]

        # Keep only the two approved Special Set products
        if product["collection"] == "Special Set":
            if name not in SPECIAL_SET_PRODUCTS:
                continue

        print(f"[{number}/{len(products)}] {name}")

        description, category = get_product_details(
            session, product
        )

        # Keep Special Set as its own section
        if name in SPECIAL_SET_PRODUCTS:
            category = "Special Set"

        product["description"] = description
        product["collection"] = category

        final_products[product["product_url"]] = product

    fields = [
        "name",
        "collection",
        "description",
        "price",
        "image",
        "product_url",
    ]

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8",
        newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(final_products.values())

    print("\nENRICHMENT COMPLETED")
    print("Final unique products:", len(final_products))
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
