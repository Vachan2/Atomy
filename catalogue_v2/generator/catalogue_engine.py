import csv
from pathlib import Path

from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth

from catalogue_v2.config.catalogue_config import (
    PROJECT_ROOT,
    CSV_PATH,
    LOGO_PATH,
    PRODUCT_IMAGE_DIR,
    OUTPUT_DIR,
    PAGE_WIDTH,
    PAGE_HEIGHT,
    MARGIN,
    ATOMY_BLUE,
    DARK_BLUE,
    CREAM,
    LIGHT_GREY,
    DARK_GREY,
    MEDIUM_GREY,
    BORDER_COLOR,
    FONT_REGULAR,
    FONT_BOLD,
    PRODUCTS_PER_PAGE,
    CARD_GAP,
    CARD_PADDING,
    PRODUCT_IMAGE_MAX_HEIGHT,
    PRODUCT_DESCRIPTION_MAX_LINES,
    SHOW_PRODUCT_NUMBER,
    SHOW_PRODUCT_PRICE,
    SHOW_PRODUCT_DESCRIPTION,
    SHOW_SECTION_PAGE,
    SHOW_COVER_PAGE,
    CATALOGUES,
    NUMBERING_ORDER,
    NUMBER_FORMAT,
    PRODUCT_NAME_SIZE,
    DESCRIPTION_SIZE,
    PRICE_SIZE,
)


# ============================================================
# HELPERS
# ============================================================

def normalize_text(text):
    return str(text or "").strip().lower()


def format_price(price):
    try:
        value = float(price)
        return f"₹{value:,.0f}"
    except (ValueError, TypeError):
        return f"₹{price}"


def load_products():
    """Load products from the CSV file."""

    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"Product CSV not found: {CSV_PATH}"
        )

    products = []

    with open(
        CSV_PATH,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            products.append({
                "name": row.get("name", "").strip(),
                "collection": row.get("collection", "").strip(),
                "description": row.get("description", "").strip(),
                "price": row.get("price", "").strip(),
                "image": row.get("image", "").strip(),
                "product_url": row.get("product_url", "").strip(),
                "product_id": row.get("product_id", "").strip(),
            })

    print(f"Loaded {len(products)} products.")

    return products


# ============================================================
# CATEGORY ASSIGNMENT
# ============================================================

def assign_section(product):
    """
    Assign each product to exactly one section.

    Combined collections are assigned to their primary category
    to avoid duplicates.
    """

    collection = normalize_text(
        product.get("collection", "")
    )

    # Beauty
    if "absolute series" in collection:
        return "Absolute Series"

    if collection == "skin care":
        return "Skin Care"

    if collection == "makeup":
        return "Makeup"

    if collection == "special set":
        return "Special Set"

    # Personal Care
    if collection == "oral care":
        return "Oral Care"

    if collection == "hair & body":
        return "Health Care"

    if collection == "hair and body":
        return "Health Care"

    if collection == "lip care":
        return "Lip Care"

    # Health & Food
    if collection == "health supplements":
        return "Health Supplements"

    if collection == "supplements":
        return "Health Supplements"

    if collection == "food":
        return "Food"

    return "Uncategorized"


# ============================================================
# CONTINUOUS NUMBERING
# ============================================================

def assign_product_numbers(products):
    """
    Assign sequential catalogue numbers across all catalogues.

    Numbering begins at 001 and follows NUMBERING_ORDER.
    """

    grouped = {}

    for product in products:

        section = assign_section(product)

        grouped.setdefault(section, []).append(product)

    counter = 1

    for section in NUMBERING_ORDER:

        section_products = grouped.get(section, [])

        for product in section_products:

            product["catalogue_number"] = NUMBER_FORMAT.format(
                counter
            )

            counter += 1

    uncategorized = grouped.get("Uncategorized", [])

    if uncategorized:

        print("\nWARNING: Uncategorized products:")

        for product in uncategorized:

            print(
                f" - {product['name']} "
                f"({product['collection']})"
            )

    print(f"\nNumbered {counter - 1} products.")

    return grouped


# ============================================================
# IMAGE RESOLUTION
# ============================================================

def resolve_image_path(image_path):
    """Find product images in supported project folders."""

    if not image_path:
        return None

    image_path = image_path.strip()

    relative_path = Path(image_path)

    candidates = [

        PROJECT_ROOT / relative_path,

        PROJECT_ROOT / "images" / relative_path.name,

        PROJECT_ROOT / "images" / "products" / relative_path.name,

        PROJECT_ROOT / "images" / "products_selected" / relative_path.name,

        PROJECT_ROOT / "images" / "replacements" / relative_path.name,

        PRODUCT_IMAGE_DIR / relative_path.name,

    ]

    for candidate in candidates:

        if candidate.exists() and candidate.is_file():
            return candidate

    return None


# ============================================================
# TEXT WRAPPING
# ============================================================

def wrap_text(text, font_name, font_size, max_width):
    """Wrap text based on actual font width."""

    if not text:
        return []

    words = str(text).split()

    lines = []

    current_line = ""

    for word in words:

        test_line = f"{current_line} {word}".strip()

        width = stringWidth(
            test_line,
            font_name,
            font_size
        )

        if width <= max_width:

            current_line = test_line

        else:

            if current_line:
                lines.append(current_line)

            current_line = word

    if current_line:
        lines.append(current_line)

    return lines


def draw_wrapped_text(
    pdf,
    text,
    x,
    y,
    max_width,
    font_name=FONT_REGULAR,
    font_size=9,
    leading=12,
    max_lines=None,
    color=None,
):
    """Draw wrapped text and return final vertical position."""

    if color:
        pdf.setFillColor(color)

    all_lines = wrap_text(
        text,
        font_name,
        font_size,
        max_width
    )

    lines = all_lines

    if max_lines and len(lines) > max_lines:

        lines = lines[:max_lines]

        if lines:
            lines[-1] = lines[-1].rstrip(" .") + "..."

    pdf.setFont(
        font_name,
        font_size
    )

    for line in lines:

        pdf.drawString(
            x,
            y,
            line
        )

        y -= leading

    return y


# ============================================================
# IMAGE DRAWING
# ============================================================

def draw_product_image(
    pdf,
    image_path,
    x,
    y,
    width,
    height,
):
    """Draw product image proportionally inside its area."""

    if not image_path:

        draw_image_placeholder(
            pdf,
            x,
            y,
            width,
            height
        )

        return

    try:

        image = ImageReader(str(image_path))

        image_width, image_height = image.getSize()

        if image_width <= 0 or image_height <= 0:
            raise ValueError("Invalid image dimensions")

        scale = min(
            width / image_width,
            height / image_height
        )

        final_width = image_width * scale

        final_height = image_height * scale

        final_x = x + (width - final_width) / 2

        final_y = y + (height - final_height) / 2

        pdf.drawImage(
            image,
            final_x,
            final_y,
            width=final_width,
            height=final_height,
            preserveAspectRatio=True,
            mask="auto"
        )

    except Exception as error:

        print(
            f"Image error: {image_path} - {error}"
        )

        draw_image_placeholder(
            pdf,
            x,
            y,
            width,
            height
        )


def draw_image_placeholder(
    pdf,
    x,
    y,
    width,
    height,
):
    """Display placeholder if product image is unavailable."""

    pdf.setFillColor(
        HexColor(LIGHT_GREY)
    )

    pdf.roundRect(
        x,
        y,
        width,
        height,
        7,
        fill=1,
        stroke=0
    )

    pdf.setFillColor(
        HexColor(MEDIUM_GREY)
    )

    pdf.setFont(
        FONT_REGULAR,
        8
    )

    pdf.drawCentredString(
        x + width / 2,
        y + height / 2,
        "Image unavailable"
    )


# ============================================================
# LOGO
# ============================================================

def draw_logo(
    pdf,
    x,
    y,
    width,
):
    """Draw logo proportionally."""

    if not LOGO_PATH.exists():
        return

    try:

        image = ImageReader(str(LOGO_PATH))

        original_width, original_height = image.getSize()

        height = width * original_height / original_width

        pdf.drawImage(
            image,
            x,
            y,
            width=width,
            height=height,
            preserveAspectRatio=True,
            mask="auto"
        )

    except Exception as error:

        print(f"Logo error: {error}")


# ============================================================
# PAGE BACKGROUND
# ============================================================

def draw_page_background(
    pdf,
    color=white,
):
    pdf.setFillColor(color)

    pdf.rect(
        0,
        0,
        PAGE_WIDTH,
        PAGE_HEIGHT,
        fill=1,
        stroke=0
    )


# ============================================================
# COVER PAGE
# LOGO APPEARS ONLY HERE
# ============================================================

def draw_cover_page(
    pdf,
    catalogue_config,
):
    """Create catalogue cover page."""

    draw_page_background(
        pdf,
        white
    )

    # Decorative background circles
    pdf.setFillColor(
        HexColor("#EAF2FA")
    )

    pdf.circle(
        PAGE_WIDTH + 20,
        PAGE_HEIGHT - 100,
        175,
        fill=1,
        stroke=0
    )

    pdf.setFillColor(
        HexColor("#174F91")
    )

    pdf.circle(
        PAGE_WIDTH + 15,
        PAGE_HEIGHT - 100,
        120,
        fill=1,
        stroke=0
    )

    pdf.setFillColor(
        HexColor("#0A3E78")
    )

    pdf.circle(
        PAGE_WIDTH + 20,
        PAGE_HEIGHT - 100,
        80,
        fill=1,
        stroke=0
    )

    # Logo - cover only
    draw_logo(
        pdf,
        MARGIN + 30,
        PAGE_HEIGHT - 235,
        85
    )

    # Main brand
    pdf.setFillColor(
        HexColor(DARK_BLUE)
    )

    pdf.setFont(
        FONT_BOLD,
        32
    )

    pdf.drawString(
        MARGIN + 30,
        PAGE_HEIGHT - 320,
        "ATOMY"
    )

    # Catalogue title
    pdf.setFillColor(
        HexColor(ATOMY_BLUE)
    )

    pdf.setFont(
        "Times-Bold",
        27
    )

    pdf.drawString(
        MARGIN + 30,
        PAGE_HEIGHT - 375,
        catalogue_config["title"]
    )

    # Subtitle
    pdf.setFillColor(
        HexColor(MEDIUM_GREY)
    )

    pdf.setFont(
        FONT_REGULAR,
        12
    )

    pdf.drawString(
        MARGIN + 30,
        PAGE_HEIGHT - 415,
        catalogue_config["subtitle"]
    )

    # Footer
    pdf.setFillColor(
        HexColor(DARK_BLUE)
    )

    pdf.setFont(
        FONT_REGULAR,
        9
    )

    pdf.drawString(
        MARGIN + 30,
        80,
        "QUALITY  •  HEALTH  •  BEAUTY  •  LIFESTYLE"
    )

    pdf.setStrokeColor(
        HexColor(ATOMY_BLUE)
    )

    pdf.setLineWidth(1)

    pdf.line(
        MARGIN + 30,
        65,
        PAGE_WIDTH - MARGIN - 30,
        65
    )

    pdf.showPage()


# ============================================================
# PAGE FOOTER / PAGE NUMBER
# ============================================================

def draw_page_footer(pdf, page_number):
    """Draw a subtle page number footer on non-cover pages."""
    center_x = PAGE_WIDTH / 2
    pdf.setStrokeColor(HexColor("#D5E2EF"))
    pdf.setLineWidth(0.6)
    pdf.line(center_x - 16, 22, center_x - 4, 22)
    pdf.setFillColor(HexColor(ATOMY_BLUE))
    pdf.setFont("Helvetica", 7)
    pdf.drawCentredString(center_x, 19, "◆")
    pdf.setStrokeColor(HexColor("#D5E2EF"))
    pdf.line(center_x + 4, 22, center_x + 16, 22)
    pdf.setFillColor(HexColor(MEDIUM_GREY))
    pdf.setFont(FONT_REGULAR, 8)
    pdf.drawCentredString(center_x, 9, str(page_number))


# ============================================================
# SECTION DIVIDER
# NO LOGO ON SECTION PAGES
# ============================================================

def draw_section_page(
    pdf,
    section_name,
    catalogue_config,
    page_number,
):
    """Create premium section divider."""

    draw_page_background(
        pdf,
        HexColor(CREAM)
    )

    # Decorative circles
    pdf.setFillColor(
        HexColor("#E6EFF8")
    )

    pdf.circle(
        PAGE_WIDTH + 10,
        PAGE_HEIGHT - 100,
        190,
        fill=1,
        stroke=0
    )

    pdf.setFillColor(
        HexColor("#D1E2F3")
    )

    pdf.circle(
        PAGE_WIDTH + 5,
        PAGE_HEIGHT - 100,
        135,
        fill=1,
        stroke=0
    )

    pdf.setFillColor(
        HexColor(ATOMY_BLUE)
    )

    pdf.circle(
        PAGE_WIDTH + 5,
        PAGE_HEIGHT - 100,
        90,
        fill=1,
        stroke=0
    )

    # No logo on section divider pages

    # Small label
    pdf.setFillColor(
        HexColor(MEDIUM_GREY)
    )

    pdf.setFont(
        FONT_BOLD,
        10
    )

    pdf.drawString(
        MARGIN + 25,
        PAGE_HEIGHT - 310,
        "DISCOVER"
    )

    # Elegant section title
    pdf.setFillColor(
        HexColor(DARK_BLUE)
    )

    title_font = "Times-Bold"

    title_font_size = 32

    title_lines = wrap_text(
        section_name.upper(),
        title_font,
        title_font_size,
        PAGE_WIDTH - 2 * MARGIN - 70
    )

    pdf.setFont(
        title_font,
        title_font_size
    )

    y = PAGE_HEIGHT - 365

    for line in title_lines:

        pdf.drawString(
            MARGIN + 25,
            y,
            line
        )

        y -= 40

    # Premium decorative separator: thin lines with a central diamond
    ornament_y = y - 18
    center_x = MARGIN + 62

    pdf.setStrokeColor(HexColor("#9DB8D8"))
    pdf.setLineWidth(0.8)
    pdf.line(center_x - 42, ornament_y, center_x - 7, ornament_y)
    pdf.line(center_x + 7, ornament_y, center_x + 42, ornament_y)

    pdf.setFillColor(HexColor(ATOMY_BLUE))
    pdf.saveState()
    pdf.translate(center_x, ornament_y)
    pdf.rotate(45)
    pdf.rect(-3, -3, 6, 6, fill=1, stroke=0)
    pdf.restoreState()

    # Footer
    pdf.setFillColor(
        HexColor(MEDIUM_GREY)
    )

    pdf.setFont(
        FONT_REGULAR,
        10
    )

    pdf.drawString(
        MARGIN + 25,
        75,
        "AT YOUR BEST, EVERY DAY"
    )

    draw_page_footer(pdf, page_number)
    pdf.showPage()


# ============================================================
# PRODUCT CARD
# ============================================================

def draw_product_card(
    pdf,
    product,
    x,
    y,
    width,
    height,
):
    """Draw a consistent-size card with a larger image and readable description."""

    pdf.setFillColor(white)
    pdf.setStrokeColor(HexColor(BORDER_COLOR))
    pdf.setLineWidth(0.7)
    pdf.roundRect(x, y, width, height, 9, fill=1, stroke=1)

    inner_x = x + CARD_PADDING
    inner_width = width - 2 * CARD_PADDING
    top_y = y + height - CARD_PADDING
    bottom_limit = y + CARD_PADDING + 15

    # Product number
    if SHOW_PRODUCT_NUMBER:
        pdf.setFillColor(HexColor(ATOMY_BLUE))
        pdf.setFont(FONT_BOLD, 9)
        pdf.drawString(inner_x, top_y - 9, product.get("catalogue_number", ""))

    # Larger image, but reserve enough space for the full description and price.
    image_top = top_y - 17
    image_height = min(125, height * 0.52)
    image_y = image_top - image_height
    resolved_image = resolve_image_path(product.get("image", ""))
    draw_product_image(pdf, resolved_image, inner_x, image_y, inner_width, image_height)

    # Product title
    name_y = image_y - 14
    pdf.setFillColor(HexColor(DARK_BLUE))
    product_name = product.get("name", "")
    name_font = "Times-Bold"
    name_font_size = 12
    name_lines = wrap_text(product_name, name_font, name_font_size, inner_width)
    while len(name_lines) > 2 and name_font_size > 9:
        name_font_size -= 0.5
        name_lines = wrap_text(product_name, name_font, name_font_size, inner_width)

    pdf.setFont(name_font, name_font_size)
    for line in name_lines[:2]:
        pdf.drawString(inner_x, name_y, line)
        name_y -= name_font_size + 2
    name_y -= 4

    # Description: ensure it is not accidentally suppressed by a zero-line limit.
    description = product.get("description", "")
    description_font_size = 7.5
    description_leading = 9
    description_y = name_y
    description_lines = []

    if SHOW_PRODUCT_DESCRIPTION and description:
        description_lines = wrap_text(
            description, FONT_REGULAR, description_font_size, inner_width
        )
        available_description_height = max(0, description_y - bottom_limit - 18)
        max_lines = max(1, min(4, PRODUCT_DESCRIPTION_MAX_LINES,
                               int(available_description_height / description_leading)))
        if len(description_lines) > max_lines:
            description_lines = description_lines[:max_lines]
            description_lines[-1] = description_lines[-1].rstrip(" .") + "..."

        pdf.setFillColor(HexColor(MEDIUM_GREY))
        pdf.setFont(FONT_REGULAR, description_font_size)
        for line in description_lines:
            pdf.drawString(inner_x, description_y, line)
            description_y -= description_leading

    # Price follows the description with a small gap and remains above the card edge.
    if SHOW_PRODUCT_PRICE:
        price_y = max(bottom_limit + 3, description_y - 4)
        pdf.setFillColor(HexColor(ATOMY_BLUE))
        pdf.setFont(FONT_BOLD, 12)
        pdf.drawString(inner_x, price_y, format_price(product.get("price", "")))


# ============================================================
# PRODUCT GRID
# 6 PRODUCTS PER PAGE
# 2 COLUMNS x 3 ROWS
# ============================================================

def draw_product_grid(
    pdf,
    products,
):
    """Draw up to 6 product cards per page."""

    if not products:
        return

    page_top = PAGE_HEIGHT - MARGIN

    page_bottom = MARGIN

    usable_height = page_top - page_bottom

    usable_width = PAGE_WIDTH - 2 * MARGIN

    columns = 2

    horizontal_gap = CARD_GAP

    vertical_gap = 12

    # Always retain the same 2 x 3 card grid, even on sparse pages.
    rows = 3

    card_width = (
        usable_width - horizontal_gap
    ) / columns

    card_height = (
        usable_height
        - (rows - 1) * vertical_gap
    ) / rows

    positions = []

    # --------------------------------------------------------
    # SINGLE PRODUCT
    # --------------------------------------------------------

    if len(products) == 1:

        # A single product keeps the normal card dimensions and is centered
        # in the first row rather than stretching to fill the page.
        positions = [
            (
                MARGIN + (usable_width - card_width) / 2,
                page_top - card_height,
                card_width,
                card_height
            )
        ]

    # --------------------------------------------------------
    # MULTIPLE PRODUCTS
    # --------------------------------------------------------

    else:

        for index in range(len(products)):

            row = index // columns

            col = index % columns

            items_in_row = min(
                columns,
                len(products) - row * columns
            )

            # Center lone product on final row
            if items_in_row == 1:

                x = (
                    MARGIN
                    + (usable_width - card_width) / 2
                )

            else:

                x = (
                    MARGIN
                    + col * (
                        card_width
                        + horizontal_gap
                    )
                )

            y = (
                page_top
                - (row + 1) * card_height
                - row * vertical_gap
            )

            positions.append(
                (
                    x,
                    y,
                    card_width,
                    card_height
                )
            )

    # Draw each product
    for product, position in zip(
        products,
        positions
    ):

        x, y, width, height = position

        draw_product_card(
            pdf,
            product,
            x,
            y,
            width,
            height
        )


# ============================================================
# CATALOGUE GENERATION
# ============================================================

def generate_catalogue(
    catalogue_key,
):
    """Generate a catalogue PDF."""

    if catalogue_key not in CATALOGUES:

        raise ValueError(
            f"Unknown catalogue: {catalogue_key}"
        )

    catalogue_config = CATALOGUES[
        catalogue_key
    ]

    print("\n" + "=" * 60)

    print(
        f"Generating: {catalogue_config['title']}"
    )

    print("=" * 60)

    # Load products
    all_products = load_products()

    # Global numbering
    grouped_products = assign_product_numbers(
        all_products
    )

    # Output location
    output_path = (
        OUTPUT_DIR
        / catalogue_config["filename"]
    )

    pdf = canvas.Canvas(
        str(output_path),
        pagesize=A4,
        pageCompression=1
    )

    pdf.setTitle(
        catalogue_config["title"]
    )

    pdf.setAuthor(
        "Atomy India"
    )

    # --------------------------------------------------------
    # COVER PAGE
    # --------------------------------------------------------

    if SHOW_COVER_PAGE:

        draw_cover_page(
            pdf,
            catalogue_config
        )

    # --------------------------------------------------------
    # SECTIONS
    # --------------------------------------------------------

    # Number pages after the cover; cover remains unnumbered.
    page_number = 1

    for section in catalogue_config["sections"]:

        section_name = section["name"]

        section_products = grouped_products.get(
            section_name,
            []
        )

        if not section_products:

            print(
                f"Skipping empty section: {section_name}"
            )

            continue

        print(
            f"\nSection: {section_name} "
            f"({len(section_products)} products)"
        )

        # Section divider page
        if SHOW_SECTION_PAGE:

            draw_section_page(
                pdf,
                section_name,
                catalogue_config,
                page_number
            )
            page_number += 1

        # Product pages
        for start in range(
            0,
            len(section_products),
            PRODUCTS_PER_PAGE
        ):

            page_products = section_products[
                start:start + PRODUCTS_PER_PAGE
            ]

            draw_page_background(
                pdf,
                white
            )

            draw_product_grid(
                pdf,
                page_products
            )

            draw_page_footer(pdf, page_number)
            page_number += 1
            pdf.showPage()

    # Save PDF
    pdf.save()

    print("\n" + "=" * 60)

    print("CATALOGUE GENERATED SUCCESSFULLY")

    print(f"File: {output_path}")

    print("=" * 60)

    return output_path


# ============================================================
# GENERATE ALL CATALOGUES
# ============================================================

def generate_all_catalogues():

    results = []

    for catalogue_key in CATALOGUES:

        output_path = generate_catalogue(
            catalogue_key
        )

        results.append(
            output_path
        )

    print("\nALL CATALOGUES GENERATED:")

    for path in results:

        print(f" - {path}")

    return results


# ============================================================
# DATA VALIDATION
# ============================================================

def print_category_summary():

    products = load_products()

    grouped = {}

    for product in products:

        section = assign_section(
            product
        )

        grouped.setdefault(
            section,
            []
        ).append(product)

    print("\nPRODUCT DISTRIBUTION")

    print("-" * 40)

    for section in NUMBERING_ORDER:

        print(
            f"{section:25} "
            f"{len(grouped.get(section, []))}"
        )

    print("-" * 40)

    total = sum(
        len(items)
        for items in grouped.values()
    )

    print(f"TOTAL: {total}")

    if grouped.get("Uncategorized"):

        print("\nUNCATEGORIZED:")

        for product in grouped["Uncategorized"]:

            print(
                product["name"],
                "=>",
                product["collection"]
            )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    print_category_summary()