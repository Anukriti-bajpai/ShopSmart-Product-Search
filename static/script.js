
// ============================================================
// ShopSmart 2.1 - Frontend JavaScript
// Intelligent Search + Filters + Shopping Cart
// ============================================================


// ============================================================
// GET HTML ELEMENTS
// ============================================================

const productsContainer = document.getElementById("productsContainer");
const productForm = document.getElementById("productForm");

const searchInput = document.getElementById("searchInput");
const searchButton = document.getElementById("searchButton");
const showAllButton = document.getElementById("showAllButton");

const categoryFilter = document.getElementById("categoryFilter");
const minPriceInput = document.getElementById("minPrice");
const maxPriceInput = document.getElementById("maxPrice");
const sortFilter = document.getElementById("sortFilter");

const applyFiltersButton = document.getElementById("applyFiltersButton");
const resultsCount = document.getElementById("resultsCount");

const message = document.getElementById("message");

const cartCount = document.getElementById("cartCount");
const cartItems = document.getElementById("cartItems");
const cartTotal = document.getElementById("cartTotal");


// ============================================================
// APPLICATION DATA
// ============================================================

let products = [];
let filteredProducts = [];
let cart = [];

let searchRequestNumber = 0;

try {

    cart = JSON.parse(localStorage.getItem("shopSmartCart")) || [];

    if (!Array.isArray(cart)) {
        cart = [];
    }

} catch (error) {

    cart = [];

}


// ============================================================
// PRODUCT IMAGE SELECTION
// ============================================================

function getProductImage(productName) {

    const name = productName.toLowerCase();

    if (name.includes("track")) {
        return "/static/images/tracksuit.jpeg";
    }

    if (name.includes("jean")) {
        return "/static/images/jeans.jpeg";
    }

    if (name.includes("bottle")) {
        return "/static/images/bottle.jpeg";
    }

    if (name.includes("shoe")) {
        return "/static/images/shoes.jpeg";
    }

    if (name.includes("headphone") || name.includes("headset")) {
        return "/static/images/headphones.jpeg";
    }

    if (name.includes("mouse")) {
        return "/static/images/mouse.jpeg";
    }

    if (name.includes("watch")) {
        return "/static/images/watch.jpeg";
    }

    if (name.includes("laptop")) {
        return "/static/images/laptop.jpg";
    }

    return "/static/images/laptop.jpg";
}


// ============================================================
// LOAD PRODUCTS FROM FLASK API
// ============================================================

async function loadProducts() {

    try {

        const response = await fetch("/api/products");

        if (!response.ok) {
            throw new Error("Could not load products.");
        }

        products = await response.json();

        populateCategories();

        await applyFilters();

    } catch (error) {

        message.textContent = error.message;

        resultsCount.textContent = "Unable to load products.";

    }
}


// ============================================================
// DYNAMIC CATEGORY DROPDOWN
// ============================================================

function populateCategories() {

    const selectedCategory = categoryFilter.value || "all";

    const categories = [
        ...new Set(
            products.map(product =>
                product.category.trim()
            )
        )
    ].sort((a, b) => a.localeCompare(b));

    categoryFilter.innerHTML = "";

    const allOption = document.createElement("option");

    allOption.value = "all";
    allOption.textContent = "All Categories";

    categoryFilter.appendChild(allOption);

    categories.forEach(category => {

        const option = document.createElement("option");

        option.value = category.toLowerCase();
        option.textContent = category;

        categoryFilter.appendChild(option);

    });

    const matchingOption = [...categoryFilter.options].find(
        option => option.value === selectedCategory
    );

    if (matchingOption) {
        categoryFilter.value = selectedCategory;
    }

}


// ============================================================
// DISPLAY PRODUCTS
// ============================================================

function displayProducts(productList) {

    productsContainer.innerHTML = "";

    if (productList.length === 0) {

        const emptyMessage = document.createElement("p");

        emptyMessage.textContent =
            "No products found. Try changing your filters.";

        productsContainer.appendChild(emptyMessage);

        return;
    }

    productList.forEach(product => {

        const card = document.createElement("div");

        card.className = "product-card";


        // Product image

        const image = document.createElement("img");

        image.src = getProductImage(product.name);

        image.alt = product.name;

        image.className = "product-image";

        image.onerror = function () {
            this.style.display = "none";
        };


        // Product name

        const title = document.createElement("h3");

        title.textContent = product.name;


        // Product ID

        const id = document.createElement("p");

        id.textContent = "Product ID: " + product.product_id;


        // Product price

        const price = document.createElement("p");

        price.className = "product-price";

        price.textContent = "₹" + Number(product.price).toFixed(2);


        // Product category

        const category = document.createElement("p");

        category.textContent = "Category: " + product.category;


        // Add to cart button

        const addToCartButton = document.createElement("button");

        addToCartButton.textContent = "Add to Cart";

        addToCartButton.className = "add-to-cart-button";

        addToCartButton.addEventListener("click", () => {

            addToCart(product);

        });


        // Delete button

        const deleteButton = document.createElement("button");

        deleteButton.textContent = "Delete Product";

        deleteButton.className = "delete-button";

        deleteButton.addEventListener("click", () => {

            deleteProduct(product.product_id);

        });


        // Assemble product card

        card.appendChild(image);

        card.appendChild(title);

        card.appendChild(id);

        card.appendChild(price);

        card.appendChild(category);

        card.appendChild(addToCartButton);

        card.appendChild(deleteButton);

        productsContainer.appendChild(card);

    });

}


// ============================================================
// SHOPSMART 2.1 - API-POWERED INTELLIGENT SEARCH
// ============================================================

async function applyFilters() {

    const currentRequest = ++searchRequestNumber;

    const searchTerm = searchInput.value.trim();

    const selectedCategory = categoryFilter.value;

    const minPriceValue = minPriceInput.value.trim();

    const maxPriceValue = maxPriceInput.value.trim();

    const minPrice = minPriceValue === ""
        ? null
        : Number(minPriceValue);

    const maxPrice = maxPriceValue === ""
        ? null
        : Number(maxPriceValue);


    // Validate price inputs

    if (
        (minPrice !== null &&
            (!Number.isFinite(minPrice) || minPrice < 0)) ||

        (maxPrice !== null &&
            (!Number.isFinite(maxPrice) || maxPrice < 0))
    ) {

        message.textContent =
            "Please enter valid non-negative prices.";

        return;
    }


    if (
        minPrice !== null &&
        maxPrice !== null &&
        minPrice > maxPrice
    ) {

        message.textContent =
            "Minimum price cannot exceed maximum price.";

        return;
    }


    message.textContent = "";


    // Map frontend sorting values to backend API values

    const sortMapping = {

        "default": "relevance",

        "price-low": "price_asc",

        "price-high": "price_desc",

        "name-asc": "name_asc",

        "name-desc": "name_asc"

    };


    const selectedSort = sortFilter.value;

    const apiSort = sortMapping[selectedSort] || "relevance";


    // Build API request parameters

    const params = new URLSearchParams();

    if (searchTerm) {
        params.append("q", searchTerm);
    }

    if (
        selectedCategory &&
        selectedCategory !== "all"
    ) {

        params.append("category", selectedCategory);

    }

    if (minPrice !== null) {
        params.append("min_price", minPrice);
    }

    if (maxPrice !== null) {
        params.append("max_price", maxPrice);
    }

    params.append("sort", apiSort);


    try {

        resultsCount.textContent = "Searching products...";


        // Call Flask intelligent search API

        const response = await fetch(
            `/api/search?${params.toString()}`
        );

        const result = await response.json();

        if (!response.ok) {

            throw new Error(
                result.error || "Search request failed."
            );

        }


        // Ignore outdated responses

        if (currentRequest !== searchRequestNumber) {
            return;
        }


        // Store returned products

        filteredProducts = result.results;


        // Descending alphabetical sorting

        if (selectedSort === "name-desc") {

            filteredProducts.sort(
                (a, b) => b.name.localeCompare(a.name)
            );

        }


        // Display products

        displayProducts(filteredProducts);


        // Display search statistics

        resultsCount.textContent =
            `Showing ${result.total_results} of ${products.length} products` +
            ` | Search time: ${result.search_time_ms} ms`;


    } catch (error) {

        if (currentRequest !== searchRequestNumber) {
            return;
        }

        message.textContent = error.message;

        resultsCount.textContent =
            "Unable to search products.";

    }

}


// ============================================================
// SEARCH BUTTON
// ============================================================

searchButton.addEventListener("click", () => {

    applyFilters();

});


// ============================================================
// LIVE SEARCH WHILE TYPING
// ============================================================

searchInput.addEventListener("input", () => {

    applyFilters();

});


// ============================================================
// PRESS ENTER TO SEARCH
// ============================================================

searchInput.addEventListener("keydown", event => {

    if (event.key === "Enter") {

        applyFilters();

    }

});


// ============================================================
// APPLY FILTERS BUTTON
// ============================================================

applyFiltersButton.addEventListener("click", () => {

    applyFilters();

});


// ============================================================
// AUTOMATIC FILTER UPDATES
// ============================================================

categoryFilter.addEventListener("change", applyFilters);

sortFilter.addEventListener("change", applyFilters);


// ============================================================
// CLEAR ALL FILTERS
// ============================================================

showAllButton.addEventListener("click", () => {

    searchInput.value = "";

    categoryFilter.value = "all";

    minPriceInput.value = "";

    maxPriceInput.value = "";

    sortFilter.value = "default";

    message.textContent = "";

    applyFilters();

});


// ============================================================
// ADD PRODUCT
// ============================================================

productForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    const product = {

        product_id: document.getElementById("productId").value,

        name: document.getElementById("productName").value,

        price: document.getElementById("productPrice").value,

        category:
            document.getElementById("productCategory").value || "Other"

    };

    try {

        const response = await fetch("/api/products", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(product)

        });

        const result = await response.json();

        if (!response.ok) {

            throw new Error(
                result.error || "Could not add product."
            );

        }

        message.textContent = "Product added successfully!";

        productForm.reset();

        await loadProducts();

    } catch (error) {

        message.textContent = error.message;

    }

});


// ============================================================
// SHOPPING CART - ADD PRODUCT
// ============================================================

function addToCart(product) {

    const existingItem = cart.find(item =>
        String(item.product_id) === String(product.product_id)
    );

    if (existingItem) {

        existingItem.quantity++;

    } else {

        cart.push({

            product_id: product.product_id,

            name: product.name,

            price: Number(product.price),

            category: product.category,

            quantity: 1

        });

    }

    saveCart();

    message.textContent = product.name + " added to cart!";

}


// ============================================================
// SAVE CART
// ============================================================

function saveCart() {

    localStorage.setItem(
        "shopSmartCart",
        JSON.stringify(cart)
    );

    updateCart();

}


// ============================================================
// DISPLAY CART
// ============================================================

function updateCart() {

    cartItems.innerHTML = "";

    const totalItems = cart.reduce(
        (sum, item) => sum + item.quantity,
        0
    );

    cartCount.textContent = totalItems;


    if (cart.length === 0) {

        cartItems.textContent = "Your cart is empty.";

        cartTotal.textContent = "0.00";

        return;

    }


    let totalPrice = 0;

    cart.forEach(item => {

        const itemTotal = item.price * item.quantity;

        totalPrice += itemTotal;


        const cartItem = document.createElement("div");

        cartItem.className = "cart-item";


        // Product name

        const name = document.createElement("h3");

        name.textContent = item.name;


        // Price

        const price = document.createElement("p");

        price.textContent =
            "Price: ₹" + item.price.toFixed(2);


        // Quantity

        const quantity = document.createElement("p");

        quantity.textContent =
            "Quantity: " + item.quantity;


        // Quantity controls

        const quantityControls = document.createElement("div");

        quantityControls.className = "quantity-controls";


        const decreaseButton = document.createElement("button");

        decreaseButton.textContent = "-";

        decreaseButton.addEventListener("click", () => {

            changeQuantity(item.product_id, -1);

        });


        const increaseButton = document.createElement("button");

        increaseButton.textContent = "+";

        increaseButton.addEventListener("click", () => {

            changeQuantity(item.product_id, 1);

        });


        quantityControls.appendChild(decreaseButton);

        quantityControls.appendChild(increaseButton);


        // Subtotal

        const subtotal = document.createElement("p");

        subtotal.textContent =
            "Subtotal: ₹" + itemTotal.toFixed(2);


        // Remove button

        const removeButton = document.createElement("button");

        removeButton.textContent = "Remove";

        removeButton.className = "remove-cart-button";

        removeButton.addEventListener("click", () => {

            removeFromCart(item.product_id);

        });


        cartItem.appendChild(name);

        cartItem.appendChild(price);

        cartItem.appendChild(quantity);

        cartItem.appendChild(quantityControls);

        cartItem.appendChild(subtotal);

        cartItem.appendChild(removeButton);

        cartItems.appendChild(cartItem);

    });


    cartTotal.textContent = totalPrice.toFixed(2);

}


// ============================================================
// CHANGE CART QUANTITY
// ============================================================

function changeQuantity(productId, change) {

    const item = cart.find(item =>
        String(item.product_id) === String(productId)
    );

    if (!item) {
        return;
    }

    item.quantity += change;

    if (item.quantity <= 0) {

        removeFromCart(productId);

        return;

    }

    saveCart();

}


// ============================================================
// REMOVE PRODUCT FROM CART
// ============================================================

function removeFromCart(productId) {

    cart = cart.filter(item =>
        String(item.product_id) !== String(productId)
    );

    saveCart();

}


// ============================================================
// DELETE PRODUCT FROM DATABASE
// ============================================================

async function deleteProduct(productId) {

    const confirmed = confirm(
        "Are you sure you want to delete this product?"
    );

    if (!confirmed) {
        return;
    }

    try {

        const response = await fetch(
            `/api/products/${productId}`,
            {
                method: "DELETE"
            }
        );

        const result = await response.json();

        if (!response.ok) {

            throw new Error(
                result.error || "Could not delete product."
            );

        }

        removeFromCart(productId);

        message.textContent = "Product deleted successfully!";

        await loadProducts();

    } catch (error) {

        message.textContent = error.message;

    }

}


// ============================================================
// INITIALIZE APPLICATION
// ============================================================

updateCart();

loadProducts();
