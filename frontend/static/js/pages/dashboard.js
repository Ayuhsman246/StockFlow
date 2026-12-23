import { api } from "../api.js";
import { $, dateTime, esc, metrics, money, table, toast } from "../ui.js";
import { defaultRecentDates, loadCategories, reportParams } from "./report-filters.js";

export async function init() {
  let chart;
  let request = 0;
  defaultRecentDates();
  await loadCategories();

  async function load() {
    const current = ++request;
    const params = reportParams();
    const [summary, activity] = await Promise.all([
      api("/dashboard?" + params), api("/reports/activity?" + params)
    ]);
    if (current !== request) return;
    metrics("#summary", [
      ["Total products", summary.total_products, "Active catalog", "box"],
      ["Stock units", summary.total_units, "Current available units", "layers"],
      ["Inventory valuation", money(summary.inventory_cost), "Current value at cost", "wallet"],
      ["Purchases", money(summary.total_purchases), summary.purchases + " transactions", "down"],
      ["Sales", money(summary.total_sales), summary.sales + " transactions", "up"],
      ["Low stock", summary.low_stock_products, "At or below reorder level", "alert"]
    ]);
    table("#recent", ["Type", "Product", "Quantity", "Amount", "Date"], summary.recent_transactions.map(t => [
      '<span class="badge-soft ' + (t.transaction_type === "SALE" ? "badge-muted" : "") + '">' + esc(t.transaction_type) + '</span>',
      esc(t.product_name), esc(t.quantity), money(t.total_amount), esc(dateTime(t.created_at))
    ]), "No transactions in this period.");
    table("#low-stock", ["SKU", "Product", "Category", "Available", "Reorder level"], summary.low_stock_items.map(p => [
      esc(p.sku), '<a href="/products">' + esc(p.product_name) + '</a>', esc(p.category_name),
      '<span class="badge-soft badge-warn">' + esc(p.current_stock) + '</span>', esc(p.reorder_level)
    ]), "No low-stock products.");
    if (chart) chart.destroy();
    chart = new Chart($("#activity-chart"), {
      type: "line",
      data: {
        labels: activity.map(point => point.day),
        datasets: [
          { label: "Purchases", data: activity.map(p => Number(p.purchase_amount)), borderColor: "#087f8c", backgroundColor: "#087f8c20", tension: 0.2 },
          { label: "Sales", data: activity.map(p => Number(p.sales_amount)), borderColor: "#4169b5", backgroundColor: "#4169b520", tension: 0.2 }
        ]
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } }
    });
  }
  $("#dashboard-filters").onsubmit = event => {
    event.preventDefault();
    load().catch(error => toast(error.message, true));
  };
  await load();
}
