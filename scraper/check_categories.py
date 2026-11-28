
from pathlib import Path
from bs4 import BeautifulSoup
import re

BASE_DIR = Path(__file__).resolve().parent.parent
HTML_DIR = BASE_DIR / "data" / "raw_pages"

for html_file in sorted(HTML_DIR.glob("*.html")):
    soup = BeautifulSoup(
        html_file.read_text(encoding="utf-8"),
        "html.parser"
    )

    product_ids = []

    for img in soup.select('img[src*="/goods/"]'):
        card = img.find_parent("li")

        if not card:
            continue

        link = card.select_one('a[href*="/product/"]')

        if not link:
            continue

        match = re.search(
            r"/product/([^/?]+)",
            link.get("href", "")
        )

        if match and match.group(1) not in product_ids:
            product_ids.append(match.group(1))

    print(f"\n{html_file.stem} ({len(product_ids)} products)")
    print(", ".join(product_ids))
