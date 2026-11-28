
import csv
import re
import html
import requests

from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, urlunparse
from io import BytesIO
from PIL import Image


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

CSV_FILES = [
    BASE_DIR / "data" / "products_final.csv",
    BASE_DIR / "data" / "health_products.csv",
    BASE_DIR / "data" / "food_products.csv",
]

# One selected image per product
IMAGE_DIR = BASE_DIR / "images" / "products_selected"

BASE_URL = "https://in.atomy.com"
IMAGE_BASE = "https://image.atomy.com/IN"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

EXCLUDED_PRODUCTS = [
    "Atomy 360 Degree Health Combo*",
]

MIN_IMAGE_SIZE = 1000


# ============================================================
# URL CLEANING
# ============================================================

def clean_url(url):

    """Normalize image URLs and remove thumbnail sizing parameters."""

    url = html.unescape(url).replace("\\/", "/")
    url = url.strip("\"' ")

    if url.startswith("//"):
        url = "https:" + url
    else:
        url = urljoin(BASE_URL, url)

    parsed = urlparse(url)

    return urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        "",
        "",
        ""
    ))


# ============================================================
# PRODUCT IMAGE VALIDATION
# ============================================================

def is_product_image(url, product_id):

    """Check whether an image belongs to the current product."""

    return (
        f"/goods/{product_id}/{product_id}_" in url
        or f"/goods/{product_id}/org/" in url
    ) and "/editor/" not in url


# ============================================================
# IMAGE CANDIDATE EXTRACTION
# ============================================================

def get_image_candidates(soup, page_html, product_id):

    candidates = set()
    main_image = None

    # --------------------------------------------------------
    # 1. Images from <img> elements
    # --------------------------------------------------------

    for img in soup.find_all("img"):

        for attr in [
            "src",
            "data-src",
            "data-original",
            "data-lazy-src"
        ]:

            value = img.get(attr)

            if not value:
                continue

            url = clean_url(value)

            if is_product_image(url, product_id):
                candidates.add(url)

    # --------------------------------------------------------
    # 2. Images from <source> elements
    # --------------------------------------------------------

    for source in soup.find_all("source"):

        for attr in ["src", "srcset"]:

            value = source.get(attr)

            if not value:
                continue

            for part in value.split(","):

                image_part = part.strip().split(" ")[0]

                if not image_part:
                    continue

                url = clean_url(image_part)

                if is_product_image(url, product_id):
                    candidates.add(url)

    # --------------------------------------------------------
    # 3. Images embedded inside JavaScript / HTML
    # --------------------------------------------------------

    raw_html = html.unescape(page_html).replace("\\/", "/")

    pattern = (
        rf"""(?:https?:)?//[^"'\\\s<>]+/goods/{product_id}/"""
        rf"""(?:{product_id}_|org/)[^"'\\\s<>]+"""
        rf"""|/goods/{product_id}/(?:{product_id}_|org/)[^"'\\\s<>]+"""
    )

    matches = re.findall(
        pattern,
        raw_html,
        re.IGNORECASE
    )

    for match in matches:

        url = clean_url(match)

        if is_product_image(url, product_id):
            candidates.add(url)

    # --------------------------------------------------------
    # 4. Open Graph main image fallback
    # --------------------------------------------------------

    og_image = soup.find(
        "meta",
        property="og:image"
    )

    if og_image and og_image.get("content"):

        main_image = clean_url(
            og_image["content"]
        )

    # --------------------------------------------------------
    # 5. Sort candidates intelligently
    # --------------------------------------------------------

    def image_order(url):

        filename = urlparse(url).path.split("/")[-1]

        # Standard Atomy image naming
        standard_match = re.search(
            rf"{product_id}_(\d+)",
            filename
        )

        if standard_match:

            number = int(standard_match.group(1))

            if number == 0:
                return (0, filename)

            if number == 1:
                return (1, filename)

            return (2, number, filename)

        # /org/ image format
        org_match = re.search(
            r"/org/(\d+)/",
            url
        )

        if org_match:

            org_number = int(org_match.group(1))

            return (3, org_number, filename)

        return (4, filename)

    ordered = sorted(
        candidates,
        key=image_order
    )

    # Add OG image as last fallback
    if main_image and main_image not in ordered:
        ordered.append(main_image)

    # --------------------------------------------------------
    # 6. Last-resort standard image URLs
    # --------------------------------------------------------

    if not ordered:

        ordered.extend([
            f"{IMAGE_BASE}/goods/{product_id}/{product_id}_00.jpg",
            f"{IMAGE_BASE}/goods/{product_id}/{product_id}_01.jpg",
            f"{IMAGE_BASE}/goods/{product_id}/{product_id}_00.png",
            f"{IMAGE_BASE}/goods/{product_id}/{product_id}_01.png",
            f"{IMAGE_BASE}/goods/{product_id}/{product_id}_00.webp",
            f"{IMAGE_BASE}/goods/{product_id}/{product_id}_01.webp",
        ])

    return ordered


# ============================================================
# CHECK EXISTING IMAGE
# ============================================================

def existing_image_is_valid(product_id):

    """Avoid redownloading images that already exist and are valid."""

    output_path = (
        IMAGE_DIR
        / product_id
        / f"{product_id}.jpg"
    )

    if not output_path.exists():
        return False

    try:

        image = Image.open(output_path)

        width, height = image.size

        if width >= MIN_IMAGE_SIZE and height >= MIN_IMAGE_SIZE:

            image.verify()

            return True

    except Exception:

        return False

    return False


# ============================================================
# SAVE BEST IMAGE
# ============================================================

def save_best_image(
    session,
    product,
    product_id,
    candidates
):

    product_folder = IMAGE_DIR / product_id

    product_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        product_folder
        / f"{product_id}.jpg"
    )

    for image_url in candidates:

        try:

            response = session.get(
                image_url,
                timeout=30
            )

            response.raise_for_status()

            image = Image.open(
                BytesIO(response.content)
            )

            image.load()

            width, height = image.size

            # Require high-resolution image
            if width < MIN_IMAGE_SIZE or height < MIN_IMAGE_SIZE:

                print(
                    f"  Skipped small image: "
                    f"{width}x{height}"
                )

                continue

            # Convert to consistent high-quality JPEG
            image.convert("RGB").save(
                output_path,
                "JPEG",
                quality=95,
                optimize=True
            )

            print(
                f"  SELECTED: {output_path.name} "
                f"({width}x{height})"
            )

            print(
                f"  Source: {image_url}"
            )

            return True

        except Exception as error:

            print(
                f"  Image candidate failed: "
                f"{error}"
            )

            continue

    print(
        f"  No suitable image found: "
        f"{product['name']}"
    )

    return False


# ============================================================
# DOWNLOAD PRODUCT IMAGE
# ============================================================

def download_product_image(session, product):

    product_id = (
        product["product_url"]
        .rstrip("/")
        .split("/")[-1]
    )

    if not re.fullmatch(r"D\d+", product_id):

        print(
            f"Skipping invalid product ID: "
            f"{product_id}"
        )

        return False

    # --------------------------------------------------------
    # Skip valid images already downloaded
    # --------------------------------------------------------

    if existing_image_is_valid(product_id):

        print(
            f"  ALREADY EXISTS - Skipping: "
            f"{product_id}.jpg"
        )

        return True

    product_url = (
        f"{BASE_URL}/product/{product_id}"
    )

    try:

        response = session.get(
            product_url,
            timeout=30
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        candidates = get_image_candidates(
            soup,
            response.text,
            product_id
        )

        print(
            f"  Image candidates found: "
            f"{len(candidates)}"
        )

        return save_best_image(
            session,
            product,
            product_id,
            candidates
        )

    except Exception as error:

        print(
            f"Failed: {product['name']} - {error}"
        )

        return False


# ============================================================
# LOAD PRODUCTS FROM ALL CSV FILES
# ============================================================

def load_all_products():

    all_products = []

    for csv_file in CSV_FILES:

        if not csv_file.exists():

            print(
                f"\nWARNING: CSV not found:"
                f"\n{csv_file}"
            )

            continue

        print(
            f"\nLoading: {csv_file.name}"
        )

        with open(
            csv_file,
            encoding="utf-8-sig"
        ) as file:

            products = list(
                csv.DictReader(file)
            )

        print(
            f"Products found: {len(products)}"
        )

        all_products.extend(products)

    # --------------------------------------------------------
    # Exclude unwanted products
    # --------------------------------------------------------

    filtered_products = []

    for product in all_products:

        name = product.get(
            "name", ""
        ).strip()

        excluded = any(
            excluded_name.lower() in name.lower()
            for excluded_name in EXCLUDED_PRODUCTS
        )

        if excluded:

            print(
                f"EXCLUDED: {name}"
            )

            continue

        filtered_products.append(product)

    # --------------------------------------------------------
    # Remove duplicate product IDs
    # --------------------------------------------------------

    unique_products = {}

    for product in filtered_products:

        product_url = product.get(
            "product_url", ""
        ).strip()

        product_id = (
            product_url
            .rstrip("/")
            .split("/")[-1]
        )

        if product_id:

            if product_id not in unique_products:

                unique_products[product_id] = product

    return list(
        unique_products.values()
    )


# ============================================================
# MAIN
# ============================================================

def main():

    IMAGE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    products = load_all_products()

    print("\n" + "=" * 55)

    print(
        f"TOTAL UNIQUE PRODUCTS TO PROCESS: "
        f"{len(products)}"
    )

    print(
        f"Image folder: {IMAGE_DIR}"
    )

    print("=" * 55)

    session = requests.Session()

    session.headers.update(
        HEADERS
    )

    successful = 0
    failed = []

    skipped_existing = 0

    for number, product in enumerate(
        products,
        start=1
    ):

        print(
            f"\n[{number}/{len(products)}] "
            f"{product['name']}"
        )

        product_id = (
            product["product_url"]
            .rstrip("/")
            .split("/")[-1]
        )

        if existing_image_is_valid(product_id):

            skipped_existing += 1

            print(
                f"  EXISTING IMAGE - Skipped"
            )

            successful += 1

            continue

        if download_product_image(
            session,
            product
        ):

            successful += 1

        else:

            failed.append(
                product["name"]
            )

    # ========================================================
    # FINAL REPORT
    # ========================================================

    print("\n")
    print("=" * 55)

    print(
        "IMAGE SELECTION COMPLETED"
    )

    print("=" * 55)

    print(
        f"Total unique products: "
        f"{len(products)}"
    )

    print(
        f"Successful: {successful}"
    )

    print(
        f"Already existing: "
        f"{skipped_existing}"
    )

    print(
        f"Failed: {len(failed)}"
    )

    if failed:

        print(
            "\nProducts still needing manual attention:"
        )

        for name in failed:

            print(
                f"- {name}"
            )

    print(
        f"\nImages saved in:\n{IMAGE_DIR}"
    )


# ============================================================
# EXECUTION
# ============================================================

if __name__ == "__main__":

    main()
