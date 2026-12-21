
document.addEventListener("DOMContentLoaded", () => {
    const inventoryStatus = document.getElementById("inventoryStatus");
    const refreshButton = document.getElementById("refreshInventoryButton");
    const applyThresholdButton = document.getElementById("applyThresholdButton");
    const thresholdInput = document.getElementById("stockThreshold");

    const summaryElements = {
        products: document.getElementById("inventoryTotalProducts"),
        units: document.getElementById("totalInventoryUnits"),
        value: document.getElementById("inventoryValue"),
        lowStock: document.getElementById("lowStockCount"),
        outOfStock: document.getElementById("outOfStockCount")
    };

    const lowStockContainer = document.getElementById("lowStockProducts");
    const tableBody = document.getElementById("inventoryTableBody");

    if (!tableBody || !lowStockContainer) {
        console.error("Inventory dashboard elements were not found.");
        return;
    }

    function showStatus(message, isError = false) {
        if (!inventoryStatus) return;

        inventoryStatus.textContent = message;
        inventoryStatus.style.color = isError ? "#dc2626" : "#16a34a";
    }

    function formatCurrency(value) {
        return new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2
        }).format(Number(value) || 0);
    }

    function createCell(text) {
        const cell = document.createElement("td");
        cell.textContent = text ?? "";
        return cell;
    }

    function createStatusBadge(product) {
        const badge = document.createElement("span");
        const status = product.stock_status || "In Stock";

        badge.textContent = status;
        badge.className = "inventory-status-badge";

        if (status === "Out of Stock") {
            badge.classList.add("stock-out");
        } else if (status === "Low Stock") {
            badge.classList.add("stock-low");
        } else {
            badge.classList.add("stock-in");
        }

        return badge;
    }

    async function updateSummary() {
        const response = await fetch("/api/inventory");

        if (!response.ok) {
            throw new Error("Could not load inventory summary.");
        }

        const data = await response.json();
        const summary = data.summary || {};

        if (summaryElements.products) {
            summaryElements.products.textContent =
                summary.total_products ?? 0;
        }

        if (summaryElements.units) {
            summaryElements.units.textContent =
                summary.total_units ?? 0;
        }

        if (summaryElements.value) {
            summaryElements.value.textContent =
                formatCurrency(summary.inventory_value);
        }

        if (summaryElements.lowStock) {
            summaryElements.lowStock.textContent =
                summary.low_stock_products ?? 0;
        }

        if (summaryElements.outOfStock) {
            summaryElements.outOfStock.textContent =
                summary.out_of_stock_products ?? 0;
        }

        renderInventoryTable(data.products || []);
    }

    function renderInventoryTable(products) {
        tableBody.replaceChildren();

        if (products.length === 0) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 6;
            cell.className = "inventory-empty";
            cell.textContent = "No products found.";

            row.appendChild(cell);
            tableBody.appendChild(row);
            return;
        }

        products.forEach(product => {
            const row = document.createElement("tr");

            row.appendChild(createCell(product.product_id));
            row.appendChild(createCell(product.name));
            row.appendChild(createCell(product.category));
            row.appendChild(createCell(formatCurrency(product.price)));
            row.appendChild(createCell(product.stock_quantity));

            const statusCell = document.createElement("td");
            statusCell.appendChild(createStatusBadge(product));
            row.appendChild(statusCell);

            const actionsCell = document.createElement("td");
            actionsCell.className = "inventory-actions";

            const quantityInput = document.createElement("input");
            quantityInput.type = "number";
            quantityInput.min = "0";
            quantityInput.step = "1";
            quantityInput.value = product.stock_quantity;
            quantityInput.className = "inventory-quantity-input";
            quantityInput.setAttribute(
                "aria-label",
                `New stock quantity for ${product.name}`
            );

            const updateButton = document.createElement("button");
            updateButton.type = "button";
            updateButton.textContent = "Update";
            updateButton.className = "inventory-update-button";

            updateButton.addEventListener("click", async () => {
                const quantity = Number(quantityInput.value);

                if (
                    !Number.isInteger(quantity) ||
                    quantity < 0
                ) {
                    showStatus(
                        "Enter a valid non-negative whole number.",
                        true
                    );
                    return;
                }

                updateButton.disabled = true;
                showStatus(`Updating stock for ${product.name}...`);

                try {
                    const response = await fetch(
                        `/api/inventory/${product.product_id}`,
                        {
                            method: "PUT",
                            headers: {
                                "Content-Type": "application/json"
                            },
                            body: JSON.stringify({
                                stock_quantity: quantity
                            })
                        }
                    );

                    const result = await response.json();

                    if (!response.ok) {
                        throw new Error(
                            result.error || "Stock update failed."
                        );
                    }

                    showStatus(
                        `Stock updated for ${product.name}.`
                    );

                    await loadInventory();
                } catch (error) {
                    showStatus(error.message, true);
                } finally {
                    updateButton.disabled = false;
                }
            });

            const decreaseButton = document.createElement("button");
            decreaseButton.type = "button";
            decreaseButton.textContent = "−";
            decreaseButton.className = "inventory-adjust-button";
            decreaseButton.setAttribute(
                "aria-label",
                `Decrease stock for ${product.name}`
            );

            decreaseButton.addEventListener("click", () => {
                quantityInput.value = Math.max(
                    0,
                    Number(quantityInput.value) - 1
                );
            });

            const increaseButton = document.createElement("button");
            increaseButton.type = "button";
            increaseButton.textContent = "+";
            increaseButton.className = "inventory-adjust-button";
            increaseButton.setAttribute(
                "aria-label",
                `Increase stock for ${product.name}`
            );

            increaseButton.addEventListener("click", () => {
                quantityInput.value =
                    Number(quantityInput.value) + 1;
            });

            actionsCell.appendChild(decreaseButton);
            actionsCell.appendChild(quantityInput);
            actionsCell.appendChild(increaseButton);
            actionsCell.appendChild(updateButton);

            row.appendChild(actionsCell);
            tableBody.appendChild(row);
        });
    }

    async function loadLowStock(threshold) {
        const response = await fetch(
            `/api/inventory/low-stock?threshold=${encodeURIComponent(threshold)}`
        );

        if (!response.ok) {
            throw new Error("Could not load low-stock products.");
        }

        const products = await response.json();
        lowStockContainer.replaceChildren();

        if (!Array.isArray(products) || products.length === 0) {
            const message = document.createElement("p");
            message.className = "inventory-empty";
            message.textContent = "No low-stock products. Great!";
            lowStockContainer.appendChild(message);
            return;
        }

        products.forEach(product => {
            const item = document.createElement("div");
            item.className = "low-stock-item";

            const name = document.createElement("strong");
            name.textContent = product.name;

            const quantity = document.createElement("span");
            quantity.textContent =
                `Stock remaining: ${product.stock_quantity}`;

            item.appendChild(name);
            item.appendChild(quantity);
            lowStockContainer.appendChild(item);
        });
    }

    async function loadInventory() {
        showStatus("Loading inventory...");

        try {
            const threshold = Number(thresholdInput?.value ?? 10);

            if (
                !Number.isInteger(threshold) ||
                threshold < 0
            ) {
                throw new Error(
                    "Stock threshold must be a non-negative whole number."
                );
            }

            await updateSummary();
            await loadLowStock(threshold);

            showStatus("Inventory dashboard updated successfully.");
        } catch (error) {
            showStatus(error.message, true);
            console.error("Inventory error:", error);
        }
    }

    if (refreshButton) {
        refreshButton.addEventListener("click", loadInventory);
    }

    if (applyThresholdButton) {
        applyThresholdButton.addEventListener("click", loadInventory);
    }

    loadInventory();
});
