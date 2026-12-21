
document.addEventListener("DOMContentLoaded", () => {
    const status = document.getElementById("benchmarkStatus");
    const refreshButton = document.getElementById("refreshBenchmarkButton");
    const orderFilter = document.getElementById("benchmarkOrderFilter");

    const totalExperiments = document.getElementById("totalExperiments");
    const largestDataset = document.getElementById("largestDataset");
    const avlValidation = document.getElementById("avlValidation");

    const chart = document.getElementById("benchmarkChart");
    const tableBody = document.getElementById("benchmarkTableBody");

    let benchmarkData = [];

    async function loadBenchmark() {
        status.textContent = "Loading benchmark results...";

        try {
            const response = await fetch("/api/benchmark");

            if (!response.ok) {
                throw new Error("Could not load benchmark data.");
            }

            const data = await response.json();

            benchmarkData = Array.isArray(data)
                ? data
                : (data.results || []);

            if (benchmarkData.length === 0) {
                throw new Error("No benchmark experiments found.");
            }

            renderSummary();
            renderChart();
            renderTable();

            status.textContent = "Benchmark results loaded successfully.";
        } catch (error) {
            status.textContent = error.message;
            chart.textContent = "Benchmark chart unavailable.";
            tableBody.innerHTML =
                '<tr><td colspan="6">Unable to load benchmark results.</td></tr>';
        }
    }

    function renderSummary() {
        totalExperiments.textContent = benchmarkData.length;

        const largest = Math.max(
            ...benchmarkData.map(item => Number(item.dataset_size))
        );

        largestDataset.textContent =
            largest.toLocaleString("en-IN");

        const allValid = benchmarkData.every(
            item => item.avl_valid === true ||
                    String(item.avl_valid).toLowerCase() === "true"
        );

        avlValidation.textContent = allValid ? "Passed" : "Check Failed";
    }

    function renderChart() {
        chart.innerHTML = "";

        const selectedOrder = orderFilter.value;

        const filteredData = benchmarkData.filter(
            item => item.insertion_order.toLowerCase() ===
                    selectedOrder.toLowerCase()
        );

        if (filteredData.length === 0) {
            chart.textContent = "No experiments available for this selection.";
            return;
        }

        filteredData.sort(
            (a, b) => Number(a.dataset_size) - Number(b.dataset_size)
        );

        filteredData.forEach(item => {
            const row = document.createElement("div");
            row.className = "benchmark-row";

            const heading = document.createElement("h4");
            heading.textContent =
                `${Number(item.dataset_size).toLocaleString("en-IN")} Products`;

            row.appendChild(heading);

            const algorithms = [
                {
                    name: "Linear Search",
                    value: Number(item.linear_search_us),
                    className: "linear-fill"
                },
                {
                    name: "BST",
                    value: Number(item.bst_search_us),
                    className: "bst-fill"
                },
                {
                    name: "AVL Tree",
                    value: Number(item.avl_search_us),
                    className: "avl-fill"
                }
            ];

            const maximum = Math.max(
                ...algorithms.map(a => a.value),
                0.01
            );

            algorithms.forEach(algorithm => {
                const series = document.createElement("div");
                series.className = "benchmark-series";

                const label = document.createElement("span");
                label.className = "benchmark-series-label";
                label.textContent = algorithm.name;

                const track = document.createElement("div");
                track.className = "benchmark-track";

                const fill = document.createElement("div");
                fill.className =
                    `benchmark-fill ${algorithm.className}`;

                fill.style.width =
                    `${Math.max((algorithm.value / maximum) * 100, 1)}%`;

                const value = document.createElement("span");
                value.className = "benchmark-value";
                value.textContent = `${algorithm.value.toFixed(2)} µs`;

                track.appendChild(fill);
                series.append(label, track, value);
                row.appendChild(series);
            });

            chart.appendChild(row);
        });
    }

    function renderTable() {
        tableBody.innerHTML = "";

        const sortedData = [...benchmarkData].sort((a, b) => {
            const sizeDifference =
                Number(a.dataset_size) - Number(b.dataset_size);

            if (sizeDifference !== 0) return sizeDifference;

            return a.insertion_order.localeCompare(b.insertion_order);
        });

        sortedData.forEach(item => {
            const row = document.createElement("tr");

            const values = [
                Number(item.dataset_size).toLocaleString("en-IN"),
                item.insertion_order,
                `${Number(item.linear_search_us).toFixed(2)} µs`,
                `${Number(item.bst_search_us).toFixed(2)} µs`,
                `${Number(item.avl_search_us).toFixed(2)} µs`,
                String(item.avl_valid).toLowerCase() === "true"
                    ? "Yes"
                    : "No"
            ];

            values.forEach(value => {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            tableBody.appendChild(row);
        });
    }

    orderFilter.addEventListener("change", renderChart);
    refreshButton.addEventListener("click", loadBenchmark);

    loadBenchmark();
});
