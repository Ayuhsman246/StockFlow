import { allItems, api, send } from "../api.js";
import { $, debounce, editor, esc, field, money, selectField, table, toast } from "../ui.js";
import { pagedList } from "./listing.js";

export async function init(user) {
  const canEdit = user.role === "admin";
  $("#add").classList.toggle("d-none", !canEdit);
  let [categories, suppliers] = await Promise.all([allItems("/categories"), allItems("/suppliers")]);
  const options = list => list.map(item => [item.id, item.name]);
  const fillFilter = (selector, list) => {
    for (const item of list) $(selector).add(new Option(item.name, item.id));
  };
  fillFilter("#category", categories);
  fillFilter("#supplier", suppliers);
  $("#low").checked = new URLSearchParams(location.search).get("low_stock") === "true";
  const refresh = pagedList(page => {
    const params = new URLSearchParams({ page, size: 20, search: $("#search").value.trim(),
      low_stock: $("#low").checked, include_archived: $("#archived").checked });
    if ($("#category").value) params.set("category_id", $("#category").value);
    if ($("#supplier").value) params.set("supplier_id", $("#supplier").value);
    return api("/products?" + params);
  }, items => table("#results", ["Product", "SKU", "Category", "Stock", "Cost", "Price", "Actions"], items.map(p => [
    '<strong>' + esc(p.name) + '</strong>' + (p.archived_at ? ' <span class="badge-soft badge-muted">Archived</span>' : ""),
    esc(p.sku), esc(categories.find(c => c.id === p.category_id)?.name || "#" + p.category_id),
    '<span class="badge-soft ' + (p.current_stock <= p.reorder_level ? "badge-warn" : "") + '">' + esc(p.current_stock) + '</span>',
    money(p.cost_price), money(p.selling_price), p.archived_at || !canEdit ? "—" :
      '<div class="d-flex gap-2"><button class="btn btn-sm btn-outline-secondary" data-edit="' + p.id + '">Edit</button><button class="btn btn-sm btn-outline-danger" data-delete="' + p.id + '">Remove</button></div>'
  ])));
  function openProduct(p = {}) {
    const fields = field("SKU", "sku", p.sku, "text", 'required maxlength="64"') +
      field("Product name", "name", p.name, "text", 'required maxlength="150"') +
      selectField("Category", "category_id", [["", "Select category"], ...options(categories)], p.category_id, true) +
      selectField("Preferred supplier", "supplier_id", [["", "None"], ...options(suppliers)], p.supplier_id) +
      field("Description", "description", p.description) +
      field("Cost price", "cost_price", p.cost_price, "number", 'required min="0" step="0.01"') +
      field("Selling price", "selling_price", p.selling_price, "number", 'required min="0" step="0.01"') +
      field("Reorder level", "reorder_level", p.reorder_level ?? 0, "number", 'required min="0" step="1"');
    editor(p.id ? "Edit product" : "Add product", fields, async values => {
      values.category_id = Number(values.category_id);
      values.supplier_id = values.supplier_id ? Number(values.supplier_id) : null;
      values.reorder_level = Number(values.reorder_level);
      await send(p.id ? "/products/" + p.id : "/products", p.id ? "PUT" : "POST", values);
      await refresh(true);
    });
  }
  $("#add").onclick = () => openProduct();
  $("#results").onclick = async event => {
    const edit = event.target.closest("[data-edit]");
    const remove = event.target.closest("[data-delete]");
    try {
      if (edit) openProduct(await api("/products/" + edit.dataset.edit));
      if (remove && confirm("Remove this product? Products with history will be archived.")) {
        const result = await send("/products/" + remove.dataset.delete, "DELETE");
        toast("Product " + result.action + ".");
        await refresh();
      }
    } catch (error) { toast(error.message, true); }
  };
  $("#search").oninput = debounce(() => refresh(true));
  for (const id of ["#category", "#supplier", "#low", "#archived"]) $(id).onchange = () => refresh(true);
  await refresh();
}
