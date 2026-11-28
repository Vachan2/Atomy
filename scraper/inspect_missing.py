
import re
import requests
from bs4 import BeautifulSoup

product_id = "D00279"
url = f"https://in.atomy.com/product/{product_id}"

response = requests.get(
    url,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=30
)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

print("PRODUCT:", product_id)
print("PAGE TITLE:", soup.title.get_text(strip=True) if soup.title else "Not found")

print("\n--- PRODUCT IMAGE REFERENCES ---")

found = set()

for tag in soup.find_all(["img", "source"]):
    for attr in ["src", "data-src", "data-original", "srcset"]:
        value = tag.get(attr)

        if value and product_id in value:
            found.add(value)

for match in re.findall(
    rf"""[^"' \n<>]*{product_id}[^"' \n<>]*\.(?:jpg|jpeg|png|webp)[^"' \n<>]*""",
    response.text,
    re.IGNORECASE
):
    found.add(match)

for image in sorted(found):
    print(image)

print("\n--- MAIN IMAGE METADATA ---")

for meta in soup.find_all("meta"):
    if meta.get("property") in ["og:image", "og:image:url"]:
        print(meta.get("content"))

print("\n--- PAGE IMAGE COUNT ---")
print("References found:", len(found))
