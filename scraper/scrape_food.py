
import csv
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# ============================================================
# CONFIGURATION
# ============================================================

BASE_URL = "https://in.atomy.com"

CATEGORY_URL = (
    "https://in.atomy.com/category"
    "?dispCtgNo=2510004177&sortType=POPULAR"
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_FILE = PROJECT_ROOT / "data" / "food_products.csv"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}

session = requests.Session()
session.headers.update(HEADERS)


# ============================================================
# FETCH PAGE
# ============================================================

def get_soup(url):
    response = session.get(url, timeout=30)
    response.raise_for_status()

    return BeautifulSoup(response.text, "html.parser")


# ============================================================
# EXTRACT PRODUCT LINKS
# ============================================================

def extract_product_links(soup):
    links = set()

    for a in soup.find_all("a", href=True):

        href = a["href"]

        # Product URLs containing Atomy product IDs
        if re.search(r"D\d{5}", href):

            if href.startswith("/"):
                href = BASE_URL + href

            elif href.startswith("//"):
                href = "https:" + href

            if href.startswith(BASE_URL):
                links.add(href)

    return sorted(links)


# ============================================================
# EXTRACT PRODUCT ID
# ============================================================

def extract_product_id(url):
    match = re.search(r"D\d{5}", url)

    if match:
        return match.group(0)

    return ""


# ============================================================
# EXTRACT PRODUCT DETAILS
# ============================================================

def extract_product_details(url):

    soup = get_soup(url)

    product_id = extract_product_id(url)

    # --------------------------------------------------------
    # PRODUCT NAME
    # --------------------------------------------------------

    name = ""

    selectors = [
        "h1",
        ".product-name",
        ".prd-name",
        ".goods-name",
        ".product_title",
    ]

    for selector in selectors:

        element = soup.select_one(selector)

        if element and element.get_text(strip=True):

            name = element.get_text(" ", strip=True)
            break

    # Open Graph title fallback
    if not name:

        og_title = soup.find(
            "meta",
            property="og:title"
        )

        if og_title:

            name = og_title.get("content", "").strip()

    # --------------------------------------------------------
    # PRICE
    # --------------------------------------------------------

    price = ""

    price_selectors = [
        ".price",
        ".sale-price",
        ".goods-price",
        ".product-price",
        ".prd-price",
    ]

    for selector in price_selectors:

        element = soup.select_one(selector)

        if element:

            price = element.get_text(" ", strip=True)

            if price:
                break

    # Price fallback using page text
    if not price:

        page_text = soup.get_text(" ", strip=True)

        match = re.search(
            r"₹\s*[\d,]+(?:\.\d{2})?",
            page_text
        )

        if match:
            price = match.group(0)

    # --------------------------------------------------------
    # DESCRIPTION
    # --------------------------------------------------------

    description = ""

    meta_description = soup.find(
        "meta",
        attrs={"name": "description"}
    )

    if meta_description:

        description = meta_description.get(
            "content", ""
        ).strip()

    # --------------------------------------------------------
    # IMAGE
    # --------------------------------------------------------

    image = ""

    # First preference: Open Graph image
    og_image = soup.find(
        "meta",
        property="og:image"
    )

    if og_image:

        image = og_image.get("content", "").strip()

    # Fallback: product images
    if not image:

        for img in soup.find_all("img"):

            src = (
                img.get("src")
                or img.get("data-src")
                or img.get("data-original")
            )

            if src:

                image = src
                break

    # Normalize image URL
    if image.startswith("//"):

        image = "https:" + image

    elif image.startswith("/"):

        image = BASE_URL + image

    # --------------------------------------------------------
    # RETURN DATA
    # --------------------------------------------------------

    return {
        "product_id": product_id,
        "name": name,
        "collection": "Food",
        "description": description,
        "price": price,
        "image": image,
        "product_url": url,
    }


# ============================================================
# MAIN SCRAPER
# ============================================================

def main():

    print("=" * 60)
    print("ATOMY INDIA - FOOD PRODUCT SCRAPER")
    print("=" * 60)

    # Fetch category page
    print("\nFetching Food category page...")

    soup = get_soup(CATEGORY_URL)

    # Extract product links
    product_links = extract_product_links(soup)

    print(f"\nFound {len(product_links)} product links")

    products = []

    # Scrape individual product pages
    for index, url in enumerate(product_links, start=1):

        print("\n" + "-" * 50)
        print(f"[{index}/{len(product_links)}]")
        print(f"URL: {url}")

        try:

            product = extract_product_details(url)

            print(f"Product: {product['name']}")
            print(f"Price: {product['price']}")
            print(f"ID: {product['product_id']}")

            products.append(product)

            # Avoid sending requests too quickly
            time.sleep(1)

        except Exception as error:

            print(f"ERROR: {error}")

    # ========================================================
    # SAVE CSV
    # ========================================================

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "product_id",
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
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(products)

    # ========================================================
    # SUMMARY
    # ========================================================

    print("\n")
    print("=" * 60)
    print("SCRAPING COMPLETED")
    print("=" * 60)

    print(f"Total products scraped: {len(products)}")

    print(f"\nCSV saved at:")
    print(OUTPUT_FILE)

    print("\nProducts scraped:")

    for product in products:

        print(
            f"- {product['name']} "
            f"| {product['price']} "
            f"| {product['product_id']}"
        )


# ============================================================
# EXECUTION
# ============================================================

if __name__ == "__main__":
    main()
