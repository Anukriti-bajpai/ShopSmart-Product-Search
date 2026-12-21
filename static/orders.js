
document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // SHOPSMART - ADMIN ORDER MANAGEMENT
    // ==========================================

    const API_URL = "/api/orders";
    const STATS_URL = "/api/order-stats";

    const STATUSES = [
        "Pending",
        "Processing",
        "Shipped",
        "Delivered",
        "Cancelled"
    ];

    let orders = [];

    // ==========================================
    // CREATE DASHBOARD INTERFACE
    // ==========================================

    function createDashboard() {

        if (document.getElementById("ordersDashboard")) return;

        const dashboard = document.createElement("section");

        dashboard.id = "ordersDashboard";
        dashboard.className = "inventory-section";

        dashboard.innerHTML = `
            <div class="section-heading">
                <h2>Order Management Dashboard</h2>
                <p>Monitor customer orders and manage order fulfilment.</p>
            </div>

            <div class="inventory-toolbar">
                <span id="ordersStatus">Loading orders...</span>
                <button id="refreshOrdersButton" type="button">
                    Refresh Orders
                </button>
            </div>

            <div class="inventory-summary">

                <div class="inventory-card">
                    <p>Total Orders</p>
                    <h3 id="orderTotalCount">0</h3>
                </div>

                <div class="inventory-card">
                    <p>Total Revenue</p>
                    <h3 id="orderRevenue">₹0</h3>
                </div>

                <div class="inventory-card">
                    <p>Average Order Value</p>
                    <h3 id="averageOrderValue">₹0</h3>
                </div>

                <div class="inventory-card inventory-warning">
                    <p>Pending Orders</p>
                    <h3 id="pendingOrderCount">0</h3>
                </div>

                <div class="inventory-card inventory-highlight">
                    <p>Completed Orders</p>
                    <h3 id="completedOrderCount">0</h3>
                </div>

            </div>

            <div class="inventory-panel">

                <h3>Customer Orders</h3>

                <div class="order-controls">

                    <input
                        type="search"
                        id="orderSearchInput"
                        placeholder="Search by Order ID or customer name..."
                    >

                    <select id="orderStatusFilter">
                        <option value="all">All Statuses</option>
                        ${STATUSES.map(status =>
                            `<option value="${status}">${status}</option>`
                        ).join("")}
                    </select>

                </div>

                <div class="inventory-table-wrapper">

                    <table class="inventory-table">

                        <thead>
                            <tr>
                                <th>Order ID</th>
                                <th>Customer</th>
                                <th>Date</th>
                                <th>Total Amount</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody id="ordersTableBody">
                            <tr>
                                <td colspan="6">Loading orders...</td>
                            </tr>
                        </tbody>

                    </table>

                </div>

            </div>

            <div class="inventory-panel" id="orderDetailsPanel" hidden>
                <div class="order-details-heading">
                    <h3>Order Details</h3>
                    <button id="closeOrderDetails" type="button">
                        Close
                    </button>
                </div>

                <div id="orderDetailsContent"></div>
            </div>

            <p id="orderActionMessage" role="status" aria-live="polite"></p>
        `;

        const footer = document.querySelector(".footer");

        if (footer) {
            footer.before(dashboard);
        } else {
            document.querySelector("main").appendChild(dashboard);
        }

        document.getElementById("refreshOrdersButton")
            .addEventListener("click", loadOrders);

        document.getElementById("orderSearchInput")
            .addEventListener("input", renderOrders);

        document.getElementById("orderStatusFilter")
            .addEventListener("change", renderOrders);

        document.getElementById("closeOrderDetails")
            .addEventListener("click", () => {
                document.getElementById("orderDetailsPanel").hidden = true;
            });
    }

    // ==========================================
    // HELPER FUNCTIONS
    // ==========================================

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[character]);
    }

    function formatPrice(value) {
        return Number(value || 0).toLocaleString("en-IN", {
            style: "currency",
            currency: "INR",
            minimumFractionDigits: 2
        });
    }

    function formatDate(value) {

        if (!value) return "—";

        const date = new Date(value);

        if (Number.isNaN(date.getTime())) return "—";

        return date.toLocaleString("en-IN", {
            dateStyle: "medium",
            timeStyle: "short"
        });
    }

    function statusClass(status) {
        return String(status || "")
            .toLowerCase()
            .replace(/\s+/g, "-");
    }

    // ==========================================
    // LOAD ORDER STATISTICS
    // ==========================================

    async function loadOrderStats() {

        try {

            const response = await fetch(STATS_URL);

            if (!response.ok) {
                throw new Error("Unable to load order statistics.");
            }

            const stats = await response.json();

            document.getElementById("orderTotalCount").textContent =
                stats.total_orders ?? 0;

            document.getElementById("orderRevenue").textContent =
                formatPrice(stats.total_revenue);

            document.getElementById("averageOrderValue").textContent =
                formatPrice(stats.average_order_value);

            document.getElementById("pendingOrderCount").textContent =
                stats.pending_orders ?? 0;

            document.getElementById("completedOrderCount").textContent =
                stats.delivered_orders ?? 0;

        } catch (error) {
            console.error("Order statistics error:", error);
        }
    }

    // ==========================================
    // LOAD ALL ORDERS
    // ==========================================

    async function loadOrders() {

        const statusElement = document.getElementById("ordersStatus");
        const tableBody = document.getElementById("ordersTableBody");

        statusElement.textContent = "Loading orders...";

        try {

            const response = await fetch(API_URL);

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || "Unable to load orders.");
            }

            orders = Array.isArray(result.orders)
                ? result.orders
                : [];

            renderOrders();

            await loadOrderStats();

            statusElement.textContent =
                `${orders.length} order(s) found`;

        } catch (error) {

            statusElement.textContent = error.message;

            tableBody.innerHTML = `
                <tr>
                    <td colspan="6">${escapeHTML(error.message)}</td>
                </tr>
            `;

            console.error(error);
        }
    }

    // ==========================================
    // DISPLAY ORDERS
    // ==========================================

    function renderOrders() {

        const tableBody = document.getElementById("ordersTableBody");

        const searchTerm = document.getElementById("orderSearchInput")
            .value.trim().toLowerCase();

        const selectedStatus = document.getElementById("orderStatusFilter")
            .value;

        const filteredOrders = orders.filter(order => {

            const matchesSearch =
                String(order.order_id).toLowerCase().includes(searchTerm) ||
                String(order.customer_name).toLowerCase().includes(searchTerm);

            const matchesStatus =
                selectedStatus === "all" ||
                order.status === selectedStatus;

            return matchesSearch && matchesStatus;
        });

        if (filteredOrders.length === 0) {

            tableBody.innerHTML = `
                <tr>
                    <td colspan="6">No matching orders found.</td>
                </tr>
            `;

            return;
        }

        tableBody.innerHTML = filteredOrders.map(order => {

            const finalState =
                ["Cancelled", "Delivered"].includes(order.status);

            return `
                <tr>

                    <td>
                        <strong>${escapeHTML(order.order_id)}</strong>
                    </td>

                    <td>${escapeHTML(order.customer_name)}</td>

                    <td>${escapeHTML(formatDate(order.created_at))}</td>

                    <td>${formatPrice(order.total_amount)}</td>

                    <td>
                        <span class="inventory-status-badge order-status-${statusClass(order.status)}">
                            ${escapeHTML(order.status)}
                        </span>
                    </td>

                    <td>
                        <div class="order-actions">

                            <button
                                type="button"
                                class="view-order-button"
                                data-order-id="${escapeHTML(order.order_id)}">
                                View
                            </button>

                            <select
                                class="order-status-select"
                                data-order-id="${escapeHTML(order.order_id)}"
                                ${finalState ? "disabled" : ""}>

                                ${STATUSES.map(status => `
                                    <option
                                        value="${status}"
                                        ${order.status === status ? "selected" : ""}>
                                        ${status}
                                    </option>
                                `).join("")}

                            </select>

                        </div>
                    </td>

                </tr>
            `;

        }).join("");

        tableBody.querySelectorAll(".view-order-button")
            .forEach(button => {
                button.addEventListener("click", () => {
                    viewOrder(button.dataset.orderId);
                });
            });

        tableBody.querySelectorAll(".order-status-select")
            .forEach(select => {
                select.addEventListener("change", () => {
                    updateOrderStatus(
                        select.dataset.orderId,
                        select.value
                    );
                });
            });
    }

    // ==========================================
    // VIEW ORDER DETAILS
    // ==========================================

    async function viewOrder(orderId) {

        const panel = document.getElementById("orderDetailsPanel");
        const content = document.getElementById("orderDetailsContent");

        panel.hidden = false;
        content.innerHTML = "<p>Loading order details...</p>";

        try {

            const response = await fetch(
                `${API_URL}/${encodeURIComponent(orderId)}`
            );

            const order = await response.json();

            if (!response.ok) {
                throw new Error(order.error || "Unable to load order.");
            }

            content.innerHTML = `

                <div class="order-customer-details">

                    <p><strong>Order ID:</strong>
                        ${escapeHTML(order.order_id)}</p>

                    <p><strong>Customer:</strong>
                        ${escapeHTML(order.customer_name)}</p>

                    <p><strong>Email:</strong>
                        ${escapeHTML(order.customer_email)}</p>

                    <p><strong>Phone:</strong>
                        ${escapeHTML(order.customer_phone)}</p>

                    <p><strong>Address:</strong>
                        ${escapeHTML(order.shipping_address)}</p>

                    <p><strong>Order Date:</strong>
                        ${escapeHTML(formatDate(order.created_at))}</p>

                    <p><strong>Status:</strong>
                        ${escapeHTML(order.status)}</p>

                </div>

                <h4>Ordered Products</h4>

                <div class="inventory-table-wrapper">

                    <table class="inventory-table">

                        <thead>
                            <tr>
                                <th>Product</th>
                                <th>Product ID</th>
                                <th>Quantity</th>
                                <th>Unit Price</th>
                                <th>Subtotal</th>
                            </tr>
                        </thead>

                        <tbody>
                            ${(order.items || []).map(item => `
                                <tr>
                                    <td>${escapeHTML(item.product_name)}</td>
                                    <td>${escapeHTML(item.product_id)}</td>
                                    <td>${escapeHTML(item.quantity)}</td>
                                    <td>${formatPrice(item.unit_price)}</td>
                                    <td>${formatPrice(item.subtotal)}</td>
                                </tr>
                            `).join("")}
                        </tbody>

                    </table>

                </div>

                <h3 class="order-detail-total">
                    Order Total: ${formatPrice(order.total_amount)}
                </h3>
            `;

            panel.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

        } catch (error) {

            content.textContent = error.message;

        }
    }

    // ==========================================
    // UPDATE ORDER STATUS
    // ==========================================

    async function updateOrderStatus(orderId, newStatus) {

        const message = document.getElementById("orderActionMessage");

        if (!STATUSES.includes(newStatus)) return;

        if (newStatus === "Cancelled") {

            const confirmed = window.confirm(
                "Cancel this order? The ordered stock will be restored."
            );

            if (!confirmed) {
                renderOrders();
                return;
            }
        }

        message.textContent = "Updating order status...";

        try {

            const response = await fetch(
                `${API_URL}/${encodeURIComponent(orderId)}/status`,
                {
                    method: "PATCH",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        status: newStatus
                    })
                }
            );

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.error || "Unable to update order status."
                );
            }

            message.textContent = "Order status updated successfully.";

            await loadOrders();

            // Refresh product and inventory information.
            if (typeof loadProducts === "function") {
                await loadProducts();
            }

            const refreshInventory =
                document.getElementById("refreshInventoryButton");

            if (refreshInventory) {
                refreshInventory.click();
            }

        } catch (error) {

            message.textContent = error.message;

            await loadOrders();

            console.error("Order update error:", error);
        }
    }

    // ==========================================
    // INITIALIZE
    // ==========================================

    createDashboard();
    loadOrders();

});
