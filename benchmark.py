
import random
import time
import statistics
import csv
import sys
from pathlib import Path

from product import Product
from bst import ProductBST
from avl import ProductAVL


# ==========================================
# SHOPSMART 2.0 - ADVANCED BENCHMARK
# Random vs Sorted Insertion
# ==========================================

DATASET_SIZES = [100, 500, 1000, 2000]
SEARCH_REPETITIONS = 500
RANDOM_SEED = 42

# Recursive BST insertion needs a higher limit
sys.setrecursionlimit(10000)

OUTPUT_FILE = Path(__file__).parent / "benchmark_results.csv"


def generate_products(size):
    """Generate products with unique IDs."""

    return [
        Product(
            product_id,
            f"Product {product_id}",
            100 + product_id,
            "Electronics"
        )
        for product_id in range(1, size + 1)
    ]


def linear_search(products, product_id):
    """Find a product using Linear Search."""

    for product in products:
        if product.product_id == product_id:
            return product

    return None


def measure_search(search_function, search_ids):
    """Measure average search time in microseconds."""

    timings = []

    for product_id in search_ids:
        start = time.perf_counter()
        result = search_function(product_id)
        end = time.perf_counter()

        if result is None:
            raise RuntimeError(
                f"Product {product_id} was not found."
            )

        timings.append(end - start)

    return statistics.mean(timings) * 1_000_000


def build_bst(products):
    """Build an ordinary BST."""

    tree = ProductBST()

    for product in products:
        tree.insert(product)

    return tree


def build_avl(products):
    """Build a self-balancing AVL Tree."""

    tree = ProductAVL()
    tree.load_products(products)

    return tree


def run_experiment(size, insertion_order):
    """Run one experiment for a given insertion order."""

    products = generate_products(size)

    if insertion_order == "Random":
        random.shuffle(products)

    elif insertion_order == "Sorted":
        products.sort(key=lambda product: product.product_id)

    # Build both trees
    bst = build_bst(products)
    avl = build_avl(products)

    # Search IDs in random order
    search_ids = [
        random.randint(1, size)
        for _ in range(SEARCH_REPETITIONS)
    ]

    # Measure search performance
    linear_time = measure_search(
        lambda product_id: linear_search(
            products, product_id
        ),
        search_ids
    )

    bst_time = measure_search(
        bst.search,
        search_ids
    )

    avl_time = measure_search(
        avl.search,
        search_ids
    )

    # Validate AVL
    avl_valid = avl.validate()

    if not avl_valid:
        raise RuntimeError("AVL validation failed!")

    return {
        "dataset_size": size,
        "insertion_order": insertion_order,
        "linear_search_us": round(linear_time, 4),
        "bst_search_us": round(bst_time, 4),
        "avl_search_us": round(avl_time, 4),
        "avl_valid": avl_valid
    }


def save_results(results):
    """Export benchmark results to CSV."""

    fieldnames = [
        "dataset_size",
        "insertion_order",
        "linear_search_us",
        "bst_search_us",
        "avl_search_us",
        "avl_valid"
    ]

    with OUTPUT_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(results)


def run_benchmark():

    random.seed(RANDOM_SEED)

    results = []

    print("\n" + "=" * 85)
    print("       SHOPSMART 2.0 - ADVANCED PERFORMANCE BENCHMARK")
    print("=" * 85)

    print("\nAverage search time in microseconds (µs)")
    print("Lower time means faster searching.\n")

    header = (
        f"{'Size':<9}"
        f"{'Order':<12}"
        f"{'Linear':<16}"
        f"{'BST':<16}"
        f"{'AVL':<16}"
        f"{'AVL Valid':<10}"
    )

    print(header)
    print("-" * 85)

    for size in DATASET_SIZES:

        for order in ["Random", "Sorted"]:

            result = run_experiment(size, order)
            results.append(result)

            print(
                f"{result['dataset_size']:<9}"
                f"{result['insertion_order']:<12}"
                f"{result['linear_search_us']:<16.2f}"
                f"{result['bst_search_us']:<16.2f}"
                f"{result['avl_search_us']:<16.2f}"
                f"{str(result['avl_valid']):<10}"
            )

    print("-" * 85)

    save_results(results)

    print("\nBenchmark completed successfully!")
    print("CSV results saved to:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    run_benchmark()
