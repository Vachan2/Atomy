import csv
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = BASE_DIR / "data" / "products_booklet_final.csv"
IMAGE_DIR = BASE_DIR / "images" / "products_selected"

OUTPUT_FILE = BASE_DIR / "output" / "atomy_catalogue.pdf"


# ============================================================
# DESIGN
# ============================================================

BLUE = colors.HexColor("#164A8A")
DARK_BLUE = colors.HexColor("#0B2F5B")
LIGHT_BLUE = colors.HexColor("#EAF2FA")
BORDER = colors.HexColor("#D5DDE7")
TEXT = colors.HexColor("#222222")
GREY = colors.HexColor("#666666")
WHITE = colors.white

PAGE_WIDTH, PAGE_HEIGHT = A4

MARGIN = 15 * mm


# ============================================================
# PRODUCT DATA
# ============================================================

def load_products():
    with open(DATA_FILE, "r", encoding="utf-8-sig", newline="") as file:
        products = list(csv.DictReader(file))

    # Exclude unwanted product
    products = [
        p for p in products
        if "360 degree health combo" not in p.get("name", "").lower()
    ]

    return products


def extract_product_id(product):
    url = product.get("product_url", "")

    match = re.search(r"(D\d{5})", str(url))

    if match:
        return match.group(1)

    return None


def get_image_path(product):
    # User-requested replacement images for specific products.
    name = product.get("name", "").lower()
    replacements_dir = BASE_DIR / "images" / "replacements"
    replacement_rules = [
        (["absolute skincare set", "absolute skin care set"], "005_absolute_skincare_set.jpg"),
        (["fame skincare set", "fame skin care set"], "025_fame_skincare_set.jpg"),
        (["atomy air pact", "air pact #21", "air pact 21"], "042_atomy_air_pact_21.jpg"),
        (["root vital hair care set", "root vital haircare set"], "058_root_vital_hair_care_set.jpg"),
    ]
    for keywords, filename in replacement_rules:
        if any(keyword in name for keyword in keywords):
            replacement = replacements_dir / filename
            if replacement.exists():
                return replacement

    product_id = extract_product_id(product)
    if not product_id:
        return None

    path = IMAGE_DIR / product_id / f"{product_id}.jpg"
    if path.exists():
        return path
    return None


# ============================================================
# CATEGORY MAPPING
# ============================================================

def get_category(product):
    collection = product.get("collection", "").lower()
    name = product.get("name", "").lower()

    if "health" in collection or any(w in name for w in ["hemo him", "omega", "spirulina", "moringa", "noni", "milk thistle", "shilajit", "nutraceutical", "alaska e"]):
        return "Health Supplements"
    if "food" in collection or any(w in name for w in ["pu'er tea", "pomegranate mixed fruit jelly", "cafe arabica"]):
        return "Food"
    if "special set" in collection:
        return "Special Set"
    if "oral care" in collection:
        return "Oral Care"
    if "hair & body" in collection or "hair and body" in collection:
        return "Hair & Body"
    if "lip care" in collection:
        return "Lip Care"
    if "makeup" in collection:
        return "Makeup"
    if "skin care" in collection:
        return "Skin Care"
    if "absolute series" in collection:
        return "Absolute Series"
    if any(word in name for word in ["tooth", "oral", "toothpaste"]):
        return "Oral Care"
    if any(word in name for word in ["shampoo", "hair", "body wash"]):
        return "Hair & Body"
    if any(word in name for word in ["lip", "lipstick"]):
        return "Lip Care"
    return "Other"


CATEGORY_ORDER = [
    "Absolute Series", "Skin Care", "Makeup", "Oral Care", "Hair & Body",
    "Lip Care", "Special Set", "Health Supplements", "Food", "Other",
]

CATEGORY_GROUPS = {
    "Absolute Series": "BEAUTY", "Skin Care": "BEAUTY", "Makeup": "BEAUTY",
    "Oral Care": "PERSONAL CARE", "Hair & Body": "PERSONAL CARE", "Lip Care": "PERSONAL CARE",
    "Special Set": "SPECIAL SETS", "Health Supplements": "HEALTH", "Food": "FOOD", "Other": "OTHER",
}


def group_products(products):

    grouped = {}

    for product in products:
        category = get_category(product)

        grouped.setdefault(category, []).append(product)

    return grouped


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def draw_header(pdf, title, subtitle=None):

    pdf.setFillColor(BLUE)

    pdf.rect(
        0,
        PAGE_HEIGHT - 12 * mm,
        PAGE_WIDTH,
        12 * mm,
        fill=1,
        stroke=0
    )

    pdf.setFillColor(WHITE)
    pdf.setFont("Helvetica-Bold", 10)

    pdf.drawString(
        MARGIN,
        PAGE_HEIGHT - 8 * mm,
        "ATOMY"
    )

    pdf.setFillColor(DARK_BLUE)
    pdf.setFont("Helvetica-Bold", 18)

    pdf.drawString(
        MARGIN,
        PAGE_HEIGHT - 27 * mm,
        title
    )

    if subtitle:
        pdf.setFillColor(GREY)
        pdf.setFont("Helvetica", 9)

        pdf.drawString(
            MARGIN,
            PAGE_HEIGHT - 34 * mm,
            subtitle
        )


def draw_footer(pdf, page_number):

    pdf.setStrokeColor(BORDER)

    pdf.line(
        MARGIN,
        10 * mm,
        PAGE_WIDTH - MARGIN,
        10 * mm
    )

    pdf.setFillColor(GREY)
    pdf.setFont("Helvetica", 8)

    pdf.drawString(
        MARGIN,
        6 * mm,
        "Atomy"
    )

    pdf.drawRightString(
        PAGE_WIDTH - MARGIN,
        6 * mm,
        f"Page {page_number}"
    )


def draw_wrapped_text(pdf, text, x, y, max_width, font="Helvetica", size=9, leading=11):

    pdf.setFont(font, size)

    words = str(text).split()
    lines = []
    current_line = ""

    for word in words:

        test_line = f"{current_line} {word}".strip()

        if pdf.stringWidth(test_line, font, size) <= max_width:
            current_line = test_line

        else:
            if current_line:
                lines.append(current_line)

            current_line = word

    if current_line:
        lines.append(current_line)

    for line in lines:
        pdf.drawString(x, y, line)
        y -= leading

    return y


def draw_checkbox(pdf, x, y, size=5 * mm):

    pdf.setStrokeColor(TEXT)
    pdf.setLineWidth(0.8)

    pdf.rect(
        x,
        y,
        size,
        size,
        fill=0,
        stroke=1
    )


def draw_product_image(pdf, image_path, x, y, width, height):

    if not image_path:
        return

    try:

        image = ImageReader(str(image_path))

        image_width, image_height = image.getSize()

        scale = min(
            width / image_width,
            height / image_height
        )

        final_width = image_width * scale
        final_height = image_height * scale

        image_x = x + (width - final_width) / 2
        image_y = y + (height - final_height) / 2

        pdf.drawImage(
            image,
            image_x,
            image_y,
            width=final_width,
            height=final_height,
            preserveAspectRatio=True,
            mask="auto"
        )

    except Exception as error:
        print(f"Image error: {image_path}: {error}")


def draw_limited_wrapped_text(pdf, text, x, y, max_width, font="Helvetica", size=7, leading=8, max_lines=3):
    """Draw at most max_lines of wrapped text, with a single ellipsis if truncated."""
    pdf.setFont(font, size)
    words = str(text).strip().split()
    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()
        if pdf.stringWidth(candidate, font, size) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
            if len(lines) == max_lines:
                break

    if current and len(lines) < max_lines:
        lines.append(current)

    if len(lines) == max_lines:
        last = lines[-1]
        while pdf.stringWidth(last + "…", font, size) > max_width and len(last) > 1:
            last = last[:-1]
        if last != lines[-1]:
            lines[-1] = last.rstrip() + "…"

    for line in lines:
        pdf.drawString(x, y, line)
        y -= leading

    return y


def format_catalogue_price(product):
    """Remove embedded currency glyphs and return the unchanged numeric amount."""
    raw = str(product.get("price", "")).strip()
    if not raw:
        return ""

    raw = raw.replace("₹", "").replace("□", "").replace("�", "").strip()
    for prefix in ("Rs.", "Rs", "INR"):
        if raw.upper().startswith(prefix.upper()):
            raw = raw[len(prefix):].strip()

    return raw


# ============================================================
# ORDER FORM PAGE
# ============================================================

def generate_order_form(pdf, page_number):

    draw_header(
        pdf,
        "PRODUCT ORDER FORM",
        "Fill in your details and select the products you wish to order."
    )

    y = PAGE_HEIGHT - 48 * mm

    # Customer details section
    pdf.setFillColor(LIGHT_BLUE)

    pdf.roundRect(
        MARGIN,
        y - 42 * mm,
        PAGE_WIDTH - 2 * MARGIN,
        42 * mm,
        4 * mm,
        fill=1,
        stroke=0
    )

    pdf.setFillColor(DARK_BLUE)
    pdf.setFont("Helvetica-Bold", 11)

    pdf.drawString(
        MARGIN + 5 * mm,
        y - 8 * mm,
        "CUSTOMER DETAILS"
    )

    pdf.setFillColor(TEXT)
    pdf.setFont("Helvetica", 10)

    fields = [
        ("Name:",  y - 17 * mm),
        ("Phone:", y - 27 * mm),
        ("Address:", y - 37 * mm),
    ]

    for label, field_y in fields:

        pdf.drawString(
            MARGIN + 5 * mm,
            field_y,
            label
        )

        pdf.line(
            MARGIN + 25 * mm,
            field_y - 1 * mm,
            PAGE_WIDTH - MARGIN - 5 * mm,
            field_y - 1 * mm
        )

    # Referral details
    y -= 52 * mm

    pdf.setFont("Helvetica", 10)

    pdf.drawString(
        MARGIN,
        y,
        "Referred by:"
    )

    pdf.line(
        MARGIN + 28 * mm,
        y - 1 * mm,
        PAGE_WIDTH - MARGIN,
        y - 1 * mm
    )

    y -= 12 * mm

    pdf.drawString(
        MARGIN,
        y,
        "Order taken by:"
    )

    pdf.line(
        MARGIN + 32 * mm,
        y - 1 * mm,
        PAGE_WIDTH - MARGIN,
        y - 1 * mm
    )

    # Instructions
    y -= 20 * mm

    pdf.setFillColor(BLUE)
    pdf.setFont("Helvetica-Bold", 12)

    pdf.drawString(
        MARGIN,
        y,
        "HOW TO ORDER"
    )

    y -= 8 * mm

    instructions = [
        "1. Tick the products you wish to purchase.",
        "2. Enter the required quantity.",
        "3. Check the prices and complete the customer details.",
    ]

    pdf.setFillColor(TEXT)
    pdf.setFont("Helvetica", 9)

    for instruction in instructions:

        pdf.drawString(
            MARGIN,
            y,
            instruction
        )

        y -= 6 * mm

    # Legend
    y -= 5 * mm

    draw_checkbox(
        pdf,
        MARGIN,
        y
    )

    pdf.setFont("Helvetica", 9)

    pdf.drawString(
        MARGIN + 8 * mm,
        y + 1 * mm,
        "Select product"
    )

    pdf.drawString(
        MARGIN + 45 * mm,
        y + 1 * mm,
        "Qty: __________"
    )

    draw_footer(pdf, page_number)

    pdf.showPage()


# ============================================================
# CATEGORY PAGE
# ============================================================

def draw_category_heading(pdf, category, group, page_number):
    """Minimal catalogue-page heading: brand strip + category only."""
    pdf.setFillColor(BLUE)
    pdf.rect(0, PAGE_HEIGHT - 12 * mm, PAGE_WIDTH, 12 * mm, fill=1, stroke=0)
    pdf.setFillColor(WHITE)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(MARGIN, PAGE_HEIGHT - 8 * mm, "ATOMY")

    # No PRODUCT CATALOGUE title and no CONTINUED label.
    pdf.setFillColor(DARK_BLUE)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(MARGIN, PAGE_HEIGHT - 23 * mm, category.upper())

    draw_footer(pdf, page_number)


# ============================================================
# PRODUCT CARD
# ============================================================

def draw_product_card(pdf, product, product_number, x, y, card_width, card_height):
    pdf.setStrokeColor(BORDER)
    pdf.setLineWidth(0.7)
    pdf.roundRect(x, y, card_width, card_height, 2.5 * mm, fill=0, stroke=1)

    padding = 3 * mm
    content_width = card_width - 2 * padding

    # Sequential catalogue number at the top-left corner of each card.
    pdf.setFillColor(DARK_BLUE)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(x + padding, y + card_height - 4 * mm, f"{product_number:03d}")

    # Large image zone: preserve aspect ratio and use the available card space.
    image_bottom = y + 36 * mm
    image_top = y + card_height - 9 * mm
    image_height = max(25 * mm, image_top - image_bottom)
    image_width = content_width
    draw_product_image(
        pdf,
        get_image_path(product),
        x + padding,
        image_bottom,
        image_width,
        image_height,
    )

    # Product name, kept to two clean lines and placed below the image.
    name = product.get("name", "").strip()
    pdf.setFillColor(TEXT)
    draw_limited_wrapped_text(
        pdf,
        name,
        x + padding,
        y + 27 * mm,
        content_width,
        font="Helvetica-Bold",
        size=7.2,
        leading=8,
        max_lines=2,
    )

    # Short description, limited to three readable lines.
    description = product.get("description", "").strip()
    pdf.setFillColor(GREY)
    draw_limited_wrapped_text(
        pdf,
        description,
        x + padding,
        y + 20 * mm,
        content_width,
        font="Helvetica",
        size=6.2,
        leading=7,
        max_lines=3,
    )

    # Price stays aligned at the bottom of the card.
    pdf.setFillColor(BLUE)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(x + padding, y + 5 * mm,
                   f"Rs. {format_catalogue_price(product)}")


# ============================================================
# DECORATIVE COVER
# ============================================================

def generate_cover(pdf, page_number=1):
    # Clean, elegant Atomy-inspired cover with subtle geometric decoration.
    pdf.setFillColor(WHITE)
    pdf.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)

    # Decorative blue bands and circles
    pdf.setFillColor(LIGHT_BLUE)
    pdf.circle(PAGE_WIDTH + 18 * mm, PAGE_HEIGHT - 25 * mm, 75 * mm, fill=1, stroke=0)
    pdf.setFillColor(BLUE)
    pdf.circle(PAGE_WIDTH + 12 * mm, PAGE_HEIGHT - 18 * mm, 48 * mm, fill=1, stroke=0)
    pdf.setFillColor(DARK_BLUE)
    pdf.circle(PAGE_WIDTH + 8 * mm, PAGE_HEIGHT - 12 * mm, 28 * mm, fill=1, stroke=0)

    pdf.setFillColor(BLUE)
    pdf.rect(0, 0, PAGE_WIDTH, 13 * mm, fill=1, stroke=0)
    pdf.setFillColor(LIGHT_BLUE)
    pdf.rect(0, 13 * mm, PAGE_WIDTH, 2 * mm, fill=1, stroke=0)

    # Brand/title block
    pdf.setFillColor(DARK_BLUE)
    pdf.setFont("Helvetica-Bold", 28)
    pdf.drawString(24 * mm, PAGE_HEIGHT - 70 * mm, "ATOMY")

    pdf.setFillColor(BLUE)
    pdf.setFont("Helvetica-Bold", 21)
    pdf.drawString(24 * mm, PAGE_HEIGHT - 91 * mm, "PRODUCT BOOKLET")

    pdf.setFillColor(GREY)
    pdf.setFont("Helvetica", 11)
    pdf.drawString(24 * mm, PAGE_HEIGHT - 103 * mm, "Explore our range of everyday essentials")

    # Existing Atomy India logo in the cover header.
    logo_file = BASE_DIR / "data" / "images" / "atomy_india_logo.jpeg"
    if logo_file.exists():
        logo = ImageReader(str(logo_file))
        logo_w, logo_h = logo.getSize()
        max_w, max_h = 42 * mm, 18 * mm
        scale = min(max_w / logo_w, max_h / logo_h)
        draw_w, draw_h = logo_w * scale, logo_h * scale
        pdf.drawImage(
            logo,
            24 * mm,
            PAGE_HEIGHT - 48 * mm,
            width=draw_w,
            height=draw_h,
            preserveAspectRatio=True,
            mask="auto",
        )

    # Decorative divider and small descriptor
    pdf.setStrokeColor(BLUE)
    pdf.setLineWidth(1.5)

    pdf.setFillColor(DARK_BLUE)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(24 * mm, PAGE_HEIGHT - 128 * mm, "BEAUTY  •  PERSONAL CARE  •  HEALTH  •  FOOD")

    pdf.setFillColor(GREY)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(24 * mm, 22 * mm, "Product selection and prices are presented for reference.")
    pdf.drawRightString(PAGE_WIDTH - MARGIN, 6 * mm, f"Page {page_number}")
    pdf.showPage()

# ============================================================
# CATEGORY PRODUCT PAGES
# ============================================================

def generate_category_pages(pdf, grouped, page_number):
    """Keep the 2-column layout while enlarging cards on partial pages."""
    card_columns = 2
    cards_per_page = 4
    card_width = (PAGE_WIDTH - 2 * MARGIN - 6 * mm) / card_columns
    horizontal_gap = 6 * mm
    vertical_gap = 3 * mm
    top_y = PAGE_HEIGHT - 29 * mm

    product_number = 1

    for category in CATEGORY_ORDER:
        products = grouped.get(category, [])
        if not products:
            continue

        if category == "Health Supplements":
            products = sorted(products, key=lambda p: 0 if "hemo him" in p.get("name", "").lower() else 1)

        for page_index in range(0, len(products), cards_per_page):
            page_products = products[page_index:page_index + cards_per_page]

            if page_index == 0:
                draw_category_heading(pdf, category, CATEGORY_GROUPS.get(category, ""), page_number)
            else:
                draw_category_heading(pdf, category, CATEGORY_GROUPS.get(category, ""), page_number)
            page_number += 1

            count = len(page_products)
            if count == 4:
                card_height = 112 * mm
            elif count == 3:
                card_height = 112 * mm
            elif count == 2:
                card_height = 125 * mm
            else:
                card_height = 125 * mm

            card_rows = (count + card_columns - 1) // card_columns

            for slot, product in enumerate(page_products):
                row = slot // card_columns
                col = slot % card_columns
                row_y = top_y - row * (card_height + vertical_gap) - card_height
                x = MARGIN + col * (card_width + horizontal_gap)

                draw_product_card(pdf, product, product_number, x, row_y, card_width, card_height)
                product_number += 1

            pdf.showPage()

    return page_number


# ============================================================
# CUSTOMER BILL PAGE
# ============================================================

def generate_bill_page(pdf, page_number):

    draw_header(
        pdf,
        "CUSTOMER BILL",
        "Order summary and payment details"
    )

    y = PAGE_HEIGHT - 48 * mm

    # Customer information
    pdf.setFillColor(LIGHT_BLUE)

    pdf.roundRect(
        MARGIN,
        y - 32 * mm,
        PAGE_WIDTH - 2 * MARGIN,
        32 * mm,
        4 * mm,
        fill=1,
        stroke=0
    )

    pdf.setFillColor(TEXT)
    pdf.setFont("Helvetica", 10)

    pdf.drawString(
        MARGIN + 5 * mm,
        y - 8 * mm,
        "Customer Name:"
    )

    pdf.line(
        MARGIN + 35 * mm,
        y - 9 * mm,
        PAGE_WIDTH - MARGIN - 5 * mm,
        y - 9 * mm
    )

    pdf.drawString(
        MARGIN + 5 * mm,
        y - 18 * mm,
        "Phone:"
    )

    pdf.line(
        MARGIN + 20 * mm,
        y - 19 * mm,
        PAGE_WIDTH - MARGIN - 5 * mm,
        y - 19 * mm
    )

    pdf.drawString(
        MARGIN + 5 * mm,
        y - 27 * mm,
        "Date:"
    )

    pdf.line(
        MARGIN + 20 * mm,
        y - 28 * mm,
        MARGIN + 70 * mm,
        y - 28 * mm
    )

    # Bill table
    y -= 45 * mm

    col_positions = [
        MARGIN,
        MARGIN + 10 * mm,
        MARGIN + 105 * mm,
        MARGIN + 135 * mm,
        PAGE_WIDTH - MARGIN,
    ]

    headers = [
        "No.",
        "Product",
        "Qty",
        "Unit Price",
        "Total",
    ]

    # Table header
    pdf.setFillColor(BLUE)

    pdf.rect(
        MARGIN,
        y - 9 * mm,
        PAGE_WIDTH - 2 * MARGIN,
        10 * mm,
        fill=1,
        stroke=0
    )

    pdf.setFillColor(WHITE)
    pdf.setFont("Helvetica-Bold", 8)

    pdf.drawString(
        col_positions[0] + 2 * mm,
        y - 6 * mm,
        headers[0]
    )

    pdf.drawString(
        col_positions[1] + 2 * mm,
        y - 6 * mm,
        headers[1]
    )

    pdf.drawString(
        col_positions[2] + 2 * mm,
        y - 6 * mm,
        headers[2]
    )

    pdf.drawString(
        col_positions[3] + 2 * mm,
        y - 6 * mm,
        headers[3]
    )

    pdf.drawString(
        col_positions[4] - 18 * mm,
        y - 6 * mm,
        headers[4]
    )

    y -= 10 * mm

    # Empty bill rows
    for i in range(1, 19):

        pdf.setStrokeColor(BORDER)

        pdf.line(
            MARGIN,
            y,
            PAGE_WIDTH - MARGIN,
            y
        )

        pdf.setFillColor(TEXT)
        pdf.setFont("Helvetica", 8)

        pdf.drawString(
            col_positions[0] + 2 * mm,
            y - 6 * mm,
            str(i)
        )

        y -= 9 * mm

    # Total
    y -= 5 * mm

    pdf.setFillColor(BLUE)
    pdf.setFont("Helvetica-Bold", 12)

    pdf.drawRightString(
        PAGE_WIDTH - MARGIN - 5 * mm,
        y,
        "GRAND TOTAL: Rs. __________________"
    )

    y -= 15 * mm

    pdf.setFillColor(TEXT)
    pdf.setFont("Helvetica", 10)

    pdf.drawString(
        MARGIN,
        y,
        "Payment Method:   Cash / Online"
    )

    y -= 12 * mm

    pdf.drawString(
        MARGIN,
        y,
        "Received by: ______________________________"
    )

    draw_footer(pdf, page_number)

    pdf.showPage()


# ============================================================
# MAIN PDF GENERATION
# ============================================================

def generate_pdf():

    products = load_products()

    grouped = group_products(products)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    pdf = canvas.Canvas(
        str(OUTPUT_FILE),
        pagesize=A4
    )

    page_number = 1

    # Decorative opening cover page.
    generate_cover(pdf, page_number)
    page_number += 1

    # Product booklet only: order and billing pages are intentionally excluded.
    page_number = generate_category_pages(pdf, grouped, page_number)

    pdf.save()

    print("\nPDF generated successfully!")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Products: {len(products)}")
    print("Product numbering: 001 onwards")

    print("\nCategory breakdown:")

    for category in CATEGORY_ORDER:
        count = len(grouped.get(category, []))

        if count:
            print(f"{category}: {count}")


if __name__ == "__main__":
    generate_pdf()