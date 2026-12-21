
document.addEventListener("DOMContentLoaded", () => {

    const checkoutForm = document.getElementById("checkoutForm");
    const checkoutItems = document.getElementById("checkoutItems");
    const checkoutTotal = document.getElementById("checkoutTotal");
    const checkoutMessage = document.getElementById("checkoutMessage");
    const placeOrderButton = document.getElementById("placeOrderButton");

    const orderConfirmation = document.getElementById("orderConfirmation");
    const confirmedOrderId = document.getElementById("confirmedOrderId");
    const confirmedOrderTotal = document.getElementById("confirmedOrderTotal");

    const CART_KEY = "shopSmartCart";

    function getCart() {
        try {
            const cart = JSON.parse(localStorage.getItem(CART_KEY) || "[]");
            return Array.isArray(cart) ? cart : [];
        } catch (error) {
            console.error("Unable to read cart:", error);
            return [];
        }
    }

    function saveCart(cart) {
        localStorage.setItem(CART_KEY, JSON.stringify(cart));
    }

    function formatPrice(price) {
        return Number(price).toLocaleString("en-IN", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }

    function displayCheckoutSummary() {
        const cart = getCart();

        if (cart.length === 0) {
            checkoutItems.innerHTML = "<p>Your cart is empty.</p>";
            checkoutTotal.textContent = "0.00";
            placeOrderButton.disabled = true;
            return;
        }

        let total = 0;

        checkoutItems.innerHTML = cart.map(item => {
            const price = Number(item.price);
            const quantity = Number(item.quantity);
            const subtotal = price * quantity;

            total += subtotal;

            return `
                <div class="checkout-item">
                    <div>
                        <strong>${escapeHTML(item.name)}</strong>
                        <p>Quantity: ${quantity}</p>
                    </div>
                    <span>₹${formatPrice(subtotal)}</span>
                </div>
            `;
        }).join("");

        checkoutTotal.textContent = formatPrice(total);
        placeOrderButton.disabled = false;
    }

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[character]);
    }

    checkoutForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const cart = getCart();

        if (cart.length === 0) {
            checkoutMessage.textContent = "Your cart is empty. Add products first.";
            return;
        }

        const items = cart.map(item => ({
            product_id: item.product_id,
            quantity: Number(item.quantity)
        }));

        const orderData = {
            customer_name: document.getElementById("checkoutName").value.trim(),
            customer_email: document.getElementById("checkoutEmail").value.trim(),
            customer_phone: document.getElementById("checkoutPhone").value.trim(),
            shipping_address: document.getElementById("checkoutAddress").value.trim(),
            items: items
        };

        if (!orderData.customer_name ||
            !orderData.customer_email ||
            !orderData.customer_phone ||
            !orderData.shipping_address) {

            checkoutMessage.textContent = "Please complete all delivery details.";
            return;
        }

        placeOrderButton.disabled = true;
        placeOrderButton.textContent = "Processing Order...";
        checkoutMessage.textContent = "";

        try {
            const response = await fetch("/api/orders", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(orderData)
            });

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(
                    result.error || result.message || "Unable to place your order."
                );
            }

            // Clear cart only after successful order placement.
            saveCart([]);

            if (typeof updateCart === "function") {
                updateCart();
            }

            displayCheckoutSummary();

            checkoutForm.reset();

            confirmedOrderId.textContent = result.order_id;
            confirmedOrderTotal.textContent =
                "Order Total: ₹" + formatPrice(result.total_amount);

            orderConfirmation.hidden = false;

            checkoutMessage.textContent = "Your order has been placed successfully!";

            // Refresh product and inventory information.
            if (typeof loadProducts === "function") {
                await loadProducts();
            }

            window.scrollTo({
                top: orderConfirmation.getBoundingClientRect().top +
                     window.scrollY - 100,
                behavior: "smooth"
            });

        } catch (error) {
            checkoutMessage.textContent = error.message;
            console.error("Checkout error:", error);

        } finally {
            placeOrderButton.disabled = getCart().length === 0;
            placeOrderButton.textContent = "Place Order";
        }
    });

    // Refresh summary whenever the page loads.
    displayCheckoutSummary();

    // Update summary when cart contents change in another tab.
    window.addEventListener("storage", event => {
        if (event.key === CART_KEY) {
            displayCheckoutSummary();
        }
    });

});
