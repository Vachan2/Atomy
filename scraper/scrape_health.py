import csv
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://in.atomy.com"
CATEGORY_URL = "https://in.atomy.com/category?dispCtgNo=2510004178&sortType=POPULAR"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_FILE = PROJECT_ROOT / "data" / "health_products.csv"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}

session = requests.Session()
session.headers.update(HEADERS)


def get_soup(url):
    response = session.get(url, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def extract_product_links(soup):
    links = set()

    for a in soup.find_all("a", href=True):
        href = a["href"]

        # Identify Atomy product detail pages
        if "product" in href.lower() or re.search(r"D\d{5}", href):
            if href.startswith("/"):
                href = BASE_URL + href

            if href.startswith(BASE_URL):
                links.add(href)

    return sorted(links)


def extract_product_id(url):
    match = re.search(r"D\d{5}", url)
    return match.group(0) if match else ""


def extract_product_details(url):
    soup = get_soup(url)

    product_id = extract_product_id(url)

    # Product name
    name = ""

    for selector in [
        "h1",
        ".product-name",
        ".prd-name",
        ".goods-name",
    ]:
        element = soup.select_one(selector)

        if element and element.get_text(strip=True):
            name = element.get_text(" ", strip=True)
            break

    # Fallback: Open Graph title
    if not name:
        og_title = soup.find("meta", property="og:title")

        if og_title:
            name = og_title.get("content", "").strip()

    # Price
    price = ""

    for selector in [
        ".price",
        ".sale-price",
        ".goods-price",
        ".product-price",
    ]:
        element = soup.select_one(selector)

        if element:
            price = element.get_text(" ", strip=True)

            if price:
                break

    if not price:
        text = soup.get_text(" ", strip=True)

        match = re.search(r"₹\s*[\d,]+", text)

        if match:
            price = match.group(0)

    # Description
    description = ""

    meta_description = soup.find(
        "meta",
        attrs={"name": "description"}
    )

    if meta_description:
        description = meta_description.get("content", "").strip()

    # Product image
    image = ""

    og_image = soup.find("meta", property="og:image")

    if og_image:
        image = og_image.get("content", "").strip()

    if not image:
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src")

            if src and "product" in src.lower():
                image = src
                break

    if image.startswith("//"):
        image = "https:" + image

    elif image.startswith("/"):
        image = BASE_URL + image

    return {
        "product_id": product_id,
        "name": name,
        "collection": "Health Supplements",
        "description": description,
        "price": price,
        "image": image,
        "product_url": url,
    }


def main():
    print("Fetching Health category...")

    soup = get_soup(CATEGORY_URL)

    product_links = extract_product_links(soup)

    # Add Atomy HemoHIM as the featured Health product
    HEMOHIM_URL = "https://in.atomy.com/product/D00101"

    if HEMOHIM_URL not in product_links:
        product_links.insert(0, HEMOHIM_URL)
    else:
        product_links.remove(HEMOHIM_URL)
        product_links.insert(0, HEMOHIM_URL)

    print(f"Found {len(product_links)} product links")

    products = []

    for index, url in enumerate(product_links, start=1):
        print(f"\n[{index}/{len(product_links)}] Scraping: {url}")

        try:
            product = extract_product_details(url)

            print("Name:", product["name"])
            print("Price:", product["price"])

            products.append(product)

            time.sleep(1)

        except Exception as e:
            print(f"Error scraping {url}: {e}")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "product_id",
        "name",
        "collection",
        "description",
        "price",
        "image",
        "product_url",
    ]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)

        writer.writeheader()
        writer.writerows(products)

    print("\n" + "=" * 50)
    print("SCRAPING COMPLETE")
    print("=" * 50)
    print(f"Products scraped: {len(products)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()