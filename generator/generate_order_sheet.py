import csv
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

# ============================================================
# PATHS
# ============================================================
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "products_booklet_final.csv"
OUTPUT_FILE = BASE_DIR / "output" / "atomy_order_sheet.pdf"
LOGO_FILE = BASE_DIR / "data" / "images" / "atomy_india_logo.jpeg"

# Font with ₹ support (macOS system fonts)
RUPEE_FONT = "Helvetica"
FONT_CANDIDATES = [
    Path("/Users/vachanraju/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/libreoffice-headless/libreoffice/LibreOfficeDev.app/Contents/Resources/fonts/truetype/DejaVuSans.ttf"),
    Path("/Users/vachanraju/.cache/uv/archive-v0/7vzgCvtoEWsaDiQTw52QB/matplotlib/mpl-data/fonts/ttf/DejaVuSans.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/Library/Fonts/DejaVuSans.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
    Path("/Library/Fonts/Arial Unicode.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
]
for font_path in FONT_CANDIDATES:
    if font_path.exists():
        try:
            pdfmetrics.registerFont(TTFont("AtomyRupeeFont", str(font_path)))
            RUPEE_FONT = "AtomyRupeeFont"
            break
        except Exception:
            pass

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
# DATA + CATEGORY MAPPING (same category logic/order as booklet)
# ============================================================
CATEGORY_ORDER = [
    "Absolute Series",
    "Skin Care",
    "Makeup",
    "Oral Care",
    "Hair & Body",
    "Lip Care",
    "Special Set",
    "Health Supplements",
    "Food",
    "Other",
]

def load_products():
    with open(DATA_FILE, "r", encoding="utf-8-sig", newline="") as f:
        products = list(csv.DictReader(f))

    products = [
        p for p in products
        if "360 degree health combo" not in p.get("name", "").lower()
    ]
    return products

def get_category(product):
    collection = product.get("collection", "").lower()
    name = product.get("name", "").lower()

    if "health" in collection or any(
        term in name for term in ["hemo him", "hemohim", "omega", "spirulina",
                                  "moringa", "milk thistle", "noni drink",
                                  "nutraceutical", "shilajit"]
    ):
        return "Health Supplements"

    if "food" in collection or any(
        term in name for term in ["pu'er tea", "pomegranate mixed fruit jelly",
                                  "cafe arabica black"]
    ):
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

def group_products(products):
    grouped = {category: [] for category in CATEGORY_ORDER}
    for product in products:
        category = get_category(product)
        grouped.setdefault(category, []).append(product)
    return grouped


# ============================================================
# COMMON DRAWING HELPERS
# ============================================================
def draw_brand_bar(pdf):
    pdf.setFillColor(BLUE)
    pdf.rect(0, PAGE_HEIGHT - 12 * mm, PAGE_WIDTH, 12 * mm, fill=1, stroke=0)
    pdf.setFillColor(WHITE)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(MARGIN, PAGE_HEIGHT - 8 * mm, "ATOMY")

def draw_footer(pdf, page_number):
    pdf.setStrokeColor(BORDER)
    pdf.line(MARGIN, 10 * mm, PAGE_WIDTH - MARGIN, 10 * mm)
    pdf.setFillColor(GREY)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(MARGIN, 6 * mm, "Atomy")
    pdf.drawRightString(PAGE_WIDTH - MARGIN, 6 * mm, f"Page {page_number}")

def draw_header(pdf, title, subtitle=None):
    draw_brand_bar(pdf)
    pdf.setFillColor(DARK_BLUE)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(MARGIN, PAGE_HEIGHT - 27 * mm, title)
    if subtitle:
        pdf.setFillColor(GREY)
        pdf.setFont("Helvetica", 9)
        pdf.drawString(MARGIN, PAGE_HEIGHT - 34 * mm, subtitle)

def draw_checkbox(pdf, x, y, size=4.2 * mm):
    pdf.setStrokeColor(TEXT)
    pdf.setLineWidth(0.8)
    pdf.rect(x, y, size, size, fill=0, stroke=1)

def draw_line(pdf, x1, y1, x2, y2, color=TEXT, width=0.7):
    pdf.setStrokeColor(color)
    pdf.setLineWidth(width)
    pdf.line(x1, y1, x2, y2)


# ============================================================
# PAGE 1 — PRODUCT ORDER FORM (drawn in code)
# ============================================================
def generate_order_form(pdf, page_number):
    draw_brand_bar(pdf)

    # Atomy India logo on the front/order-form page.
    if LOGO_FILE.exists():
        logo = ImageReader(str(LOGO_FILE))
        logo_w, logo_h = logo.getSize()
        max_w, max_h = 60.7 * mm, 26.2 * mm
        scale = min(max_w / logo_w, max_h / logo_h)
        draw_w, draw_h = logo_w * scale, logo_h * scale
        pdf.drawImage(
            logo,
            MARGIN,
            PAGE_HEIGHT - 16 * mm - draw_h,
            width=draw_w,
            height=draw_h,
            preserveAspectRatio=True,
            mask="auto",
        )
    else:
        # Fallback wordmark if the logo file has not been added.
        pdf.setFillColor(DARK_BLUE)
        pdf.setFont("Helvetica-Bold", 24)
        pdf.drawString(MARGIN, PAGE_HEIGHT - 27 * mm, "ATOMY")

    pdf.setFillColor(BLUE)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(MARGIN, PAGE_HEIGHT - 50 * mm, "PRODUCT ORDER FORM")
    pdf.setFillColor(GREY)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(MARGIN, PAGE_HEIGHT - 56 * mm,
                   "Fill in your details and select the products you wish to order.")

    top = PAGE_HEIGHT - 66 * mm
    box_h = 42 * mm
    pdf.setFillColor(LIGHT_BLUE)
    pdf.roundRect(MARGIN, top - box_h, PAGE_WIDTH - 2 * MARGIN, box_h,
                  4 * mm, fill=1, stroke=0)

    pdf.setFillColor(DARK_BLUE)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(MARGIN + 5 * mm, top - 8 * mm, "CUSTOMER DETAILS")

    fields = [("Name:", top - 17 * mm),
              ("Phone:", top - 27 * mm),
              ("Address:", top - 37 * mm)]
    pdf.setFillColor(TEXT)
    pdf.setFont("Helvetica", 10)
    for label, y in fields:
        pdf.drawString(MARGIN + 5 * mm, y, label)
        draw_line(pdf, MARGIN + 25 * mm, y - 1 * mm,
                  PAGE_WIDTH - MARGIN - 5 * mm, y - 1 * mm)

    y = top - box_h - 10 * mm
    for label, offset in [("Referred by:", 0), ("Order taken by:", -12 * mm)]:
        yy = y + offset
        pdf.setFillColor(TEXT)
        pdf.setFont("Helvetica", 10)
        pdf.drawString(MARGIN, yy, label)
        start = MARGIN + (28 if label == "Referred by:" else 32) * mm
        draw_line(pdf, start, yy - 1 * mm, PAGE_WIDTH - MARGIN, yy - 1 * mm)

    y -= 34 * mm
    pdf.setFillColor(BLUE)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(MARGIN, y, "HOW TO ORDER")
    y -= 8 * mm

    instructions = [
        "1. Tick the products you wish to purchase.",
        "2. Enter the required quantity.",
        "3. Check the prices and complete the customer details.",
    ]
    pdf.setFillColor(TEXT)
    pdf.setFont("Helvetica", 9)
    for instruction in instructions:
        pdf.drawString(MARGIN, y, instruction)
        y -= 6 * mm

    y -= 3 * mm
    draw_checkbox(pdf, MARGIN, y, 5 * mm)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(MARGIN + 8 * mm, y + 1 * mm, "Select product")
    pdf.drawString(MARGIN + 45 * mm, y + 1 * mm, "Qty: __________")

    draw_footer(pdf, page_number)
    pdf.showPage()


# ============================================================
# PRODUCT LIST PAGES — TWO COLUMNS, CONTINUOUS CATEGORY FLOW
# ============================================================
def draw_product_list_page(pdf, page_number):
    draw_brand_bar(pdf)

    gap = 7 * mm
    col_width = (PAGE_WIDTH - 2 * MARGIN - gap) / 2
    col_xs = [MARGIN, MARGIN + col_width + gap]

    top_y = PAGE_HEIGHT - 22 * mm
    bottom_y = 14 * mm
    header_h = 7 * mm

    # Column headers (one set per column; no duplicate numbered product column)
    for x in col_xs:
        pdf.setFillColor(LIGHT_BLUE)
        pdf.roundRect(x, top_y - header_h, col_width, header_h,
                     1.5 * mm, fill=1, stroke=0)
        pdf.setFillColor(DARK_BLUE)
        pdf.setFont("Helvetica-Bold", 7.5)
        pdf.drawString(x + 1.5 * mm, top_y - 4.8 * mm, "NO.  PRODUCT")
        pdf.drawRightString(x + col_width - 2 * mm, top_y - 4.8 * mm, "QTY")

    content_top = top_y - 10 * mm
    row_h = 8 * mm
    category_h = 7 * mm

    # Return each column's current cursor position.
    cursors = [content_top, content_top]
    current_col = 0

    def move_to_next_column():
        nonlocal current_col
        if current_col == 0:
            current_col = 1
            return True
        return False

    def needs_space(height):
        return cursors[current_col] - height < bottom_y

    def draw_category_heading(category, continued=False):
        nonlocal current_col
        if needs_space(category_h + row_h):
            if not move_to_next_column():
                return False
        x = col_xs[current_col]
        y = cursors[current_col]
        pdf.setFillColor(DARK_BLUE)
        pdf.setFont("Helvetica-Bold", 9)
        label = category.upper() + (" (CONT.)" if continued else "")
        pdf.drawString(x, y - 4.5 * mm, label)
        draw_line(pdf, x, y - 5.5 * mm, x + col_width, y - 5.5 * mm, BLUE, 0.7)
        cursors[current_col] -= category_h
        return True

    return {
        "pdf": pdf, "page_number": page_number, "col_xs": col_xs,
        "col_width": col_width, "bottom_y": bottom_y, "row_h": row_h,
        "category_h": category_h, "cursors": cursors,
        "current_col": current_col, "content_top": content_top,
        "header_h": header_h
    }


def format_product_price(product):
    raw = str(product.get("price", "")).strip()
    if not raw:
        raw = str(product.get("selling_price", "")).strip()
    if not raw:
        raw = str(product.get("mrp", "")).strip()
    if not raw:
        return ""

    # Remove placeholder glyphs and any existing currency text, then always
    # render one canonical rupee symbol with the Unicode-compatible font.
    raw = raw.replace("□", "").replace("�", "").strip()
    for prefix in ("₹", "Rs.", "Rs", "INR"):
        if raw.upper().startswith(prefix.upper()):
            raw = raw[len(prefix):].strip()

    raw = raw.replace(",", "")
    try:
        value = float(raw)
        return f"₹{value:,.0f}" if value.is_integer() else f"₹{value:,.2f}"
    except (ValueError, TypeError):
        return ""


def draw_product_row(layout, product):
    pdf = layout["pdf"]
    col_xs = layout["col_xs"]
    col_width = layout["col_width"]
    bottom_y = layout["bottom_y"]
    row_h = layout["row_h"]
    cursors = layout["cursors"]
    col = layout["current_col"]

    if cursors[col] - row_h < bottom_y:
        if col == 0:
            layout["current_col"] = 1
            col = 1
        else:
            return False

    x = col_xs[col]
    y = cursors[col]

    number = product.get("_catalogue_number", "")
    pdf.setFillColor(TEXT)
    pdf.setFont("Helvetica", 7.2)
    pdf.drawString(x + 1.5 * mm, y - 4.7 * mm, number)

    checkbox_x = x + 10 * mm
    draw_checkbox(pdf, checkbox_x, y - 5.3 * mm, 3.2 * mm)

    name_x = checkbox_x + 4.5 * mm
    qty_x = x + col_width - 10 * mm
    name_max = qty_x - name_x - 1.5 * mm
    name = product.get("name", "").strip()
    if "| Atomy India" in name:
        name = name.rsplit("| Atomy India", 1)[0].strip()
    price = format_product_price(product)
    display_name = f"{name} - {price}" if price else name

    font_size = 7.2
    while font_size > 5.0 and pdf.stringWidth(display_name, RUPEE_FONT, font_size) > name_max:
        font_size -= 0.2
    pdf.setFont(RUPEE_FONT, font_size)
    pdf.drawString(name_x, y - 4.7 * mm, display_name)

    pdf.setFont("Helvetica", 7.2)
    pdf.drawRightString(x + col_width - 1.5 * mm, y - 4.7 * mm, "_____")
    draw_line(pdf, x, y - 7 * mm, x + col_width, y - 7 * mm, BORDER, 0.45)

    cursors[col] -= row_h
    return True


def finish_product_list_page(layout):
    draw_footer(layout["pdf"], layout["page_number"])
    layout["pdf"].showPage()


def generate_product_pages(pdf, grouped, page_number):
    # Product categories flow continuously through both columns and pages.
    # A category does not force a new page; headings are placed wherever
    # the next available space is, and repeated only if a category continues.
    layout = draw_product_list_page(pdf, page_number)

    for category in CATEGORY_ORDER:
        products = grouped.get(category, [])
        if not products:
            continue

        # On page 3, place Health Supplements and Food in the right column
        # when the left column is currently being used, as requested.
        if category in ("Health Supplements", "Food") and page_number == 3 and layout["current_col"] == 0:
            layout["current_col"] = 1

        category_started = False
        product_index = 0
        while product_index < len(products):
            # Prefer the right column on the current page when the left column
            # has insufficient room for a category heading plus a product.
            col = layout["current_col"]
            needed = layout["category_h"] + layout["row_h"]
            if layout["cursors"][col] - needed < layout["bottom_y"]:
                if col == 0 and layout["cursors"][1] - needed >= layout["bottom_y"]:
                    layout["current_col"] = 1
                else:
                    finish_product_list_page(layout)
                    page_number += 1
                    layout = draw_product_list_page(pdf, page_number)

            col = layout["current_col"]
            heading_y = layout["cursors"][col]
            x = layout["col_xs"][col]
            pdf.setFillColor(DARK_BLUE)
            pdf.setFont("Helvetica-Bold", 9)
            heading = category.upper() + (" (CONT.)" if category_started else "")
            pdf.drawString(x, heading_y - 4.5 * mm, heading)
            draw_line(pdf, x, heading_y - 5.5 * mm, x + layout["col_width"], heading_y - 5.5 * mm, BLUE, 0.7)
            layout["cursors"][col] -= layout["category_h"]
            category_started = True

            # Keep products in this category flowing into available columns.
            while product_index < len(products):
                if not draw_product_row(layout, products[product_index]):
                    finish_product_list_page(layout)
                    page_number += 1
                    layout = draw_product_list_page(pdf, page_number)
                    # The category heading is repeated on the new page/column.
                    col = layout["current_col"]
                    heading_y = layout["cursors"][col]
                    x = layout["col_xs"][col]
                    pdf.setFillColor(DARK_BLUE)
                    pdf.setFont("Helvetica-Bold", 9)
                    pdf.drawString(x, heading_y - 4.5 * mm, category.upper() + " (CONT.)")
                    draw_line(pdf, x, heading_y - 5.5 * mm, x + layout["col_width"], heading_y - 5.5 * mm, BLUE, 0.7)
                    layout["cursors"][col] -= layout["category_h"]
                product_index += 1

    finish_product_list_page(layout)
    return page_number + 1


# ============================================================
# FINAL PAGE — CUSTOMER BILL (drawn in code)
# ============================================================
def generate_bill_page(pdf, page_number):
    draw_header(pdf, "CUSTOMER BILL", "Order summary and payment details")

    y = PAGE_HEIGHT - 48 * mm
    box_h = 32 * mm
    pdf.setFillColor(LIGHT_BLUE)
    pdf.roundRect(MARGIN, y - box_h, PAGE_WIDTH - 2 * MARGIN, box_h,
                  4 * mm, fill=1, stroke=0)

    pdf.setFillColor(TEXT)
    pdf.setFont("Helvetica", 10)
    for label, yy, start in [
        ("Customer Name:", y - 8 * mm, MARGIN + 35 * mm),
        ("Phone:", y - 18 * mm, MARGIN + 20 * mm),
        ("Date:", y - 27 * mm, MARGIN + 20 * mm),
    ]:
        pdf.drawString(MARGIN + 5 * mm, yy, label)
        end = PAGE_WIDTH - MARGIN - 5 * mm if label != "Date:" else MARGIN + 70 * mm
        draw_line(pdf, start, yy - 1 * mm, end, yy - 1 * mm)

    y -= 45 * mm
    table_x = MARGIN
    table_w = PAGE_WIDTH - 2 * MARGIN
    header_h = 10 * mm
    col_widths = [10 * mm, 95 * mm, 20 * mm, 30 * mm, table_w - 155 * mm]
    headers = ["No.", "Product", "Qty", "Unit Price", "Total"]

    pdf.setFillColor(BLUE)
    pdf.rect(table_x, y - header_h, table_w, header_h, fill=1, stroke=0)
    pdf.setFillColor(WHITE)
    pdf.setFont("Helvetica-Bold", 8)
    x = table_x
    for width, label in zip(col_widths, headers):
        pdf.drawString(x + 2 * mm, y - 6 * mm, label)
        x += width

    y -= header_h
    row_h = 9 * mm
    for row_num in range(1, 19):
        draw_line(pdf, table_x, y, table_x + table_w, y, BORDER, 0.6)
        pdf.setFillColor(TEXT)
        pdf.setFont("Helvetica", 8)
        pdf.drawString(table_x + 2 * mm, y - 6 * mm, str(row_num))
        y -= row_h

    y -= 5 * mm
    pdf.setFillColor(BLUE)
    pdf.setFont(RUPEE_FONT + "-Bold" if (RUPEE_FONT + "-Bold") in pdfmetrics.getRegisteredFontNames() else RUPEE_FONT, 12)
    pdf.drawRightString(PAGE_WIDTH - MARGIN - 5 * mm, y,
                       "GRAND TOTAL: ₹ __________________")

    y -= 15 * mm
    pdf.setFillColor(TEXT)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(MARGIN, y, "Payment Method:   Cash / Online")

    draw_footer(pdf, page_number)
    pdf.showPage()


# ============================================================
# MAIN
# ============================================================
def generate_pdf():
    products = load_products()

    # Number products in their final booklet order, continuously from 001.
    for i, product in enumerate(products, start=1):
        product["_catalogue_number"] = f"{i:03d}"

    grouped = group_products(products)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    pdf = canvas.Canvas(str(OUTPUT_FILE), pagesize=A4)

    page_number = 1
    generate_order_form(pdf, page_number)
    page_number += 1

    page_number = generate_product_pages(pdf, grouped, page_number)

    generate_bill_page(pdf, page_number)
    pdf.save()

    print("\\nOrder sheet PDF generated successfully!")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Products: {len(products)}")
    print("Product numbering: 001 onwards")
    print("\\nCategory breakdown:")
    for category in CATEGORY_ORDER:
        count = len(grouped.get(category, []))
        if count:
            print(f"{category}: {count}")


if __name__ == "__main__":
    generate_pdf()
