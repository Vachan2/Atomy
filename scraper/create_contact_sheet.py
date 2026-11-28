import os
import re
import pandas as pd
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CSV_PATH = os.path.join(BASE_DIR, "data", "products_final.csv")
IMAGE_DIR = os.path.join(BASE_DIR, "images", "products_selected")
OUTPUT_DIR = os.path.join(BASE_DIR, "output", "contact_sheets")

os.makedirs(OUTPUT_DIR, exist_ok=True)

OUTPUT_PDF = os.path.join(OUTPUT_DIR, "product_image_review.pdf")

# Load products
df = pd.read_csv(CSV_PATH)

# Exclude unwanted product
df = df[~df["name"].str.contains("360 Degree Health Combo", case=False, na=False)]

# Extract product ID from product URL
def extract_product_id(url):
    match = re.search(r"(D\d{5})", str(url))
    return match.group(1) if match else None

# PDF setup
PAGE_WIDTH, PAGE_HEIGHT = landscape(A4)

c = canvas.Canvas(OUTPUT_PDF, pagesize=landscape(A4))

# Layout
MARGIN = 25
COLS = 4
ROWS = 4

GAP_X = 12
GAP_Y = 12

CELL_WIDTH = (
    PAGE_WIDTH - 2 * MARGIN - (COLS - 1) * GAP_X
) / COLS

CELL_HEIGHT = (
    PAGE_HEIGHT - 2 * MARGIN - (ROWS - 1) * GAP_Y
) / ROWS

THUMB_WIDTH = 150
THUMB_HEIGHT = 95

products = df.to_dict("records")

print(f"Products loaded: {len(products)}")

for page_start in range(0, len(products), COLS * ROWS):

    page_products = products[page_start:page_start + COLS * ROWS]

    # Page title
    c.setFont("Helvetica-Bold", 16)
    c.drawString(
        MARGIN,
        PAGE_HEIGHT - 20,
        f"Atomy Product Image Review | Page {page_start // 16 + 1}"
    )

    for index, product in enumerate(page_products):

        row = index // COLS
        col = index % COLS

        x = MARGIN + col * (CELL_WIDTH + GAP_X)

        y = PAGE_HEIGHT - MARGIN - 30 - (row + 1) * CELL_HEIGHT

        product_id = extract_product_id(product.get("product_url", ""))

        image_path = os.path.join(
            IMAGE_DIR,
            product_id,
            f"{product_id}.jpg"
        )

        # Draw cell border
        c.setStrokeColorRGB(0.8, 0.8, 0.8)
        c.rect(
            x,
            y,
            CELL_WIDTH,
            CELL_HEIGHT,
            stroke=1,
            fill=0
        )

        # Product image
        if os.path.exists(image_path):

            try:
                img = Image.open(image_path)
                img.thumbnail((THUMB_WIDTH, THUMB_HEIGHT))

                img_width, img_height = img.size

                image_x = x + (CELL_WIDTH - img_width) / 2
                image_y = y + CELL_HEIGHT - img_height - 10

                c.drawImage(
                    ImageReader(img),
                    image_x,
                    image_y,
                    width=img_width,
                    height=img_height,
                    preserveAspectRatio=True,
                    mask="auto"
                )

            except Exception as e:
                print(f"Image error: {product_id}: {e}")

                c.setFont("Helvetica", 10)
                c.drawString(x + 10, y + CELL_HEIGHT / 2, "Image error")

        else:
            c.setFont("Helvetica-Bold", 10)
            c.drawString(x + 10, y + CELL_HEIGHT / 2, "IMAGE MISSING")

            print(f"Missing image: {product_id}")

        # Product ID
        c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(
            x + CELL_WIDTH / 2,
            y + 25,
            product_id or "UNKNOWN ID"
        )

        # Product name
        product_name = str(product.get("name", ""))

        c.setFont("Helvetica", 8)

        # Wrap long product names
        max_chars = 38

        if len(product_name) > max_chars:
            product_name = product_name[:max_chars - 3] + "..."

        c.drawCentredString(
            x + CELL_WIDTH / 2,
            y + 12,
            product_name
        )

    c.showPage()

c.save()

print("\nContact sheet generated successfully!")
print(f"Location: {OUTPUT_PDF}")
print(f"Total products reviewed: {len(products)}")