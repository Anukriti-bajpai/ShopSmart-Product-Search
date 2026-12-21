
# ============================================================
# ShopSmart 2.1 - Product Model
# Product Information + Inventory Management
# ============================================================


class Product:

    LOW_STOCK_THRESHOLD = 10

    def __init__(
        self,
        product_id,
        name,
        price,
        category="Other",
        stock_quantity=20
    ):

        self.product_id = int(product_id)

        self.name = str(name).strip()

        self.price = float(price)

        self.category = str(category).strip() or "Other"

        self.stock_quantity = int(stock_quantity)

        # Validate product details

        if self.product_id <= 0:
            raise ValueError("Product ID must be positive.")

        if not self.name:
            raise ValueError("Product name is required.")

        if self.price <= 0:
            raise ValueError("Product price must be positive.")

        if self.stock_quantity < 0:
            raise ValueError("Stock quantity cannot be negative.")


    # ========================================================
    # INVENTORY STATUS
    # ========================================================

    @property
    def in_stock(self):

        return self.stock_quantity > 0


    @property
    def low_stock(self):

        return (
            0 < self.stock_quantity
            <= self.LOW_STOCK_THRESHOLD
        )


    @property
    def stock_status(self):

        if self.stock_quantity == 0:

            return "Out of Stock"

        elif self.low_stock:

            return "Low Stock"

        return "In Stock"


    # ========================================================
    # UPDATE STOCK
    # ========================================================

    def update_stock(self, quantity):

        quantity = int(quantity)

        if quantity < 0:

            raise ValueError(
                "Stock quantity cannot be negative."
            )

        self.stock_quantity = quantity


    # ========================================================
    # CHANGE STOCK
    # ========================================================

    def adjust_stock(self, quantity_change):

        new_quantity = (
            self.stock_quantity + int(quantity_change)
        )

        if new_quantity < 0:

            raise ValueError(
                "Insufficient stock available."
            )

        self.stock_quantity = new_quantity


    # ========================================================
    # CONVERT PRODUCT INTO DICTIONARY
    # ========================================================

    def to_dict(self):

        return {

            "product_id": self.product_id,

            "name": self.name,

            "price": self.price,

            "category": self.category,

            "stock_quantity": self.stock_quantity,

            "in_stock": self.in_stock,

            "low_stock": self.low_stock,

            "stock_status": self.stock_status

        }


    # ========================================================
    # CREATE PRODUCT FROM SAVED DICTIONARY
    # ========================================================

    @classmethod
    def from_dict(cls, data):

        return cls(

            data["product_id"],

            data["name"],

            data["price"],

            data.get("category", "Other"),

            data.get("stock_quantity", 20)

        )


    # ========================================================
    # DISPLAY PRODUCT DETAILS
    # ========================================================

    def __str__(self):

        return (

            f"ID: {self.product_id} | "

            f"Name: {self.name} | "

            f"Price: ₹{self.price:.2f} | "

            f"Category: {self.category} | "

            f"Stock: {self.stock_quantity} | "

            f"Status: {self.stock_status}"

        )
