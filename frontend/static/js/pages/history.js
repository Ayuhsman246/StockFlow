import { api } from "../api.js";
import { $, dateTime, debounce, esc, money, table } from "../ui.js";
import { pagedList } from "./listing.js";

export async function init() {
  const refresh = pagedList(page => {
    const params = new URLSearchParams({ page, size: 20 });
    if ($("#type").value) params.set("transaction_type", $("#type").value);
    if ($("#product-id").value) params.set("product_id", $("#product-id").value);
    return api("/transactions?" + params);
  }, items => table("#results", ["ID", "Type", "Product", "Quantity", "Unit price", "Total", "Date"], items.map(t => [
    "#" + esc(t.id), '<span class="badge-soft ' + (t.transaction_type === "SALE" ? "badge-muted" : "") + '">' + esc(t.transaction_type) + '</span>',
    "#" + esc(t.product_id), esc(t.quantity), money(t.unit_price), money(t.total_amount), esc(dateTime(t.created_at))
  ])));
  $("#type").onchange = () => refresh(true);
  $("#product-id").oninput = debounce(() => {
    if ($("#product-id").checkValidity()) refresh(true);
  });
  await refresh();
}
