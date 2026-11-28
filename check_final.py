
import csv
from collections import Counter

with open("data/products_final.csv", encoding="utf-8") as file:
    products = list(csv.DictReader(file))

print("TOTAL PRODUCTS:", len(products))

print("\nPRODUCTS BY CATEGORY:")
counts = Counter(p["collection"] for p in products)

for category, count in counts.items():
    print(f"{category}: {count}")

print("\nSPECIAL SET PRODUCTS:")
for p in products:
    if p["collection"] == "Special Set":
        print("-", p["name"], "| ₹", p["price"])

print("\nPRODUCTS WITH EMPTY DESCRIPTIONS:")
for p in products:
    if not p["description"].strip():
        print("-", p["name"])
