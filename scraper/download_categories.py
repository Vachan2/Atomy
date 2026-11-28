
import requests
from pathlib import Path
from bs4 import BeautifulSoup
import re

BASE_DIR = Path(__file__).resolve().parent.parent
HTML_DIR = BASE_DIR / "data" / "raw_pages"

HTML_DIR.mkdir(parents=True, exist_ok=True)

COLLECTIONS = {
    "Absolute Series": (
        "https://in.atomy.com/category?dispCtgNo=2511004246&sortType=POPULAR",
        "absolute_series.html"
    ),
    "Skin Care": (
        "https://in.atomy.com/category?dispCtgNo=2511004245&sortType=POPULAR",
        "skin_care.html"
    ),
    "Makeup": (
        "https://in.atomy.com/category?dispCtgNo=2511004244&sortType=POPULAR",
        "makeup.html"
    ),
    "Personal Care": (
        "https://in.atomy.com/category?dispCtgNo=2510004175&sortType=POPULAR",
        "personal_care.html"
    ),
    "Oral Care": (
        "https://in.atomy.com/category?dispCtgNo=2511004261&sortType=POPULAR",
        "oral_care.html"
    ),
    "Hair Care": (
        "https://in.atomy.com/category?dispCtgNo=2511004260&sortType=POPULAR",
        "hair_care.html"
    ),
    "Lip Care": (
        "https://in.atomy.com/category?dispCtgNo=2511004258&sortType=POPULAR",
        "lip_care.html"
    ),
    "Special Set": (
        "https://in.atomy.com/category?dispCtgNo=2511004255&sortType=ATOMY_RECOMMEND",
        "special_set.html"
    ),
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9"
}


def download_categories():
    session = requests.Session()
    session.headers.update(HEADERS)

    for collection, (url, filename) in COLLECTIONS.items():
        print(f"\nDownloading: {collection}")

        try:
            response = session.get(url, timeout=30)
            response.raise_for_status()

            html_path = HTML_DIR / filename
            html_path.write_text(
                response.text,
                encoding="utf-8"
            )

            soup = BeautifulSoup(response.text, "html.parser")

            title = soup.title.get_text(strip=True) if soup.title else "No title"

            product_ids = []

            for link in soup.select('a[href*="/product/"]'):
                match = re.search(
                    r"/product/([^/?]+)",
                    link.get("href", "")
                )

                if match and match.group(1) not in product_ids:
                    product_ids.append(match.group(1))

            print(f"  Status: {response.status_code}")
            print(f"  Final URL: {response.url}")
            print(f"  Page title: {title}")
            print(f"  Product links found: {len(product_ids)}")
            print(f"  First 5 IDs: {product_ids[:5]}")
            print(f"  Saved: {filename}")

        except requests.RequestException as error:
            print(f"  ERROR: {error}")

    print("\nCategory download completed.")


if __name__ == "__main__":
    download_categories()
