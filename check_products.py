
import csv
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

csv_file = BASE_DIR / "data" / "products.csv"

collection_counts = Counter()
missing_images = []

with open(csv_file, encoding="utf-8") as file:
    reader = csv.DictReader(file)

    products = list(reader)

for product in products:
    collections = product["collection"].split(" | ")

    for collection in collections:
        collection_counts[collection] += 1

    image_path = BASE_DIR / product["image"]

    if not image_path.exists():
        missing_images.append(product["name"])

print("\nPRODUCT SUMMARY")
print("-" * 40)

print("Unique products:", len(products))

print("\nProducts by collection:")

for collection, count in collection_counts.items():
    print(f"{collection}: {count}")

print("\nMissing images:", len(missing_images))

for name in missing_images[:10]:
    print("-", name)
