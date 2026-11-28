
import csv
import re
import requests

from pathlib import Path
from urllib.parse import urljoin
from bs4 import BeautifulSoup


BASE_DIR = Path(__file__).resolve().parent.parent

HTML_DIR = BASE_DIR / "data" / "raw_pages"
IMAGE_DIR = BASE_DIR / "images"
CSV_FILE = BASE_DIR / "data" / "products.csv"


COLLECTIONS = {
    # BEAUTY
    "Absolute Series": "absolute_series.html",
    "Skin Care": "skin_care.html",
    "Makeup": "makeup.html",

    # PERSONAL CARE
    "Oral Care": "oral_care.html",
    "Hair & Body": "hair_care.html",
    "Lip Care": "lip_care.html",

    # SPECIAL SET
    "Special Set": "special_set.html",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


def clean_filename(value):
    return re.sub(r"[^a-zA-Z0-9_-]", "_", value)


def extract_price(card):
    element = card.select_one(".gdsPrice .prc")

    if not element:
        return ""

    text = element.get_text(" ", strip=True)
    match = re.search(r"[\d,]+(?:\.\d{1,2})?", text)

    return match.group().replace(",", "") if match else ""


def download_image(session, image_url, product_id):
    try:
        response = session.get(image_url, timeout=30)
        response.raise_for_status()

        extension = Path(image_url.split("?")[0]).suffix or ".jpg"

        collection_folder = IMAGE_DIR / "products"
        collection_folder.mkdir(parents=True, exist_ok=True)

        image_path = collection_folder / (
            clean_filename(product_id) + extension
        )

        image_path.write_bytes(response.content)

        return str(image_path.relative_to(BASE_DIR))

    except requests.RequestException as error:
        print(f"Image failed: {product_id} - {error}")
        return ""


def scrape_collection(session, collection, filename, products):
    html_path = HTML_DIR / filename

    if not html_path.exists():
        print(f"Missing HTML: {filename}")
        return

    soup = BeautifulSoup(
        html_path.read_text(encoding="utf-8"),
        "html.parser"
    )

    images = soup.select('img[src*="/goods/"]')

    print(f"\nCollection: {collection}")
    print(f"Product images found: {len(images)}")

    for img in images:
        card = img.find_parent("li")

        if not card:
            continue

        name_element = card.select_one(".title")
        link = card.select_one('a[href*="/product/"]')

        if not name_element or not link:
            continue

        name = name_element.get_text(" ", strip=True)
        price = extract_price(card)

        product_url = urljoin(
            "https://in.atomy.com",
            link.get("href", "")
        )

        product_id = product_url.rstrip("/").split("/")[-1]

        if not product_id:
            continue

        # Merge duplicate products across collections
        if product_id in products:
            existing = products[product_id]

            collections = existing["collection"].split(" | ")

            if collection not in collections:
                existing["collection"] += f" | {collection}"

            continue

        image_url = urljoin(
            "https://in.atomy.com",
            img.get("src") or img.get("data-src", "")
        )

        image_path = download_image(
            session,
            image_url,
            product_id
        )

        products[product_id] = {
            "name": name,
            "collection": collection,
            "description": "",
            "price": price,
            "image": image_path,
            "product_url": product_url,
        }

        print(f"  + {name} | Rs. {price}")


def main():
    session = requests.Session()
    session.headers.update(HEADERS)

    products = {}

    for collection, filename in COLLECTIONS.items():
        scrape_collection(
            session,
            collection,
            filename,
            products
        )

    fields = [
        "name",
        "collection",
        "description",
        "price",
        "image",
        "product_url"
    ]

    with open(CSV_FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(products.values())

    print("\n" + "=" * 50)
    print("SCRAPING COMPLETED")
    print("=" * 50)
    print(f"Unique products: {len(products)}")
    print(f"CSV saved: {CSV_FILE}")
    print(f"Images saved: {IMAGE_DIR / 'products'}")


if __name__ == "__main__":
    main()
