# ============================================================
# SHOPSMART 2.3 - FLASK APPLICATION
# ============================================================

from flask import Flask, jsonify, request, render_template, session
from pathlib import Path
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

import os
import csv
import time

from product import Product
from product_manager import ProductManager

from database import (
    create_database,
    place_order,
    get_all_orders,
    get_order_details,
    update_order_status,
    get_order_summary,
    create_user,
    get_user_by_email,
    get_user_by_id,
    get_orders_by_user
)


# ============================================================
# APPLICATION CONFIGURATION
# ============================================================

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "shopsmart-local-development-key-change-before-deployment"
)

create_database()
manager = ProductManager()


# ============================================================
# AUTHENTICATION AND ROLE-BASED ACCESS CONTROL
# ============================================================

def _get_session_user():
    """Return the current database user, or None for an invalid session."""
    user_id = session.get("user_id")

    if not user_id:
        return None

    user = get_user_by_id(user_id)

    if not user:
        session.clear()
        return None

    return user


def login_required(view_function):
    @wraps(view_function)
    def wrapper(*args, **kwargs):
        if _get_session_user() is None:
            return jsonify({
                "error": "Please log in to continue."
            }), 401

        return view_function(*args, **kwargs)

    return wrapper


def admin_required(view_function):
    @wraps(view_function)
    def wrapper(*args, **kwargs):
        user = _get_session_user()

        if user is None:
            return jsonify({
                "error": "Please log in first."
            }), 401

        if user.get("role") != "admin":
            return jsonify({
                "error": "Admin access required."
            }), 403

        return view_function(*args, **kwargs)

    return wrapper


BENCHMARK_FILE = Path(__file__).parent / "benchmark_results.csv"


# ============================================================
# HOME PAGE
# ============================================================

@app.route("/")
def home():
    return render_template("index.html")


# ============================================================
# USER REGISTRATION
# ============================================================

@app.route("/api/register", methods=["POST"])
def register_api():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not name or not email or not isinstance(password, str) or not password:
        return jsonify({
            "error": "Name, email and password are required."
        }), 400

    if "@" not in email or "." not in email:
        return jsonify({
            "error": "Enter a valid email address."
        }), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must contain at least 8 characters."
        }), 400

    password_hash = generate_password_hash(password)

    success = create_user(
        name,
        email,
        password_hash,
        role="customer"
    )

    if not success:
        return jsonify({
            "error": "Email already registered or account could not be created."
        }), 409

    return jsonify({
        "message": "Account created successfully. You can now log in."
    }), 201


# ============================================================
# USER LOGIN
# ============================================================

@app.route("/api/login", methods=["POST"])
def login_api():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip()
    password = data.get("password", "")

    if not email or not isinstance(password, str) or not password:
        return jsonify({
            "error": "Email and password are required."
        }), 400

    user = get_user_by_email(email)

    if not user or not check_password_hash(
        user["password_hash"],
        password
    ):
        return jsonify({
            "error": "Invalid email or password."
        }), 401

    session.clear()
    session["user_id"] = user["user_id"]
    session["user_role"] = user["role"]

    return jsonify({
        "message": "Login successful.",
        "user": {
            "user_id": user["user_id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"]
        }
    })


# ============================================================
# USER LOGOUT
# ============================================================

@app.route("/api/logout", methods=["POST"])
def logout_api():

    session.clear()

    return jsonify({
        "message": "Logged out successfully."
    })


# ============================================================
# CURRENT USER
# ============================================================

@app.route("/api/me", methods=["GET"])
def current_user_api():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "logged_in": False
        })

    user = get_user_by_id(user_id)

    if not user:
        session.clear()

        return jsonify({
            "logged_in": False
        })

    return jsonify({
        "logged_in": True,
        "user": user
    })


# ============================================================
# CUSTOMER ORDER HISTORY
# ============================================================

@app.route("/api/my-orders", methods=["GET"])
@login_required
def my_orders_api():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "error": "Please log in first."
        }), 401

    orders = get_orders_by_user(user_id)

    return jsonify({
        "total_orders": len(orders),
        "orders": orders
    })


# ============================================================
# GET ALL PRODUCTS / ADD PRODUCT
# ============================================================

@app.route("/api/products", methods=["GET", "POST"])
def products_api():

    if request.method == "GET":

        products = [
            product.to_dict()
            for product in manager.get_products()
        ]

        return jsonify(products)

    # Product creation is restricted to administrators.
    # Product browsing stays public.
    current_user = _get_session_user()

    if current_user is None:
        return jsonify({
            "error": "Please log in first."
        }), 401

    if current_user.get("role") != "admin":
        return jsonify({
            "error": "Admin access required."
        }), 403

    data = request.get_json(silent=True) or {}

    try:

        product_id = int(data["product_id"])
        name = str(data["name"]).strip()
        price = float(data["price"])

        category = str(
            data.get("category", "Other")
        ).strip() or "Other"

        stock_quantity = int(
            data.get("stock_quantity", 20)
        )

        if product_id <= 0:
            return jsonify({
                "error": "Product ID must be positive."
            }), 400

        if not name:
            return jsonify({
                "error": "Product name is required."
            }), 400

        if price <= 0:
            return jsonify({
                "error": "Price must be positive."
            }), 400

        if stock_quantity < 0:
            return jsonify({
                "error": "Stock cannot be negative."
            }), 400

        product = Product(
            product_id,
            name,
            price,
            category,
            stock_quantity
        )

        success = manager.add_new_product(product)

        if not success:
            return jsonify({
                "error": "Product ID already exists."
            }), 409

        return jsonify(product.to_dict()), 201

    except KeyError as error:

        return jsonify({
            "error": f"Missing field: {error.args[0]}"
        }), 400

    except (ValueError, TypeError) as error:

        return jsonify({
            "error": str(error)
        }), 400


# ============================================================
# INTELLIGENT PRODUCT SEARCH API
# ============================================================

@app.route("/api/search", methods=["GET"])
def intelligent_search():

    start_time = time.perf_counter()

    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()

    min_price = request.args.get("min_price")
    max_price = request.args.get("max_price")

    sort_by = request.args.get(
        "sort",
        "relevance"
    ).strip().lower()

    allowed_sorts = {
        "relevance",
        "price_asc",
        "price_desc",
        "name_asc"
    }

    if sort_by not in allowed_sorts:
        return jsonify({
            "error": "Invalid sort option.",
            "allowed_options": sorted(allowed_sorts)
        }), 400

    try:

        if min_price is not None:
            min_price = float(min_price)

            if min_price < 0:
                raise ValueError

        if max_price is not None:
            max_price = float(max_price)

            if max_price < 0:
                raise ValueError

        if (
            min_price is not None
            and max_price is not None
            and min_price > max_price
        ):
            return jsonify({
                "error": "Minimum price cannot exceed maximum price."
            }), 400

    except (ValueError, TypeError):

        return jsonify({
            "error": "Enter valid non-negative price filters."
        }), 400

    products = manager.get_products()
    matched_products = []

    for product in products:

        product_name = product.name.lower()
        search_query = query.lower()

        if search_query:

            if product_name == search_query:
                relevance_score = 0

            elif product_name.startswith(search_query):
                relevance_score = 1

            elif search_query in product_name:
                relevance_score = 2

            else:
                continue

        else:
            relevance_score = 3

        if category:
            if product.category.strip().lower() != category.lower():
                continue

        if min_price is not None and float(product.price) < min_price:
            continue

        if max_price is not None and float(product.price) > max_price:
            continue

        matched_products.append((relevance_score, product))

    if sort_by == "relevance":

        matched_products.sort(
            key=lambda item: (
                item[0],
                item[1].name.lower()
            )
        )

    elif sort_by == "price_asc":

        matched_products.sort(
            key=lambda item: item[1].price
        )

    elif sort_by == "price_desc":

        matched_products.sort(
            key=lambda item: item[1].price,
            reverse=True
        )

    elif sort_by == "name_asc":

        matched_products.sort(
            key=lambda item: item[1].name.lower()
        )

    results = [
        product.to_dict()
        for score, product in matched_products
    ]

    execution_time = (
        time.perf_counter() - start_time
    ) * 1000

    return jsonify({
        "query": query,
        "category": category or None,
        "total_results": len(results),
        "sort": sort_by,
        "search_time_ms": round(execution_time, 4),
        "results": results
    })
# ============================================================
# INVENTORY DASHBOARD API
# ============================================================

@app.route("/api/inventory", methods=["GET"])
@admin_required
def inventory_api():

    try:

        manager.refresh_index()

        summary = manager.get_inventory_stats()

        products = [
            product.to_dict()
            for product in manager.get_products()
        ]

        return jsonify({
            "summary": summary,
            "products": products
        })

    except Exception:

        app.logger.exception("Inventory dashboard error")

        return jsonify({
            "error": "Unable to retrieve inventory information."
        }), 500


# ============================================================
# LOW STOCK PRODUCTS API
# ============================================================

@app.route("/api/inventory/low-stock", methods=["GET"])
@admin_required
def low_stock_api():

    try:

        threshold = int(
            request.args.get(
                "threshold",
                manager.LOW_STOCK_THRESHOLD
            )
        )

        if threshold < 0:
            return jsonify({
                "error": "Threshold cannot be negative."
            }), 400

        products = [
            product.to_dict()
            for product in manager.get_low_stock_items(threshold)
        ]

        return jsonify({
            "threshold": threshold,
            "total_low_stock": len(products),
            "products": products
        })

    except (ValueError, TypeError):

        return jsonify({
            "error": "Enter a valid stock threshold."
        }), 400


# ============================================================
# UPDATE PRODUCT INVENTORY
# ============================================================

@app.route("/api/inventory/<int:product_id>", methods=["PUT"])
@admin_required
def update_inventory(product_id):

    data = request.get_json(silent=True) or {}

    manager.refresh_index()

    product = manager.search_product(product_id)

    if product is None:
        return jsonify({
            "error": "Product not found."
        }), 404

    if "stock_quantity" in data and "quantity_change" in data:
        return jsonify({
            "error": "Provide either stock_quantity or quantity_change, not both."
        }), 400

    if "stock_quantity" in data:

        try:

            quantity = int(data["stock_quantity"])

            if quantity < 0:
                raise ValueError

        except (ValueError, TypeError):

            return jsonify({
                "error": "Stock quantity must be a non-negative integer."
            }), 400

        success = manager.change_product_stock(
            product_id,
            quantity
        )

    elif "quantity_change" in data:

        try:

            quantity_change = int(data["quantity_change"])

        except (ValueError, TypeError):

            return jsonify({
                "error": "Quantity change must be an integer."
            }), 400

        success = manager.adjust_product_stock(
            product_id,
            quantity_change
        )

    else:

        return jsonify({
            "error": "Provide stock_quantity or quantity_change."
        }), 400

    if not success:
        return jsonify({
            "error": "Unable to update inventory."
        }), 400

    updated_product = manager.search_product(product_id)

    return jsonify({
        "message": "Inventory updated successfully.",
        "product": updated_product.to_dict()
    })


# ============================================================
# SEARCH PRODUCT BY ID - AVL TREE
# ============================================================

@app.route("/api/products/<int:product_id>", methods=["GET"])
def get_product(product_id):

    manager.refresh_index()

    product = manager.search_product(product_id)

    if product is None:
        return jsonify({
            "error": "Product not found."
        }), 404

    return jsonify(product.to_dict())


# ============================================================
# UPDATE PRODUCT PRICE
# ============================================================

@app.route("/api/products/<int:product_id>", methods=["PUT"])
@admin_required
def update_product(product_id):

    data = request.get_json(silent=True) or {}

    try:

        price = float(data["price"])

        if price <= 0:
            return jsonify({
                "error": "Price must be positive."
            }), 400

        success = manager.change_product_price(
            product_id,
            price
        )

        if not success:
            return jsonify({
                "error": "Product not found."
            }), 404

        updated_product = manager.search_product(product_id)

        return jsonify(updated_product.to_dict())

    except KeyError:

        return jsonify({
            "error": "Price is required."
        }), 400

    except (ValueError, TypeError):

        return jsonify({
            "error": "Enter a valid price."
        }), 400


# ============================================================
# DELETE PRODUCT
# ============================================================

@app.route("/api/products/<int:product_id>", methods=["DELETE"])
@admin_required
def delete_product(product_id):

    success = manager.remove_product(product_id)

    if success:
        return jsonify({
            "message": "Product deleted successfully."
        })

    return jsonify({
        "error": "Product not found."
    }), 404


# ============================================================
# PRODUCT ANALYTICS API
# ============================================================

@app.route("/api/stats", methods=["GET"])
def product_stats():

    manager.refresh_index()

    products = manager.get_products()

    if not products:
        return jsonify({
            "total_products": 0,
            "average_price": 0,
            "minimum_price": 0,
            "maximum_price": 0,
            "total_catalog_value": 0,
            "cheapest_product": None,
            "most_expensive_product": None,
            "category_distribution": {}
        })

    prices = [
        float(product.price)
        for product in products
    ]

    cheapest = min(
        products,
        key=lambda p: p.price
    )

    expensive = max(
        products,
        key=lambda p: p.price
    )

    category_distribution = {}

    for product in products:

        category = product.category.strip().title()

        category_distribution[category] = (
            category_distribution.get(category, 0) + 1
        )

    return jsonify({
        "total_products": len(products),

        "average_price": round(
            sum(prices) / len(prices), 2
        ),

        "minimum_price": round(min(prices), 2),
        "maximum_price": round(max(prices), 2),
        "total_catalog_value": round(sum(prices), 2),

        "cheapest_product": cheapest.to_dict(),
        "most_expensive_product": expensive.to_dict(),

        "category_distribution": category_distribution
    })
# ============================================================
# SEARCH PERFORMANCE BENCHMARK API
# ============================================================

@app.route("/api/benchmark", methods=["GET"])
def benchmark_api():

    if not BENCHMARK_FILE.exists():
        return jsonify({
            "error": "Benchmark results file not found. Run benchmark.py first."
        }), 404

    try:

        results = []

        with BENCHMARK_FILE.open(
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.DictReader(file)

            required_columns = {
                "dataset_size",
                "insertion_order",
                "linear_search_us",
                "bst_search_us",
                "avl_search_us",
                "avl_valid"
            }

            if not required_columns.issubset(
                set(reader.fieldnames or [])
            ):
                return jsonify({
                    "error": "Benchmark CSV has an unexpected format."
                }), 500

            for row in reader:

                results.append({
                    "dataset_size": int(row["dataset_size"]),
                    "insertion_order": row["insertion_order"],
                    "linear_search_us": float(row["linear_search_us"]),
                    "bst_search_us": float(row["bst_search_us"]),
                    "avl_search_us": float(row["avl_search_us"]),
                    "avl_valid": (
                        row["avl_valid"].strip().lower() == "true"
                    )
                })

        return jsonify({
            "total_experiments": len(results),
            "results": results
        })

    except (ValueError, KeyError, OSError) as error:

        return jsonify({
            "error": f"Unable to read benchmark results: {str(error)}"
        }), 500


# ============================================================
# PLACE CUSTOMER ORDER
# ============================================================

@app.route("/api/orders", methods=["POST"])
def create_order_api():

    data = request.get_json(silent=True) or {}

    required_fields = [
        "customer_name",
        "customer_email",
        "customer_phone",
        "shipping_address",
        "items"
    ]

    missing_fields = [
        field
        for field in required_fields
        if field not in data
    ]

    if missing_fields:
        return jsonify({
            "success": False,
            "error": "Missing required fields.",
            "missing_fields": missing_fields
        }), 400

    customer_name = str(data["customer_name"]).strip()
    customer_email = str(data["customer_email"]).strip()
    customer_phone = str(data["customer_phone"]).strip()
    shipping_address = str(data["shipping_address"]).strip()
    items = data["items"]

    if not all([
        customer_name,
        customer_email,
        customer_phone,
        shipping_address
    ]):
        return jsonify({
            "success": False,
            "error": "Customer details cannot be empty."
        }), 400

    if "@" not in customer_email or "." not in customer_email:
        return jsonify({
            "success": False,
            "error": "Enter a valid email address."
        }), 400

    if len(customer_phone) < 7:
        return jsonify({
            "success": False,
            "error": "Enter a valid phone number."
        }), 400

    result = place_order(
        customer_name=customer_name,
        customer_email=customer_email,
        customer_phone=customer_phone,
        shipping_address=shipping_address,
        items=items,
        user_id=session.get("user_id")
    )

    if not result["success"]:
        return jsonify(result), 400

    manager.refresh_index()

    return jsonify(result), 201


# ============================================================
# GET ALL ORDERS
# ============================================================

@app.route("/api/orders", methods=["GET"])
@admin_required
def orders_api():

    try:

        orders = get_all_orders()

        return jsonify({
            "total_orders": len(orders),
            "orders": orders
        })

    except Exception:

        app.logger.exception("Unable to retrieve orders")

        return jsonify({
            "error": "Unable to retrieve orders."
        }), 500


# ============================================================
# GET ORDER DETAILS
# ============================================================

@app.route("/api/orders/<string:order_id>", methods=["GET"])
@admin_required
def order_details_api(order_id):

    order = get_order_details(order_id)

    if order is None:
        return jsonify({
            "error": "Order not found."
        }), 404

    return jsonify(order)


# ============================================================
# UPDATE ORDER STATUS
# ============================================================

@app.route(
    "/api/orders/<string:order_id>/status",
    methods=["PATCH"]
)
@admin_required
def update_order_status_api(order_id):

    data = request.get_json(silent=True) or {}

    new_status = data.get("status")

    if not isinstance(new_status, str):
        return jsonify({
            "error": "Order status is required."
        }), 400

    new_status = new_status.strip().title()

    allowed_statuses = {
        "Pending",
        "Processing",
        "Shipped",
        "Delivered",
        "Cancelled"
    }

    if new_status not in allowed_statuses:
        return jsonify({
            "error": "Invalid order status.",
            "allowed_statuses": sorted(allowed_statuses)
        }), 400

    current_order = get_order_details(order_id)

    if current_order is None:
        return jsonify({
            "error": "Order not found."
        }), 404

    if current_order["status"] == "Cancelled":
        return jsonify({
            "error": "Cancelled orders cannot be changed."
        }), 400

    if current_order["status"] == "Delivered":
        return jsonify({
            "error": "Delivered orders cannot be changed."
        }), 400

    success = update_order_status(
        order_id,
        new_status
    )

    if not success:
        return jsonify({
            "error": "Unable to update order status."
        }), 400

    manager.refresh_index()

    return jsonify({
        "message": "Order status updated successfully.",
        "order": get_order_details(order_id)
    })


# ============================================================
# ORDER STATISTICS API
# ============================================================

@app.route("/api/order-stats", methods=["GET"])
@admin_required
def order_stats_api():

    try:

        return jsonify(get_order_summary())

    except Exception:

        app.logger.exception("Order statistics error")

        return jsonify({
            "error": "Unable to retrieve order statistics."
        }), 500


# ============================================================
# RUN FLASK APPLICATION
# ============================================================

if __name__ == "__main__":

    print("\n" + "=" * 55)
    print("SHOPSMART 2.3 - ORDER MANAGEMENT EDITION")
    print("=" * 55)

    print("Database products:", manager.get_product_count())
    print("AVL validation:", manager.avl.validate())

    print("Inventory summary:", manager.get_inventory_stats())
    print("Order summary:", get_order_summary())

    print("Benchmark file exists:", BENCHMARK_FILE.exists())

    print("Flask application starting...")

    app.run(
        debug=True,
        use_reloader=False
    )
    
    # ============================================================
# SEARCH PERFORMANCE BENCHMARK API
# ============================================================

@app.route("/api/benchmark", methods=["GET"])
def benchmark_api():

    if not BENCHMARK_FILE.exists():
        return jsonify({
            "error": "Benchmark results file not found. Run benchmark.py first."
        }), 404

    try:

        results = []

        with BENCHMARK_FILE.open(
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.DictReader(file)

            required_columns = {
                "dataset_size",
                "insertion_order",
                "linear_search_us",
                "bst_search_us",
                "avl_search_us",
                "avl_valid"
            }

            if not required_columns.issubset(
                set(reader.fieldnames or [])
            ):
                return jsonify({
                    "error": "Benchmark CSV has an unexpected format."
                }), 500

            for row in reader:

                results.append({
                    "dataset_size": int(row["dataset_size"]),
                    "insertion_order": row["insertion_order"],
                    "linear_search_us": float(row["linear_search_us"]),
                    "bst_search_us": float(row["bst_search_us"]),
                    "avl_search_us": float(row["avl_search_us"]),
                    "avl_valid": (
                        row["avl_valid"].strip().lower() == "true"
                    )
                })

        return jsonify({
            "total_experiments": len(results),
            "results": results
        })

    except (ValueError, KeyError, OSError) as error:

        return jsonify({
            "error": f"Unable to read benchmark results: {str(error)}"
        }), 500


# ============================================================
# PLACE CUSTOMER ORDER
# ============================================================

@app.route("/api/orders", methods=["POST"])
def create_order_api():

    data = request.get_json(silent=True) or {}

    required_fields = [
        "customer_name",
        "customer_email",
        "customer_phone",
        "shipping_address",
        "items"
    ]

    missing_fields = [
        field
        for field in required_fields
        if field not in data
    ]

    if missing_fields:
        return jsonify({
            "success": False,
            "error": "Missing required fields.",
            "missing_fields": missing_fields
        }), 400

    customer_name = str(data["customer_name"]).strip()
    customer_email = str(data["customer_email"]).strip()
    customer_phone = str(data["customer_phone"]).strip()
    shipping_address = str(data["shipping_address"]).strip()
    items = data["items"]

    if not all([
        customer_name,
        customer_email,
        customer_phone,
        shipping_address
    ]):
        return jsonify({
            "success": False,
            "error": "Customer details cannot be empty."
        }), 400

    if "@" not in customer_email or "." not in customer_email:
        return jsonify({
            "success": False,
            "error": "Enter a valid email address."
        }), 400

    if len(customer_phone) < 7:
        return jsonify({
            "success": False,
            "error": "Enter a valid phone number."
        }), 400

    result = place_order(
        customer_name=customer_name,
        customer_email=customer_email,
        customer_phone=customer_phone,
        shipping_address=shipping_address,
        items=items,
        user_id=session.get("user_id")
    )

    if not result["success"]:
        return jsonify(result), 400

    manager.refresh_index()

    return jsonify(result), 201


# ============================================================
# GET ALL ORDERS
# ============================================================

@app.route("/api/orders", methods=["GET"])
@admin_required
def orders_api():

    try:

        orders = get_all_orders()

        return jsonify({
            "total_orders": len(orders),
            "orders": orders
        })

    except Exception:

        app.logger.exception("Unable to retrieve orders")

        return jsonify({
            "error": "Unable to retrieve orders."
        }), 500


# ============================================================
# GET ORDER DETAILS
# ============================================================

@app.route("/api/orders/<string:order_id>", methods=["GET"])
@admin_required
def order_details_api(order_id):

    order = get_order_details(order_id)

    if order is None:
        return jsonify({
            "error": "Order not found."
        }), 404

    return jsonify(order)


# ============================================================
# UPDATE ORDER STATUS
# ============================================================

@app.route(
    "/api/orders/<string:order_id>/status",
    methods=["PATCH"]
)
@admin_required
def update_order_status_api(order_id):

    data = request.get_json(silent=True) or {}

    new_status = data.get("status")

    if not isinstance(new_status, str):
        return jsonify({
            "error": "Order status is required."
        }), 400

    new_status = new_status.strip().title()

    allowed_statuses = {
        "Pending",
        "Processing",
        "Shipped",
        "Delivered",
        "Cancelled"
    }

    if new_status not in allowed_statuses:
        return jsonify({
            "error": "Invalid order status.",
            "allowed_statuses": sorted(allowed_statuses)
        }), 400

    current_order = get_order_details(order_id)

    if current_order is None:
        return jsonify({
            "error": "Order not found."
        }), 404

    if current_order["status"] == "Cancelled":
        return jsonify({
            "error": "Cancelled orders cannot be changed."
        }), 400

    if current_order["status"] == "Delivered":
        return jsonify({
            "error": "Delivered orders cannot be changed."
        }), 400

    success = update_order_status(
        order_id,
        new_status
    )

    if not success:
        return jsonify({
            "error": "Unable to update order status."
        }), 400

    manager.refresh_index()

    return jsonify({
        "message": "Order status updated successfully.",
        "order": get_order_details(order_id)
    })


# ============================================================
# ORDER STATISTICS API
# ============================================================

@app.route("/api/order-stats", methods=["GET"])
@admin_required
def order_stats_api():

    try:

        return jsonify(get_order_summary())

    except Exception:

        app.logger.exception("Order statistics error")

        return jsonify({
            "error": "Unable to retrieve order statistics."
        }), 500


# ============================================================
# RUN FLASK APPLICATION
# ============================================================

if __name__ == "__main__":

    print("\n" + "=" * 55)
    print("SHOPSMART 2.3 - ORDER MANAGEMENT EDITION")
    print("=" * 55)

    print("Database products:", manager.get_product_count())
    print("AVL validation:", manager.avl.validate())

    print("Inventory summary:", manager.get_inventory_stats())
    print("Order summary:", get_order_summary())

    print("Benchmark file exists:", BENCHMARK_FILE.exists())

    print("Flask application starting...")

    app.run(
        debug=True,
        use_reloader=False
    )