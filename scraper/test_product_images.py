
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from pathlib import Path

BASE_URL = "https://in.atomy.com"
PRODUCT_URL = f"{BASE_URL}/product/D00281"

headers = {"User-Agent": "Mozilla/5.0"}

response = requests.get(PRODUCT_URL, headers=headers, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

print("PRODUCT IMAGE URLS\n")

seen = set()

for img in soup.find_all("img"):
    for attr in ["src", "data-src", "data-original"]:
        value = img.get(attr)

        if value:
            url = urljoin(BASE_URL, value)

            if "/goods/" in url and url not in seen:
                seen.add(url)

                try:
                    image_response = requests.get(
                        url, headers=headers, timeout=30
                    )
                    image_response.raise_for_status()

                    from PIL import Image
                    from io import BytesIO

                    image = Image.open(BytesIO(image_response.content))

                    print("URL:", url)
                    print("Dimensions:", image.size)
                    print("-" * 60)

                except Exception as error:
                    print("Could not inspect:", url, error)
