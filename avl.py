
# ============================================================
# ShopSmart 2.0 - AVL Tree Implementation
# Self-Balancing Product Search Index
# ============================================================

class AVLNode:
    def __init__(self, product):
        self.product = product
        self.left = None
        self.right = None
        self.height = 1


class ProductAVL:

    def __init__(self):
        self.root = None

    # --------------------------------------------------------
    # Basic AVL Operations
    # --------------------------------------------------------

    def height(self, node):
        return node.height if node else 0

    def balance(self, node):
        if node is None:
            return 0

        return self.height(node.left) - self.height(node.right)

    # --------------------------------------------------------
    # Rotations
    # --------------------------------------------------------

    def rotate_right(self, y):
        x = y.left
        subtree = x.right

        x.right = y
        y.left = subtree

        y.height = 1 + max(
            self.height(y.left),
            self.height(y.right)
        )

        x.height = 1 + max(
            self.height(x.left),
            self.height(x.right)
        )

        return x

    def rotate_left(self, x):
        y = x.right
        subtree = y.left

        y.left = x
        x.right = subtree

        x.height = 1 + max(
            self.height(x.left),
            self.height(x.right)
        )

        y.height = 1 + max(
            self.height(y.left),
            self.height(y.right)
        )

        return y

    # --------------------------------------------------------
    # Product Insertion
    # --------------------------------------------------------

    def insert(self, product):

        if self.search(product.product_id) is not None:
            raise ValueError("Product ID already exists.")

        self.root = self._insert(self.root, product)

    def _insert(self, node, product):

        if node is None:
            return AVLNode(product)

        if product.product_id < node.product.product_id:
            node.left = self._insert(node.left, product)
        else:
            node.right = self._insert(node.right, product)

        node.height = 1 + max(
            self.height(node.left),
            self.height(node.right)
        )

        balance = self.balance(node)

        # LL Case
        if balance > 1 and product.product_id < node.left.product.product_id:
            return self.rotate_right(node)

        # RR Case
        if balance < -1 and product.product_id > node.right.product.product_id:
            return self.rotate_left(node)

        # LR Case
        if balance > 1 and product.product_id > node.left.product.product_id:
            node.left = self.rotate_left(node.left)
            return self.rotate_right(node)

        # RL Case
        if balance < -1 and product.product_id < node.right.product.product_id:
            node.right = self.rotate_right(node.right)
            return self.rotate_left(node)

        return node

    # --------------------------------------------------------
    # Product Searching
    # --------------------------------------------------------

    def search(self, product_id):

        node = self.root
        product_id = int(product_id)

        while node:

            current_id = node.product.product_id

            if product_id == current_id:
                return node.product

            if product_id < current_id:
                node = node.left
            else:
                node = node.right

        return None

    # --------------------------------------------------------
    # Inorder Traversal
    # --------------------------------------------------------

    def inorder(self):

        products = []

        def traverse(node):

            if node:
                traverse(node.left)
                products.append(node.product)
                traverse(node.right)

        traverse(self.root)

        return products

    # --------------------------------------------------------
    # Product Deletion
    # --------------------------------------------------------

    def delete(self, product_id):

        product_id = int(product_id)

        if self.search(product_id) is None:
            return False

        self.root = self._delete(self.root, product_id)

        return True

    def _delete(self, node, product_id):

        if node is None:
            return None

        current_id = node.product.product_id

        if product_id < current_id:
            node.left = self._delete(node.left, product_id)

        elif product_id > current_id:
            node.right = self._delete(node.right, product_id)

        else:

            # Node has zero or one child
            if node.left is None:
                return node.right

            if node.right is None:
                return node.left

            # Find inorder successor
            successor = node.right

            while successor.left:
                successor = successor.left

            node.product = successor.product

            node.right = self._delete(
                node.right,
                successor.product.product_id
            )

        # Update height
        node.height = 1 + max(
            self.height(node.left),
            self.height(node.right)
        )

        balance = self.balance(node)

        # LL Case
        if balance > 1 and self.balance(node.left) >= 0:
            return self.rotate_right(node)

        # LR Case
        if balance > 1 and self.balance(node.left) < 0:
            node.left = self.rotate_left(node.left)
            return self.rotate_right(node)

        # RR Case
        if balance < -1 and self.balance(node.right) <= 0:
            return self.rotate_left(node)

        # RL Case
        if balance < -1 and self.balance(node.right) > 0:
            node.right = self.rotate_right(node.right)
            return self.rotate_left(node)

        return node

    # --------------------------------------------------------
    # NEW: Load Products into AVL Tree
    # --------------------------------------------------------

    def load_products(self, products):

        self.clear()

        for product in products:
            self.insert(product)

        return len(products)

    # --------------------------------------------------------
    # NEW: Clear and Rebuild Tree
    # --------------------------------------------------------

    def clear(self):
        self.root = None

    def rebuild(self, products):
        return self.load_products(products)

    # --------------------------------------------------------
    # NEW: Count Products
    # --------------------------------------------------------

    def count(self):

        def count_nodes(node):

            if node is None:
                return 0

            return (
                1
                + count_nodes(node.left)
                + count_nodes(node.right)
            )

        return count_nodes(self.root)

    # --------------------------------------------------------
    # NEW: Validate AVL Tree
    # --------------------------------------------------------

    def validate(self):

        def check(node, minimum, maximum):

            if node is None:
                return True, 0

            product_id = node.product.product_id

            # Check Binary Search Tree ordering
            if minimum is not None and product_id <= minimum:
                return False, 0

            if maximum is not None and product_id >= maximum:
                return False, 0

            left_valid, left_height = check(
                node.left, minimum, product_id
            )

            right_valid, right_height = check(
                node.right, product_id, maximum
            )

            actual_height = 1 + max(
                left_height,
                right_height
            )

            balanced = abs(left_height - right_height) <= 1

            height_correct = node.height == actual_height

            valid = (
                left_valid
                and right_valid
                and balanced
                and height_correct
            )

            return valid, actual_height

        is_valid, _ = check(self.root, None, None)

        return is_valid


# ============================================================
# Independent Testing
# ============================================================

if __name__ == "__main__":

    from database import get_all_product_objects

    print("SHOPSMART 2.0 - AVL TREE TEST")
    print("=" * 45)

    products = get_all_product_objects()

    avl = ProductAVL()

    loaded = avl.load_products(products)

    print("Products loaded:", loaded)
    print("Total products in AVL:", avl.count())
    print("AVL tree valid:", avl.validate())

    print("\nProducts in ascending ID order:")

    for product in avl.inorder():
        print(product)

    print("\nSearching for Product ID 101:")

    result = avl.search(101)
    print(result)

    print("\nTesting deletion of Product ID 106:")

    deleted = avl.delete(106)

    print("Deleted successfully:", deleted)
    print("Products remaining:", avl.count())
    print("AVL tree valid after deletion:", avl.validate())

    print("\nAVL TEST COMPLETED")

