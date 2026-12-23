import { allItems } from "../api.js";
import { $ } from "../ui.js";

export async function loadCategories() {
  for (const category of await allItems("/categories")) {
    $("#category").add(new Option(category.name, category.id));
  }
}

export function reportParams(withDates = true) {
  const params = new URLSearchParams();
  const start = $("#start").value;
  const end = $("#end").value;
  if (withDates && start && end && start > end) throw new Error("Start date must precede end date.");
  if (withDates && start) params.set("start", start + "T00:00:00");
  if (withDates && end) params.set("end", end + "T23:59:59");
  if ($("#category").value) params.set("category_id", $("#category").value);
  return params;
}

export function defaultRecentDates() {
  const today = new Date();
  const first = new Date(today);
  first.setUTCDate(first.getUTCDate() - 29);
  $("#start").value = first.toISOString().slice(0, 10);
  $("#end").value = today.toISOString().slice(0, 10);
}
