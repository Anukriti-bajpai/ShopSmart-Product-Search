
import json
import sqlite3

from pathlib import Path
from database import DB_FILE

# Existing JSON file
JSON_FILE = Path(__file__).parent / "data" / "products.json"


def migrate_products():

    # Read existing JSON records
    with JSON_FILE.open("r", encoding="utf-8") as file:
        products = json.load(file)

    connection = sqlite3.connect(DB_FILE)
    cursor = connection.cursor()

    migrated_count = 0

    try:
        for product in products:

            cursor.execute("""
                INSERT OR IGNORE INTO products
                (product_id, name, price, category)
                VALUES (?, ?, ?, ?)
            """, (
                product["product_id"],
                product["name"],
                product["price"],
                product["category"]
            ))

            migrated_count += cursor.rowcount

        connection.commit()

        print("Migration completed!")
        print("Products migrated:", migrated_count)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    migrate_products()
