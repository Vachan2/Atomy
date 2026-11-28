import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

FILES = [
    BASE_DIR / "data" / "products_final.csv",
    BASE_DIR / "data" / "health_products.csv",
    BASE_DIR / "data" / "food_products.csv",
]

OUTPUT_FILE = BASE_DIR / "data" / "products_booklet_final.csv"

EXCLUDED_PRODUCT = "Atomy 360 Degree Health Combo*"


def main():

    dataframes = []

    for file in FILES:

        print(f"Reading: {file.name}")

        df = pd.read_csv(file)

        dataframes.append(df)

    # --------------------------------------------------
    # Combine
    # --------------------------------------------------

    combined = pd.concat(
        dataframes,
        ignore_index=True
    )

    # --------------------------------------------------
    # Remove unwanted combo
    # --------------------------------------------------

    combined = combined[
        ~combined["name"].astype(str).str.contains(
            "Atomy 360 Degree Health Combo",
            case=False,
            na=False
        )
    ]

    # --------------------------------------------------
    # Remove duplicates using product ID
    # --------------------------------------------------

    combined["product_id"] = combined["product_url"].astype(str).str.extract(
        r"(D\d{5})"
    )

    combined = combined.drop_duplicates(
        subset="product_id",
        keep="first"
    )

    # --------------------------------------------------
    # Health ordering
    # HemoHIM must appear first
    # --------------------------------------------------

    health_mask = combined["collection"].astype(str).str.contains(
        "Health",
        case=False,
        na=False
    )

    health = combined[health_mask].copy()

    other_products = combined[~health_mask].copy()

    health["priority"] = 1

    health.loc[
        health["name"].astype(str).str.contains(
            "HemoHIM",
            case=False,
            na=False
        ),
        "priority"
    ] = 0

    health = health.sort_values(
        "priority"
    ).drop(
        columns="priority"
    )

    # --------------------------------------------------
    # Food ordering
    # --------------------------------------------------

    food_mask = combined["collection"].astype(str).str.contains(
        "Food",
        case=False,
        na=False
    )

    food = combined[food_mask].copy()

    other_products = combined[
        ~combined["collection"].astype(str).str.contains(
            "Food|Health",
            case=False,
            na=False
        )
    ].copy()

    # --------------------------------------------------
    # Final order
    # --------------------------------------------------

    final = pd.concat(
        [
            other_products,
            health,
            food,
        ],
        ignore_index=True
    )

    # --------------------------------------------------
    # Save
    # --------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    final.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------
    # Summary
    # --------------------------------------------------

    print("\n" + "=" * 50)

    print("FINAL BOOKLET DATASET CREATED")

    print("=" * 50)

    print(f"Total products: {len(final)}")

    print(f"\nSaved to:")
    print(OUTPUT_FILE)

    print("\nHealth products:")

    print(
        health["name"].to_string(index=False)
    )

    print("\nFood products:")

    print(
        food["name"].to_string(index=False)
    )


if __name__ == "__main__":
    main()