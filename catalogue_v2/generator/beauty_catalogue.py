
from catalogue_v2.generator.catalogue_engine import generate_catalogue


def main():
    print("\n")
    print("=" * 50)
    print("       ATOMY BEAUTY CATALOGUE GENERATOR")
    print("=" * 50)

    generate_catalogue("beauty")

    print("\nBeauty Catalogue generation completed!")


if __name__ == "__main__":
    main()
