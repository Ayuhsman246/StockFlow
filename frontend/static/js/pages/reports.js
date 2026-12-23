import { api, downloadCsv } from "../api.js";
import { $, dateTime, esc, metrics, money, table, toast } from "../ui.js";
import { loadCategories, reportParams } from "./report-filters.js";
import { pagedList } from "./listing.js";

export async function init() {
  await loadCategories();
  let applied;
  const refresh = pagedList(async page => {
    const selected = applied;
    const params = new URLSearchParams(selected.params);
    params.set("page", page);
    params.set("size", 20);
    const result = await api("/reports/" + selected.name + "?" + params);
    if (selected !== applied) return result;
    if (selected.name === "valuation" && result.total_cost !== undefined) {
      metrics("#report-totals", [
        ["Cost valuation", money(result.total_cost), "All matching products", "wallet"],
        ["Retail valuation", money(result.total_retail), "All matching products", "chart"]
      ]);
    } else { $("#report-totals").innerHTML = ""; }
    return result;
  }, items => {
    const movement = ["purchases", "sales"].includes(applied.name);
    if (movement) {
      table("#results", ["Product", "SKU", "Category", "Quantity", "Unit price", "Total", "Date"], items.map(t => [
        esc(t.product_name), esc(t.sku), esc(t.category_name), esc(t.quantity), money(t.unit_price),
        money(t.total_amount), esc(dateTime(t.created_at))
      ]));
    } else {
      table("#results", ["Product", "SKU", "Category", "Stock", "Reorder level", "Cost value", "Retail value"], items.map(p => [
        esc(p.product_name), esc(p.sku), esc(p.category_name), esc(p.current_stock),
        esc(p.reorder_level), money(p.cost_value), money(p.retail_value)
      ]));
    }
  });
  function toggleDates() {
    const enabled = ["purchases", "sales"].includes($("#report-type").value);
    $("#start").disabled = $("#end").disabled = !enabled;
  }
  async function generate() {
    const name = $("#report-type").value;
    const params = reportParams(["purchases", "sales"].includes(name));
    applied = { name, params: params.toString() };
    $("#report-title").textContent = $("#report-type").selectedOptions[0].textContent;
    await refresh(true);
  }
  $("#report-type").onchange = toggleDates;
  $("#report-form").onsubmit = event => {
    event.preventDefault();
    generate().catch(error => toast(error.message, true));
  };
  $("#export").onclick = () => {
    if (applied) downloadCsv("/reports/" + applied.name + "/export?" + applied.params,
      "stockflow-" + applied.name + ".csv").catch(error => toast(error.message, true));
  };
  toggleDates();
  await generate();
}
