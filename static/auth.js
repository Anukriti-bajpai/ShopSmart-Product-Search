// ============================================================
// SHOPSMART - CUSTOMER AUTHENTICATION & ORDER HISTORY
// ============================================================

document.addEventListener("DOMContentLoaded", () => {

    const navbar = document.querySelector(".nav-links");

    if (!navbar) return;

    // --------------------------------------------------------
    // ADD ACCOUNT BUTTONS TO NAVIGATION
    // --------------------------------------------------------

    const accountLink = document.createElement("a");
    accountLink.href = "#account";
    accountLink.textContent = "My Account";

    const ordersLink = document.createElement("a");
    ordersLink.href = "#myOrders";
    ordersLink.textContent = "My Orders";

    const loginLink = document.createElement("a");
    loginLink.href = "#account";
    loginLink.textContent = "Login";

    navbar.append(accountLink, ordersLink, loginLink);

    // --------------------------------------------------------
    // CREATE ACCOUNT SECTION
    // --------------------------------------------------------

    const accountSection = document.createElement("section");

    accountSection.id = "account";
    accountSection.className = "account-section";

    accountSection.innerHTML = `
        <div class="section-heading">
            <h2>Your ShopSmart Account</h2>
            <p>Sign in or create an account to manage your orders.</p>
        </div>

        <div class="account-card">

            <div id="authForms">

                <div class="auth-tabs">
                    <button type="button" id="showLogin">
                        Login
                    </button>

                    <button type="button" id="showRegister">
                        Register
                    </button>
                </div>

                <form id="loginForm">

                    <h3>Welcome Back</h3>

                    <label>Email Address</label>
                    <input
                        type="email"
                        id="loginEmail"
                        required
                        autocomplete="email"
                    >

                    <label>Password</label>
                    <input
                        type="password"
                        id="loginPassword"
                        required
                        autocomplete="current-password"
                    >

                    <button type="submit">Login</button>

                </form>

                <form id="registerForm" hidden>

                    <h3>Create Your Account</h3>

                    <label>Full Name</label>
                    <input
                        type="text"
                        id="registerName"
                        required
                        maxlength="100"
                        autocomplete="name"
                    >

                    <label>Email Address</label>
                    <input
                        type="email"
                        id="registerEmail"
                        required
                        autocomplete="email"
                    >

                    <label>Password</label>
                    <input
                        type="password"
                        id="registerPassword"
                        required
                        minlength="8"
                        autocomplete="new-password"
                    >

                    <button type="submit">Create Account</button>

                </form>

                <p id="authMessage" role="status"></p>

            </div>

            <div id="loggedInPanel" hidden>

                <h3>Hello, <span id="accountName"></span>!</h3>

                <p id="accountEmail"></p>

                <p class="account-role">
                    Customer Account
                </p>

                <button type="button" id="logoutButton">
                    Logout
                </button>

            </div>

        </div>
    `;

    // --------------------------------------------------------
    // CREATE CUSTOMER ORDER HISTORY SECTION
    // --------------------------------------------------------

    const ordersSection = document.createElement("section");

    ordersSection.id = "myOrders";
    ordersSection.className = "account-section";

    ordersSection.innerHTML = `
        <div class="section-heading">
            <h2>My Orders</h2>
            <p>View your previous purchases and order status.</p>
        </div>

        <div class="account-card">

            <div class="orders-toolbar">
                <p id="myOrdersStatus">
                    Log in to view your orders.
                </p>

                <button type="button" id="refreshMyOrders">
                    Refresh Orders
                </button>
            </div>

            <div id="customerOrders">
                <p>Your order history will appear here.</p>
            </div>

        </div>
    `;

    const main = document.querySelector("main");

    const checkoutSection = document.getElementById("checkout");

    if (checkoutSection) {
        checkoutSection.after(accountSection, ordersSection);
    } else {
        main.append(accountSection, ordersSection);
    }

    // --------------------------------------------------------
    // ELEMENT REFERENCES
    // --------------------------------------------------------

    const loginForm = document.getElementById("loginForm");
    const registerForm = document.getElementById("registerForm");

    const authForms = document.getElementById("authForms");
    const loggedInPanel = document.getElementById("loggedInPanel");

    const authMessage = document.getElementById("authMessage");

    const customerOrders = document.getElementById("customerOrders");
    const myOrdersStatus = document.getElementById("myOrdersStatus");

    // --------------------------------------------------------
    // HELPER FUNCTIONS
    // --------------------------------------------------------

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
            currency: "INR"
        });
    }

    async function apiRequest(url, options = {}) {

        const response = await fetch(url, {
            credentials: "same-origin",
            ...options,
            headers: {
                ...(options.headers || {}),
                ...(options.body ? {
                    "Content-Type": "application/json"
                } : {})
            }
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.error || result.message || "Something went wrong."
            );
        }

        return result;
    }

    // --------------------------------------------------------
    // SHOW LOGIN FORM
    // --------------------------------------------------------

    document.getElementById("showLogin").addEventListener("click", () => {

        loginForm.hidden = false;
        registerForm.hidden = true;

        authMessage.textContent = "";

    });

    // --------------------------------------------------------
    // SHOW REGISTRATION FORM
    // --------------------------------------------------------

    document.getElementById("showRegister").addEventListener("click", () => {

        loginForm.hidden = true;
        registerForm.hidden = false;

        authMessage.textContent = "";

    });

    // --------------------------------------------------------
    // REGISTER CUSTOMER
    // --------------------------------------------------------

    registerForm.addEventListener("submit", async event => {

        event.preventDefault();

        authMessage.textContent = "Creating your account...";

        const data = {
            name: document.getElementById("registerName").value.trim(),
            email: document.getElementById("registerEmail").value.trim(),
            password: document.getElementById("registerPassword").value
        };

        try {

            const result = await apiRequest("/api/register", {
                method: "POST",
                body: JSON.stringify(data)
            });

            authMessage.textContent =
                result.message || "Account created successfully.";

            registerForm.reset();

            loginForm.hidden = false;
            registerForm.hidden = true;

            document.getElementById("loginEmail").value = data.email;

        } catch (error) {

            authMessage.textContent = error.message;

        }

    });

    // --------------------------------------------------------
    // LOGIN CUSTOMER
    // --------------------------------------------------------

    loginForm.addEventListener("submit", async event => {

        event.preventDefault();

        authMessage.textContent = "Signing in...";

        const data = {
            email: document.getElementById("loginEmail").value.trim(),
            password: document.getElementById("loginPassword").value
        };

        try {

            const result = await apiRequest("/api/login", {
                method: "POST",
                body: JSON.stringify(data)
            });

            authMessage.textContent = result.message;

            loginForm.reset();

            await checkLogin();

        } catch (error) {

            authMessage.textContent = error.message;

        }

    });

    // --------------------------------------------------------
    // CHECK CURRENT LOGIN
    // --------------------------------------------------------

    async function checkLogin() {

        try {

            const result = await apiRequest("/api/me");

            if (result.logged_in && result.user) {

                authForms.hidden = true;
                loggedInPanel.hidden = false;

                document.getElementById("accountName").textContent =
                    result.user.name;

                document.getElementById("accountEmail").textContent =
                    result.user.email;

                loginLink.textContent = "Account";

                await loadCustomerOrders();

                // Fill checkout details using account information.
                const checkoutName =
                    document.getElementById("checkoutName");

                const checkoutEmail =
                    document.getElementById("checkoutEmail");

                if (checkoutName && !checkoutName.value) {
                    checkoutName.value = result.user.name;
                }

                if (checkoutEmail && !checkoutEmail.value) {
                    checkoutEmail.value = result.user.email;
                }

            } else {

                authForms.hidden = false;
                loggedInPanel.hidden = true;

                loginLink.textContent = "Login";

                customerOrders.innerHTML =
                    "<p>Please log in to view your orders.</p>";

                myOrdersStatus.textContent =
                    "Log in to view your orders.";

            }

        } catch (error) {

            console.error("Account check failed:", error);

        }

    }

    // --------------------------------------------------------
    // LOGOUT
    // --------------------------------------------------------

    document.getElementById("logoutButton")
        .addEventListener("click", async () => {

            try {

                const result = await apiRequest("/api/logout", {
                    method: "POST"
                });

                authMessage.textContent = result.message;

                await checkLogin();

            } catch (error) {

                authMessage.textContent = error.message;

            }

        });

    // --------------------------------------------------------
    // LOAD CUSTOMER ORDER HISTORY
    // --------------------------------------------------------

    async function loadCustomerOrders() {

        myOrdersStatus.textContent = "Loading your orders...";

        try {

            const result = await apiRequest("/api/my-orders");

            const orders = result.orders || [];

            if (orders.length === 0) {

                customerOrders.innerHTML = `
                    <p>You haven't placed any orders yet.</p>
                `;

                myOrdersStatus.textContent = "No orders found.";

                return;

            }

            customerOrders.innerHTML = orders.map(order => `

                <div class="customer-order-card">

                    <div class="customer-order-heading">

                        <div>
                            <h3>Order #${escapeHTML(order.order_id)}</h3>
                            <p>${escapeHTML(order.created_at || "")}</p>
                        </div>

                        <span class="customer-order-status">
                            ${escapeHTML(order.status || "Pending")}
                        </span>

                    </div>

                    <div class="customer-order-total">
                        Total: ${formatPrice(order.total_amount)}
                    </div>

                </div>

            `).join("");

            myOrdersStatus.textContent =
                `${orders.length} order(s) found`;

        } catch (error) {

            customerOrders.textContent = error.message;

            myOrdersStatus.textContent =
                "Unable to load your orders.";

        }

    }

    // --------------------------------------------------------
    // REFRESH ORDER HISTORY
    // --------------------------------------------------------

    document.getElementById("refreshMyOrders")
        .addEventListener("click", async () => {

            await loadCustomerOrders();

        });

    // --------------------------------------------------------
    // NAVIGATION SHORTCUTS
    // --------------------------------------------------------

    loginLink.addEventListener("click", () => {

        if (!loggedInPanel.hidden) {
            accountSection.scrollIntoView({
                behavior: "smooth"
            });
        }

    });

    ordersLink.addEventListener("click", () => {

        ordersSection.scrollIntoView({
            behavior: "smooth"
        });

    });

    // --------------------------------------------------------
    // INITIALIZE
    // --------------------------------------------------------

    checkLogin();

});