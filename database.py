# ============================================================
# SHOPSMART 2.3 - DATABASE MANAGEMENT
# SQLite + Products + Inventory + Orders + User Accounts
# ============================================================

import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone

from product import Product


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DB_FILE = Path(__file__).parent / "data" / "shopsmart.db"

DEFAULT_STOCK = 20

ORDER_STATUSES = {
    "Pending",
    "Processing",
    "Shipped",
    "Delivered",
    "Cancelled"
}


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_connection():

    DB_FILE.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ============================================================
# CREATE DATABASE AND TABLES
# ============================================================

def create_database():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        # Products table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                price REAL NOT NULL CHECK(price > 0),
                category TEXT NOT NULL,
                stock_quantity INTEGER NOT NULL
                    DEFAULT 20
                    CHECK(stock_quantity >= 0)
            )
        """)

        # Migrate older products table
        cursor.execute("PRAGMA table_info(products)")

        columns = [
            column["name"]
            for column in cursor.fetchall()
        ]

        if "stock_quantity" not in columns:

            cursor.execute("""
                ALTER TABLE products
                ADD COLUMN stock_quantity INTEGER
                NOT NULL DEFAULT 20
                CHECK(stock_quantity >= 0)
            """)

            print("Inventory column added successfully.")

        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'customer'
                    CHECK(role IN ('customer', 'admin')),
                created_at TEXT NOT NULL
            )
        """)

        # Orders table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                customer_name TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                shipping_address TEXT NOT NULL,
                total_amount REAL NOT NULL CHECK(total_amount >= 0),
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL
            )
        """)

        # Add user_id to existing orders table safely
        cursor.execute("PRAGMA table_info(orders)")

        order_columns = [
            column["name"]
            for column in cursor.fetchall()
        ]

        if "user_id" not in order_columns:

            cursor.execute("""
                ALTER TABLE orders
                ADD COLUMN user_id INTEGER
                REFERENCES users(user_id) ON DELETE SET NULL
            """)

        # Order items table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                unit_price REAL NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                subtotal REAL NOT NULL,
                FOREIGN KEY(order_id)
                    REFERENCES orders(order_id)
                    ON DELETE CASCADE
            )
        """)

        # Indexes
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_orders_created_at
            ON orders(created_at)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_order_items_order_id
            ON order_items(order_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_orders_user_id
            ON orders(user_id)
        """)

        connection.commit()

        print("ShopSmart database initialized successfully.")

    except sqlite3.Error:

        connection.rollback()
        raise

    finally:

        connection.close()


# ============================================================
# ADD PRODUCT
# ============================================================

def add_product(
    product_id,
    name,
    price,
    category,
    stock_quantity=DEFAULT_STOCK
):

    try:

        product_id = int(product_id)
        price = float(price)
        stock_quantity = int(stock_quantity)

        if product_id <= 0 or price <= 0 or stock_quantity < 0:
            return False

        connection = get_connection()

        try:

            connection.execute("""
                INSERT INTO products (
                    product_id,
                    name,
                    price,
                    category,
                    stock_quantity
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                product_id,
                name,
                price,
                category,
                stock_quantity
            ))

            connection.commit()
            return True

        except sqlite3.IntegrityError:

            connection.rollback()
            return False

        finally:

            connection.close()

    except (ValueError, TypeError):

        return False


# ============================================================
# RETRIEVE PRODUCTS
# ============================================================

def get_all_products():

    connection = get_connection()

    try:

        rows = connection.execute("""
            SELECT product_id, name, price, category
            FROM products
            ORDER BY product_id
        """).fetchall()

        return [tuple(row) for row in rows]

    finally:

        connection.close()


def get_all_products_with_stock():

    connection = get_connection()

    try:

        rows = connection.execute("""
            SELECT product_id, name, price, category, stock_quantity
            FROM products
            ORDER BY product_id
        """).fetchall()

        return [tuple(row) for row in rows]

    finally:

        connection.close()


def get_product(product_id):

    connection = get_connection()

    try:

        row = connection.execute("""
            SELECT product_id, name, price, category
            FROM products
            WHERE product_id = ?
        """, (product_id,)).fetchone()

        return tuple(row) if row else None

    finally:

        connection.close()


def get_product_with_stock(product_id):

    connection = get_connection()

    try:

        row = connection.execute("""
            SELECT product_id, name, price, category, stock_quantity
            FROM products
            WHERE product_id = ?
        """, (product_id,)).fetchone()

        return tuple(row) if row else None

    finally:

        connection.close()


# ============================================================
# UPDATE PRODUCT PRICE
# ============================================================

def update_price(product_id, new_price):

    try:

        new_price = float(new_price)

        if new_price <= 0:
            return False

        connection = get_connection()

        try:

            cursor = connection.execute("""
                UPDATE products
                SET price = ?
                WHERE product_id = ?
            """, (new_price, product_id))

            connection.commit()

            return cursor.rowcount > 0

        finally:

            connection.close()

    except (ValueError, TypeError):

        return False


# ============================================================
# INVENTORY MANAGEMENT
# ============================================================

def update_stock(product_id, new_quantity):

    try:

        new_quantity = int(new_quantity)

        if new_quantity < 0:
            return False

        connection = get_connection()

        try:

            cursor = connection.execute("""
                UPDATE products
                SET stock_quantity = ?
                WHERE product_id = ?
            """, (new_quantity, product_id))

            connection.commit()

            return cursor.rowcount > 0

        finally:

            connection.close()

    except (ValueError, TypeError):

        return False


def adjust_stock(product_id, quantity_change):

    try:

        quantity_change = int(quantity_change)

        connection = get_connection()

        try:

            cursor = connection.execute("""
                UPDATE products
                SET stock_quantity = stock_quantity + ?
                WHERE product_id = ?
                AND stock_quantity + ? >= 0
            """, (
                quantity_change,
                product_id,
                quantity_change
            ))

            connection.commit()

            return cursor.rowcount > 0

        finally:

            connection.close()

    except (ValueError, TypeError):

        return False


def get_stock_quantity(product_id):

    connection = get_connection()

    try:

        row = connection.execute("""
            SELECT stock_quantity
            FROM products
            WHERE product_id = ?
        """, (product_id,)).fetchone()

        return row["stock_quantity"] if row else None

    finally:

        connection.close()


def get_low_stock_products(threshold=10):

    connection = get_connection()

    try:

        rows = connection.execute("""
            SELECT product_id, name, price, category, stock_quantity
            FROM products
            WHERE stock_quantity <= ?
            ORDER BY stock_quantity ASC
        """, (threshold,)).fetchall()

        return [tuple(row) for row in rows]

    finally:

        connection.close()


def get_inventory_summary(threshold=10):

    connection = get_connection()

    try:

        row = connection.execute("""
            SELECT
                COUNT(*) AS total_products,

                COALESCE(SUM(stock_quantity), 0)
                    AS total_units,

                COALESCE(SUM(price * stock_quantity), 0)
                    AS inventory_value,

                COALESCE(SUM(
                    CASE
                        WHEN stock_quantity = 0
                        THEN 1 ELSE 0
                    END
                ), 0) AS out_of_stock_products,

                COALESCE(SUM(
                    CASE
                        WHEN stock_quantity > 0
                        AND stock_quantity <= ?
                        THEN 1 ELSE 0
                    END
                ), 0) AS low_stock_products

            FROM products
        """, (threshold,)).fetchone()

        return {
            "total_products": row["total_products"],
            "total_units": row["total_units"],
            "inventory_value": round(row["inventory_value"], 2),
            "out_of_stock_products": row["out_of_stock_products"],
            "low_stock_products": row["low_stock_products"],
            "low_stock_threshold": threshold
        }

    finally:

        connection.close()


# ============================================================
# DELETE PRODUCT
# ============================================================

def delete_product(product_id):

    connection = get_connection()

    try:

        cursor = connection.execute("""
            DELETE FROM products
            WHERE product_id = ?
        """, (product_id,))

        connection.commit()

        return cursor.rowcount > 0

    finally:

        connection.close()


# ============================================================
# PRODUCT OBJECT CONVERSION
# ============================================================

def row_to_product(row):

    if row is None:
        return None

    product = Product(
        product_id=row[0],
        name=row[1],
        price=row[2],
        category=row[3],
        stock_quantity=(
            row[4] if len(row) >= 5 else DEFAULT_STOCK
        )
    )

    return product


def get_all_product_objects():

    return [
        row_to_product(row)
        for row in get_all_products_with_stock()
    ]


def get_product_object(product_id):

    return row_to_product(
        get_product_with_stock(product_id)
    )


# ============================================================
# PLACE CUSTOMER ORDER
# ============================================================

def place_order(
    customer_name,
    customer_email,
    customer_phone,
    shipping_address,
    items,
    user_id=None
):

    if not all([
        customer_name,
        customer_email,
        customer_phone,
        shipping_address
    ]):

        return {
            "success": False,
            "error": "All customer details are required."
        }

    if not isinstance(items, list) or not items:

        return {
            "success": False,
            "error": "The order must contain at least one product."
        }

    # Validate and combine duplicate product IDs
    quantities = {}

    try:

        for item in items:

            if not isinstance(item, dict):
                raise ValueError

            product_id = int(item["product_id"])
            quantity = int(item["quantity"])

            if product_id <= 0 or quantity <= 0:
                raise ValueError

            quantities[product_id] = (
                quantities.get(product_id, 0) + quantity
            )

    except (KeyError, ValueError, TypeError):

        return {
            "success": False,
            "error": "Invalid product ID or quantity."
        }

    order_id = "SS-" + uuid.uuid4().hex[:12].upper()

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        order_items = []
        total_amount = 0

        # Validate products and stock
        for product_id, quantity in quantities.items():

            product = connection.execute("""
                SELECT product_id, name, price, stock_quantity
                FROM products
                WHERE product_id = ?
            """, (product_id,)).fetchone()

            if product is None:

                raise ValueError(
                    f"Product {product_id} does not exist."
                )

            if product["stock_quantity"] < quantity:

                raise ValueError(
                    f"Insufficient stock for {product['name']}. "
                    f"Available: {product['stock_quantity']}, "
                    f"Requested: {quantity}."
                )

            unit_price = float(product["price"])

            subtotal = round(unit_price * quantity, 2)

            total_amount += subtotal

            order_items.append({
                "product_id": product_id,
                "product_name": product["name"],
                "unit_price": unit_price,
                "quantity": quantity,
                "subtotal": subtotal
            })

        total_amount = round(total_amount, 2)

        created_at = datetime.now(
            timezone.utc
        ).isoformat()

        # Create order
        connection.execute("""
            INSERT INTO orders (
                order_id,
                customer_name,
                customer_email,
                customer_phone,
                shipping_address,
                total_amount,
                status,
                created_at,
                user_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            order_id,
            customer_name.strip(),
            customer_email.strip(),
            customer_phone.strip(),
            shipping_address.strip(),
            total_amount,
            "Pending",
            created_at,
            user_id
        ))

        # Insert order items and deduct stock
        for item in order_items:

            connection.execute("""
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    product_name,
                    unit_price,
                    quantity,
                    subtotal
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                order_id,
                item["product_id"],
                item["product_name"],
                item["unit_price"],
                item["quantity"],
                item["subtotal"]
            ))

            cursor = connection.execute("""
                UPDATE products
                SET stock_quantity = stock_quantity - ?
                WHERE product_id = ?
                AND stock_quantity >= ?
            """, (
                item["quantity"],
                item["product_id"],
                item["quantity"]
            ))

            if cursor.rowcount != 1:

                raise ValueError(
                    f"Stock changed while processing "
                    f"{item['product_name']}. Please retry."
                )

        connection.commit()

        return {
            "success": True,
            "message": "Order placed successfully.",
            "order_id": order_id,
            "total_amount": total_amount,
            "status": "Pending",
            "items": order_items
        }

    except (ValueError, sqlite3.Error) as error:

        connection.rollback()

        return {
            "success": False,
            "error": str(error)
        }

    finally:

        connection.close()


# ============================================================
# GET ALL ORDERS
# ============================================================

def get_all_orders():

    connection = get_connection()

    try:

        rows = connection.execute("""
            SELECT *
            FROM orders
            ORDER BY created_at DESC
        """).fetchall()

        return [dict(row) for row in rows]

    finally:

        connection.close()


# ============================================================
# GET SINGLE ORDER WITH ITEMS
# ============================================================

def get_order_details(order_id):

    connection = get_connection()

    try:

        order = connection.execute("""
            SELECT *
            FROM orders
            WHERE order_id = ?
        """, (order_id,)).fetchone()

        if order is None:
            return None

        items = connection.execute("""
            SELECT
                product_id,
                product_name,
                unit_price,
                quantity,
                subtotal
            FROM order_items
            WHERE order_id = ?
            ORDER BY order_item_id
        """, (order_id,)).fetchall()

        result = dict(order)

        result["items"] = [
            dict(item)
            for item in items
        ]

        return result

    finally:

        connection.close()


# ============================================================
# UPDATE ORDER STATUS + RESTORE STOCK ON CANCELLATION
# ============================================================

def update_order_status(order_id, new_status):

    if new_status not in ORDER_STATUSES:
        return False

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        order = connection.execute("""
            SELECT status
            FROM orders
            WHERE order_id = ?
        """, (order_id,)).fetchone()

        if order is None:

            connection.rollback()
            return False

        current_status = order["status"]

        if current_status in {"Cancelled", "Delivered"}:

            connection.rollback()
            return False

        # Restore stock when cancelling
        if new_status == "Cancelled":

            items = connection.execute("""
                SELECT product_id, quantity
                FROM order_items
                WHERE order_id = ?
            """, (order_id,)).fetchall()

            if not items:

                connection.rollback()
                return False

            for item in items:

                cursor = connection.execute("""
                    UPDATE products
                    SET stock_quantity = stock_quantity + ?
                    WHERE product_id = ?
                """, (
                    item["quantity"],
                    item["product_id"]
                ))

                if cursor.rowcount != 1:

                    raise ValueError(
                        f"Product {item['product_id']} "
                        "no longer exists. Cannot restore stock."
                    )

        cursor = connection.execute("""
            UPDATE orders
            SET status = ?
            WHERE order_id = ?
        """, (new_status, order_id))

        if cursor.rowcount != 1:

            raise ValueError(
                "Unable to update order status."
            )

        connection.commit()

        return True

    except (ValueError, sqlite3.Error) as error:

        connection.rollback()

        print("Order status update failed:", error)

        return False

    finally:

        connection.close()


# ============================================================
# ORDER STATISTICS
# ============================================================

def get_order_summary():

    connection = get_connection()

    try:

        row = connection.execute("""
            SELECT

                COUNT(*) AS total_orders,

                COALESCE(SUM(
                    CASE
                        WHEN status != 'Cancelled'
                        THEN total_amount
                        ELSE 0
                    END
                ), 0) AS total_revenue,

                COALESCE(AVG(
                    CASE
                        WHEN status != 'Cancelled'
                        THEN total_amount
                    END
                ), 0) AS average_order_value,

                COALESCE(SUM(
                    CASE
                        WHEN status = 'Pending'
                        THEN 1 ELSE 0
                    END
                ), 0) AS pending_orders,

                COALESCE(SUM(
                    CASE
                        WHEN status = 'Delivered'
                        THEN 1 ELSE 0
                    END
                ), 0) AS delivered_orders,

                COALESCE(SUM(
                    CASE
                        WHEN status = 'Cancelled'
                        THEN 1 ELSE 0
                    END
                ), 0) AS cancelled_orders

            FROM orders
        """).fetchone()

        return {
            "total_orders": row["total_orders"],
            "total_revenue": round(row["total_revenue"], 2),
            "average_order_value": round(
                row["average_order_value"], 2
            ),
            "pending_orders": row["pending_orders"],
            "delivered_orders": row["delivered_orders"],
            "cancelled_orders": row["cancelled_orders"]
        }

    finally:

        connection.close()


# ============================================================
# USER ACCOUNTS
# ============================================================

def create_user(name, email, password_hash, role="customer"):
    """
    Creates a new user account.

    Passwords must be hashed before calling this function.
    Use Werkzeug generate_password_hash() in app.py.
    """

    if not all([
        isinstance(name, str) and name.strip(),
        isinstance(email, str) and email.strip(),
        isinstance(password_hash, str) and password_hash
    ]):

        return False

    if role not in {"customer", "admin"}:
        return False

    connection = get_connection()

    try:

        connection.execute("""
            INSERT INTO users (
                name,
                email,
                password_hash,
                role,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            name.strip(),
            email.strip().lower(),
            password_hash,
            role,
            datetime.now(timezone.utc).isoformat()
        ))

        connection.commit()

        return True

    except sqlite3.IntegrityError:

        connection.rollback()
        return False

    finally:

        connection.close()


def get_user_by_email(email):

    if not isinstance(email, str) or not email.strip():
        return None

    connection = get_connection()

    try:

        row = connection.execute("""
            SELECT
                user_id,
                name,
                email,
                password_hash,
                role,
                created_at
            FROM users
            WHERE email = ? COLLATE NOCASE
        """, (email.strip(),)).fetchone()

        return dict(row) if row else None

    finally:

        connection.close()


def get_user_by_id(user_id):

    connection = get_connection()

    try:

        row = connection.execute("""
            SELECT
                user_id,
                name,
                email,
                role,
                created_at
            FROM users
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        return dict(row) if row else None

    finally:

        connection.close()


# ============================================================
# CUSTOMER ORDER HISTORY
# ============================================================

def get_orders_by_user(user_id):
    """
    Returns only the orders belonging to a particular user.
    Includes individual order items.
    """

    connection = get_connection()

    try:

        orders = connection.execute("""
            SELECT *
            FROM orders
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,)).fetchall()

        results = []

        for order in orders:

            result = dict(order)

            items = connection.execute("""
                SELECT
                    product_id,
                    product_name,
                    unit_price,
                    quantity,
                    subtotal
                FROM order_items
                WHERE order_id = ?
                ORDER BY order_item_id
            """, (order["order_id"],)).fetchall()

            result["items"] = [
                dict(item)
                for item in items
            ]

            results.append(result)

        return results

    finally:

        connection.close()


# ============================================================
# MAIN EXECUTION
# ============================================================

if __name__ == "__main__":

    create_database()

    print("\nSHOPSMART DATABASE STATUS")

    products = get_all_product_objects()

    for product in products:

        print(
            f"ID: {product.product_id} | "
            f"Name: {product.name} | "
            f"Price: ₹{product.price} | "
            f"Stock: {product.stock_quantity}"
        )

    print("\nTotal products:", len(products))

    print("\nInventory Summary:")
    print(get_inventory_summary())

    print("\nOrder Summary:")
    print(get_order_summary())

    print("\nLow Stock Products:")

    for product in get_low_stock_products():
        print(product)