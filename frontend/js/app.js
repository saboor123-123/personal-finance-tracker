/**
 * Personal Finance Tracker - Frontend
 * Author: Muhammad Saboor
 */

const API = "http://localhost:5000/api";
let categories = [];
let currentMonth = new Date().toISOString().slice(0, 7);

document.addEventListener("DOMContentLoaded", async () => {
    document.getElementById("month-picker").value = currentMonth;
    document.getElementById("month-picker").addEventListener("change", (e) => {
        currentMonth = e.target.value;
        loadDashboard();
    });
    document.getElementById("form-date").value = new Date().toISOString().slice(0, 10);

    await loadCategories();
    await loadDashboard();
});

async function api(endpoint, options = {}) {
    try {
        const res = await fetch(`${API}${endpoint}`, {
            headers: { "Content-Type": "application/json" },
            ...options,
        });
        return await res.json();
    } catch (e) {
        console.error("API Error:", e);
        return null;
    }
}

async function loadCategories() {
    categories = await api("/categories") || [];
    updateCategoryOptions();
}

function updateCategoryOptions() {
    const type = document.getElementById("form-type").value;
    const select = document.getElementById("form-category");
    const filtered = categories.filter((c) => c.type === type);
    select.innerHTML = filtered.map((c) => `<option value="${c.id}">${c.icon} ${c.name}</option>`).join("");
}

async function loadDashboard() {
    const data = await api(`/dashboard?month=${currentMonth}`);
    if (!data) return;

    renderStats(data);
    renderTrendChart(data.trends);
    renderCategoryChart(data.by_category);
    renderTransactions(data.recent_transactions);
    await loadBudgets();
}

function renderStats(d) {
    const balanceClass = d.balance >= 0 ? "positive" : "negative";
    document.getElementById("stats-grid").innerHTML = `
        <div class="stat-card">
            <div class="label">Income</div>
            <div class="value positive">$${fmt(d.income)}</div>
            <div class="sub">This month</div>
        </div>
        <div class="stat-card">
            <div class="label">Expenses</div>
            <div class="value negative">$${fmt(d.expenses)}</div>
            <div class="sub">${d.by_category.length} categories</div>
        </div>
        <div class="stat-card">
            <div class="label">Balance</div>
            <div class="value ${balanceClass}">$${fmt(d.balance)}</div>
            <div class="sub">${d.balance >= 0 ? "You're saving!" : "Over budget"}</div>
        </div>
        <div class="stat-card">
            <div class="label">Savings Rate</div>
            <div class="value" style="color:${d.savings_rate >= 20 ? 'var(--green)' : d.savings_rate >= 0 ? 'var(--orange)' : 'var(--red)'}">${d.savings_rate}%</div>
            <div class="sub">${d.savings_rate >= 20 ? "Great job!" : d.savings_rate >= 0 ? "Room to improve" : "Spending more than earning"}</div>
        </div>
    `;
}

function renderTrendChart(trends) {
    const container = document.getElementById("trend-chart");
    if (!trends.length) { container.innerHTML = '<p style="color:var(--muted);text-align:center;padding:40px">No data yet</p>'; return; }

    const maxVal = Math.max(...trends.flatMap((t) => [t.income, t.expenses]), 1);

    const barsHTML = trends.map((t) => `
        <div class="trend-bar-group">
            <div class="trend-bars">
                <div class="trend-bar" style="height:${(t.income/maxVal)*150}px;background:var(--green)" title="Income: $${fmt(t.income)}"></div>
                <div class="trend-bar" style="height:${(t.expenses/maxVal)*150}px;background:var(--red)" title="Expenses: $${fmt(t.expenses)}"></div>
            </div>
            <div class="trend-label">${t.month}</div>
        </div>
    `).join("");

    container.innerHTML = `
        <div class="trend-container">${barsHTML}</div>
        <div class="trend-legend">
            <span><span class="legend-dot" style="background:var(--green)"></span> Income</span>
            <span><span class="legend-dot" style="background:var(--red)"></span> Expenses</span>
        </div>
    `;
}

function renderCategoryChart(cats) {
    const container = document.getElementById("category-chart");
    if (!cats.length) { container.innerHTML = '<p style="color:var(--muted);text-align:center;padding:40px">No expenses this month</p>'; return; }

    const maxVal = Math.max(...cats.map((c) => c.total));
    const colors = ["var(--blue)", "var(--red)", "var(--green)", "var(--orange)", "var(--purple)", "var(--cyan)", "var(--pink)"];

    container.innerHTML = cats.slice(0, 8).map((c, i) => `
        <div class="bar-row">
            <div class="bar-label">${c.icon} ${c.name}</div>
            <div class="bar-track">
                <div class="bar-fill" style="width:${(c.total/maxVal)*100}%;background:${colors[i%colors.length]}">
                    ${c.total > maxVal * 0.2 ? "$" + fmt(c.total) : ""}
                </div>
            </div>
            <div class="bar-value">$${fmt(c.total)}</div>
        </div>
    `).join("");
}

async function loadBudgets() {
    const budgets = await api(`/budgets?month=${currentMonth}`) || [];
    const container = document.getElementById("budget-tracker");

    if (!budgets.length) {
        container.innerHTML = '<p style="color:var(--muted);text-align:center;padding:20px">No budgets set. Use the API to set monthly budgets.</p>';
        return;
    }

    container.innerHTML = budgets.map((b) => {
        const pct = Math.min((b.spent / b.monthly_limit) * 100, 100);
        const color = pct > 90 ? "var(--red)" : pct > 70 ? "var(--orange)" : "var(--green)";
        return `
            <div class="budget-row">
                <div class="budget-info">
                    <div class="budget-name">${b.category_icon} ${b.category_name}</div>
                    <div class="budget-amount">$${fmt(b.spent)} / $${fmt(b.monthly_limit)}</div>
                </div>
                <div class="budget-bar-track">
                    <div class="budget-bar-fill" style="width:${pct}%;background:${color}"></div>
                </div>
                <div class="budget-pct" style="color:${color}">${pct.toFixed(0)}%</div>
            </div>
        `;
    }).join("");
}

function renderTransactions(transactions, filter = "all") {
    const container = document.getElementById("transactions-table");
    const filtered = filter === "all" ? transactions : transactions.filter((t) => t.type === filter);

    if (!filtered.length) {
        container.innerHTML = '<p style="color:var(--muted);text-align:center;padding:30px">No transactions found</p>';
        return;
    }

    container.innerHTML = `
        <table class="data-table">
            <thead><tr><th>Date</th><th>Description</th><th>Category</th><th>Type</th><th>Amount</th><th></th></tr></thead>
            <tbody>
                ${filtered.map((t) => `
                    <tr>
                        <td>${t.date}</td>
                        <td>${t.description}</td>
                        <td>${t.category_icon} ${t.category_name}</td>
                        <td><span class="type-badge ${t.type}">${t.type}</span></td>
                        <td class="amount-${t.type}">${t.type === "income" ? "+" : "-"}$${fmt(t.amount)}</td>
                        <td><button class="btn btn-danger" onclick="deleteTransaction(${t.id})">Delete</button></td>
                    </tr>
                `).join("")}
            </tbody>
        </table>
    `;
}

let allTransactions = [];
async function filterTransactions(type, btn) {
    document.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");

    if (!allTransactions.length) {
        const res = await api(`/transactions?limit=50&month=${currentMonth}`);
        allTransactions = res ? res.transactions : [];
    }
    renderTransactions(allTransactions, type);
}

// ── Modal & Form ─────────────────────────────────────────────────────────────

function openModal() {
    document.getElementById("modal-overlay").classList.add("open");
}

function closeModal() {
    document.getElementById("modal-overlay").classList.remove("open");
    document.getElementById("transaction-form").reset();
    document.getElementById("form-date").value = new Date().toISOString().slice(0, 10);
    updateCategoryOptions();
}

async function submitTransaction(e) {
    e.preventDefault();
    const data = {
        type: document.getElementById("form-type").value,
        amount: parseFloat(document.getElementById("form-amount").value),
        description: document.getElementById("form-description").value,
        category_id: parseInt(document.getElementById("form-category").value),
        date: document.getElementById("form-date").value,
    };

    const result = await api("/transactions", { method: "POST", body: JSON.stringify(data) });
    if (result && !result.error) {
        closeModal();
        allTransactions = [];
        await loadDashboard();
    } else {
        alert("Error: " + (result?.error || "Failed to add transaction"));
    }
}

async function deleteTransaction(id) {
    await api(`/transactions/${id}`, { method: "DELETE" });
    allTransactions = [];
    await loadDashboard();
}

function fmt(n) { return Math.abs(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
