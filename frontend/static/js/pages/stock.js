import { allItems, send } from "../api.js";
import { $, field, selectField, toast } from "../ui.js";

export async function init(kind, user) {
  const [products, suppliers] = await Promise.all([allItems("/products"), allItems("/suppliers")]);
  const purchase = kind === "PURCHASE";
  const options = [["", "Select product"], ...products.map(p => [p.id, p.sku + " · " + p.name + " (" + p.current_stock + " available)"])];
  $("#stock-form").innerHTML = `<form class="form-body" id="movement-form">
    ${selectField("Product", "product_id", options, "", true)}
    ${purchase ? selectField("Supplier (optional)", "supplier_id", [["", "None"], ...suppliers.map(s => [s.id, s.name])]) : ""}
    ${field("Quantity", "quantity", "", "number", 'required min="1" max="2147483647" step="1"')}
    ${field("Unit price", "unit_price", "", "number", 'required min="0" step="0.01"')}
    ${field("Notes (optional)", "notes", "", "text", 'maxlength="5000"')}
    <button class="btn btn-primary" type="submit">Record ${purchase ? "purchase" : "sale"}</button>
  </form>`;
  const form = $("#movement-form");
  form.elements.product_id.onchange = () => {
    const product = products.find(p => p.id === Number(form.elements.product_id.value));
    form.elements.unit_price.value = product ? (purchase ? product.cost_price : product.selling_price) : "";
    if (purchase) form.elements.supplier_id.value = product?.supplier_id || "";
    if (!purchase) form.elements.quantity.max = product?.current_stock || 0;
  };
  form.onsubmit = async event => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const values = Object.fromEntries(new FormData(form));
    const quantity = Number(values.quantity);
    if (!Number.isSafeInteger(quantity) || quantity <= 0) {
      toast("Quantity must be a positive integer.", true);
      return;
    }
    const body = {
      product_id: Number(values.product_id), quantity,
      unit_price: values.unit_price, transaction_type: kind, notes: values.notes?.trim() || null
    };
    if (purchase && values.supplier_id) body.supplier_id = Number(values.supplier_id);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await send("/transactions", "POST", body);
      sessionStorage.setItem("stockflow_notice", purchase ? "Purchase recorded." : "Sale recorded.");
      location.assign(user.role === "admin" ? "/history" : "/products");
    } catch (error) { toast(error.message, true); }
    finally { button.disabled = false; }
  };
}
