
// ==========================================
// SHOPSMART 2.0 - ANALYTICS DASHBOARD
// Fetches real-time statistics from Flask
// ==========================================

const analyticsAPI = "/api/stats";

// Format numbers as Indian Rupees
function formatCurrency(value) {
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2
    }).format(value);
}

// Safely update text on the dashboard
function updateText(elementId, value) {
    const element = document.getElementById(elementId);

    if (element) {
        element.textContent = value;
    }
}

// Display category distribution as horizontal bars
function renderCategoryChart(categoryDistribution) {
    const chart = document.getElementById("categoryChart");

    if (!chart) return;

    chart.replaceChildren();

    const categories = Object.entries(categoryDistribution || {})
        .sort((a, b) => b[1] - a[1]);

    if (categories.length === 0) {
        chart.textContent = "No category data available.";
        return;
    }

    const maximumCount = Math.max(
        ...categories.map(category => category[1])
    );

    categories.forEach(([categoryName, count]) => {
        const row = document.createElement("div");
        row.className = "category-row";

        const label = document.createElement("div");
        label.className = "category-label";
        label.textContent = categoryName;

        const barContainer = document.createElement("div");
        barContainer.className = "category-bar-container";

        const bar = document.createElement("div");
        bar.className = "category-bar";

        const percentage = (count / maximumCount) * 100;
        bar.style.width = `${percentage}%`;

        const countLabel = document.createElement("span");
        countLabel.className = "category-count";
        countLabel.textContent = count;

        barContainer.appendChild(bar);
        row.appendChild(label);
        row.appendChild(barContainer);
        row.appendChild(countLabel);

        chart.appendChild(row);
    });
}

// Display cheapest and most expensive products
function renderProductHighlights(data) {
    const cheapest = data.cheapest_product;
    const expensive = data.most_expensive_product;

    if (cheapest) {
        updateText("cheapestProductName", cheapest.name);
        updateText(
            "cheapestProductCategory",
            `Category: ${cheapest.category}`
        );
        updateText(
            "cheapestProductPrice",
            formatCurrency(cheapest.price)
        );
    } else {
        updateText("cheapestProductName", "Not available");
        updateText("cheapestProductCategory", "Category: --");
        updateText("cheapestProductPrice", "--");
    }

    if (expensive) {
        updateText("expensiveProductName", expensive.name);
        updateText(
            "expensiveProductCategory",
            `Category: ${expensive.category}`
        );
        updateText(
            "expensiveProductPrice",
            formatCurrency(expensive.price)
        );
    } else {
        updateText("expensiveProductName", "Not available");
        updateText("expensiveProductCategory", "Category: --");
        updateText("expensiveProductPrice", "--");
    }
}

// Fetch analytics data from Flask
async function loadAnalytics() {
    const status = document.getElementById("analyticsStatus");
    const refreshButton = document.getElementById(
        "refreshAnalyticsButton"
    );

    if (status) {
        status.textContent = "Updating analytics...";
    }

    if (refreshButton) {
        refreshButton.disabled = true;
        refreshButton.textContent = "Refreshing...";
    }

    try {
        const response = await fetch(analyticsAPI);

        if (!response.ok) {
            throw new Error(
                `Analytics request failed: ${response.status}`
            );
        }

        const data = await response.json();

        // Update KPI cards
        updateText("totalProducts", data.total_products);
        updateText(
            "averagePrice",
            formatCurrency(data.average_price)
        );
        updateText(
            "minimumPrice",
            formatCurrency(data.minimum_price)
        );
        updateText(
            "maximumPrice",
            formatCurrency(data.maximum_price)
        );
        updateText(
            "totalCatalogValue",
            formatCurrency(data.total_catalog_value)
        );

        // Update category chart
        renderCategoryChart(data.category_distribution);

        // Update product highlights
        renderProductHighlights(data);

        if (status) {
            status.textContent =
                "Analytics updated successfully.";
        }

    } catch (error) {
        console.error("Analytics error:", error);

        if (status) {
            status.textContent =
                "Unable to load analytics. Please try again.";
        }

    } finally {
        if (refreshButton) {
            refreshButton.disabled = false;
            refreshButton.textContent = "Refresh Analytics";
        }
    }
}

// Refresh button
document
    .getElementById("refreshAnalyticsButton")
    .addEventListener("click", loadAnalytics);

// Load dashboard when the page opens
loadAnalytics();
