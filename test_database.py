
from database import (
    add_product,
    get_all_products,
    get_product,
    update_price,
    delete_product
)

print("TEST 1: Retrieve all products")

products = get_all_products()
print("Total products:", len(products))


print("\nTEST 2: Search product")

product = get_product(101)
print("Product found:", product)


print("\nTEST 3: Add a temporary product")

result = add_product(
    999,
    "Test Keyboard",
    1500,
    "Electronics"
)

print("Product added:", result)


print("\nTEST 4: Update temporary product")

result = update_price(999, 1800)
print("Price updated:", result)


print("\nTEST 5: Delete temporary product")

result = delete_product(999)
print("Product deleted:", result)


print("\nTEST 6: Verify deletion")

print("Product after deletion:", get_product(999))


