
from pathlib import Path

# ============================================================
# PROJECT PATHS
# ============================================================

# Root folder of the Atomy project
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
IMAGE_DIR = PROJECT_ROOT / "images"

CSV_PATH = DATA_DIR / "products_booklet_final.csv"
LOGO_PATH = DATA_DIR / "images" / "atomy_india_logo.jpeg"

PRODUCT_IMAGE_DIR = IMAGE_DIR / "products"

V2_DIR = PROJECT_ROOT / "catalogue_v2"

OUTPUT_DIR = V2_DIR / "output"
PREVIEW_DIR = V2_DIR / "previews"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# PAGE SETTINGS
# ============================================================

PAGE_SIZE = "A4"

PAGE_WIDTH = 595.28
PAGE_HEIGHT = 841.89

MARGIN = 32

PRODUCTS_PER_PAGE = 6
GRID_COLUMNS = 2
GRID_ROWS = 3

# ============================================================
# COLOUR PALETTE
# ============================================================

ATOMY_BLUE = "#005BAC"
DARK_BLUE = "#003B70"

WHITE = "#FFFFFF"

CREAM = "#FAF8F4"
LIGHT_GREY = "#F3F4F6"

DARK_GREY = "#333333"
MEDIUM_GREY = "#777777"
LIGHT_TEXT = "#AAAAAA"

BORDER_COLOR = "#E5E7EB"


# ============================================================
# TYPOGRAPHY
# ============================================================

FONT_REGULAR = "Helvetica"
FONT_BOLD = "Helvetica-Bold"

TITLE_FONT_SIZE = 30
SECTION_TITLE_SIZE = 27

PRODUCT_NAME_SIZE = 12
DESCRIPTION_SIZE = 8.5
PRICE_SIZE = 12


# ============================================================
# PRODUCT CARD DESIGN
# ============================================================

CARD_GAP = 18
CARD_PADDING = 12

IMAGE_PADDING = 8

PRODUCT_IMAGE_MAX_HEIGHT = 205

PRODUCT_DESCRIPTION_MAX_LINES = 3


# ============================================================
# CATALOGUE CONFIGURATION
# ============================================================

CATALOGUES = {

    "beauty": {

        "title": "BEAUTY CATALOGUE",

        "subtitle": "Discover Your Beauty",

        "filename": "atomy_beauty_catalogue.pdf",

        "sections": [

            {
                "name": "Absolute Series",
                "category_keywords": ["absolute series"],
            },

            {
                "name": "Skin Care",
                "category_keywords": ["skin care", "skincare"],
            },

            {
                "name": "Makeup",
                "category_keywords": ["makeup"],
            },

            {
                "name": "Special Set",
                "category_keywords": ["special set"],
            },

        ],

        "accent_color": ATOMY_BLUE,

        "background_color": WHITE,

    },


    "personal_care": {

        "title": "PERSONAL CARE CATALOGUE",

        "subtitle": "Everyday Care, Made Better",

        "filename": "atomy_personal_care_catalogue.pdf",

        "sections": [

            {
                "name": "Oral Care",
                "category_keywords": ["oral care"],
            },

            {
                "name": "Health Care",
                "category_keywords": [
                    "hair & body",
                    "hair and body",
                    "hair body",
                ],
            },

            {
                "name": "Lip Care",
                "category_keywords": ["lip care"],
            },

        ],

        "accent_color": ATOMY_BLUE,

        "background_color": WHITE,

    },


    "health_food": {

        "title": "HEALTH & FOOD CATALOGUE",

        "subtitle": "Wellness for Everyday Living",

        "filename": "atomy_health_food_catalogue.pdf",

        "sections": [

            {
                "name": "Health Supplements",
                "category_keywords": [
                    "health supplements",
                    "supplements",
                ],
            },

            {
                "name": "Food",
                "category_keywords": ["food"],
            },

        ],

        "accent_color": ATOMY_BLUE,

        "background_color": WHITE,

    },

}


# ============================================================
# CONTINUOUS NUMBERING ORDER
# ============================================================

NUMBERING_ORDER = [

    # BEAUTY
    "Absolute Series",
    "Skin Care",
    "Makeup",
    "Special Set",

    # PERSONAL CARE
    "Oral Care",
    "Health Care",
    "Lip Care",

    # HEALTH & FOOD
    "Health Supplements",
    "Food",

]


# Product numbering: 001, 002, 003 ... 083
NUMBER_FORMAT = "{:03d}"


# ============================================================
# PDF FEATURES
# ============================================================

PDF_COMPRESSION = True

SHOW_PRODUCT_NUMBER = True
SHOW_PRODUCT_PRICE = True
SHOW_PRODUCT_DESCRIPTION = True

SHOW_SECTION_PAGE = True
SHOW_COVER_PAGE = True


# ============================================================
# COVER PAGE
# ============================================================

COVER_LOGO_WIDTH = 150

COVER_TITLE_SIZE = 32
COVER_SUBTITLE_SIZE = 14


# ============================================================
# SECTION DIVIDER PAGE
# ============================================================

SECTION_LOGO_WIDTH = 100

SECTION_TITLE_SIZE = 28

SECTION_PAGE_BACKGROUND = CREAM


# ============================================================
# DEBUG
# ============================================================

DEBUG = True
