
# ============================================================
# SHOPSMART 2.3 - PRODUCT MANAGER
# SQLite + AVL Tree + Inventory + Order Synchronisation
# ============================================================

from database import (
    create_database,
    get_all_product_objects,
    add_product,
    get_product_object,
    update_price,
    delete_product,
    update_stock,
    adjust_stock,
    get_stock_quantity,
    get_low_stock_products,
    get_inventory_summary
)

from avl import ProductAVL


class ProductManager:

    LOW_STOCK_THRESHOLD = 10

    def __init__(self):

        create_database()

        # Initialize AVL search index
        self.avl = ProductAVL()

        # Load database products into AVL
        self.refresh_index()

    # --------------------------------------------------------
    # REFRESH AVL INDEX FROM SQLITE
    # --------------------------------------------------------

    def refresh_index(self):

        """
        Rebuild the AVL index using the latest SQLite records.

        A fresh AVL tree prevents stale product objects from
        remaining after inventory or order operations.
        """

        products = get_all_product_objects()

        # Create a completely fresh AVL tree
        self.avl = ProductAVL()

        # Load the latest database records
        self.avl.load_products(products)

        return self.avl.count()

    # --------------------------------------------------------
    # ADD PRODUCT
    # --------------------------------------------------------

    def add_new_product(self, product):

        success = add_product(
            product.product_id,
            product.name,
            product.price,
            product.category,
            product.stock_quantity
        )

        if not success:
            return False

        self.refresh_index()

        return True

    # --------------------------------------------------------
    # SEARCH PRODUCT
    # --------------------------------------------------------

    def search_product(self, product_id):

        return self.avl.search(product_id)

    # --------------------------------------------------------
    # UPDATE PRODUCT PRICE
    # --------------------------------------------------------

    def change_product_price(self, product_id, new_price):

        product = self.avl.search(product_id)

        if product is None:
            return False

        success = update_price(
            product_id,
            new_price
        )

        if success:
            self.refresh_index()

        return success

    # --------------------------------------------------------
    # UPDATE STOCK TO AN EXACT QUANTITY
    # --------------------------------------------------------

    def change_product_stock(self, product_id, new_quantity):

        product = self.avl.search(product_id)

        if product is None:
            return False

        try:

            new_quantity = int(new_quantity)

            if new_quantity < 0:
                return False

        except (ValueError, TypeError):
            return False

        success = update_stock(
            product_id,
            new_quantity
        )

        if success:
            self.refresh_index()

        return success

    # --------------------------------------------------------
    # INCREASE OR DECREASE STOCK
    # --------------------------------------------------------

    def adjust_product_stock(self, product_id, quantity_change):

        product = self.avl.search(product_id)

        if product is None:
            return False

        try:

            quantity_change = int(quantity_change)

        except (ValueError, TypeError):
            return False

        success = adjust_stock(
            product_id,
            quantity_change
        )

        if success:
            self.refresh_index()

        return success

    # --------------------------------------------------------
    # GET PRODUCT STOCK
    # --------------------------------------------------------

    def get_product_stock(self, product_id):

        return get_stock_quantity(product_id)

    # --------------------------------------------------------
    # CHECK PRODUCT AVAILABILITY
    # --------------------------------------------------------

    def is_product_available(self, product_id, quantity=1):

        product = self.avl.search(product_id)

        if product is None:
            return False

        try:

            quantity = int(quantity)

        except (ValueError, TypeError):
            return False

        if quantity <= 0:
            return False

        return product.stock_quantity >= quantity

    # --------------------------------------------------------
    # GET LOW STOCK PRODUCTS
    # --------------------------------------------------------

    def get_low_stock_items(self, threshold=None):

        if threshold is None:
            threshold = self.LOW_STOCK_THRESHOLD

        rows = get_low_stock_products(threshold)

        from database import row_to_product

        return [
            row_to_product(row)
            for row in rows
        ]

    # --------------------------------------------------------
    # GET INVENTORY SUMMARY
    # --------------------------------------------------------

    def get_inventory_stats(self):

        return get_inventory_summary(
            self.LOW_STOCK_THRESHOLD
        )

    # --------------------------------------------------------
    # DELETE PRODUCT
    # --------------------------------------------------------

    def remove_product(self, product_id):

        product = self.avl.search(product_id)

        if product is None:
            return False

        success = delete_product(product_id)

        if success:
            self.refresh_index()

        return success

    # --------------------------------------------------------
    # DISPLAY ALL PRODUCTS
    # --------------------------------------------------------

    def get_products(self):

        return self.avl.inorder()

    # --------------------------------------------------------
    # PRODUCT COUNT
    # --------------------------------------------------------

    def get_product_count(self):

        return self.avl.count()

    # --------------------------------------------------------
    # VALIDATE AVL TREE
    # --------------------------------------------------------

    def validate_index(self):

        return self.avl.validate()


# ============================================================
# INDEPENDENT INTEGRATION TEST
# ============================================================

if __name__ == "__main__":

    print("SHOPSMART 2.3 - PRODUCT MANAGER TEST")
    print("=" * 55)

    manager = ProductManager()

    print("\n1. Products loaded from SQLite:")

    for product in manager.get_products():
        print(product)

    print("\n2. Total products:")
    print(manager.get_product_count())

    print("\n3. Searching for product ID 101:")
    print(manager.search_product(101))

    print("\n4. Inventory summary:")
    print(manager.get_inventory_stats())

    print("\n5. Low stock products:")

    for product in manager.get_low_stock_items():
        print(product)

    print("\n6. AVL validation:")
    print(manager.validate_index())

    print("\nPRODUCT MANAGER TEST COMPLETED")

