import { api, send } from "../api.js";
import { $, debounce, editor, esc, field, table, toast } from "../ui.js";
import { pagedList } from "./listing.js";

export async function init(kind) {
  const singular = kind === "categories" ? "category" : "supplier";
  const refresh = pagedList(page => {
    const params = new URLSearchParams({ page, size: 20, search: $("#search").value.trim() });
    return api("/" + kind + "?" + params);
  }, items => table("#results", kind === "suppliers" ? ["Name", "Email", "Actions"] : ["Name", "Actions"],
    items.map(item => [
      esc(item.name), ...(kind === "suppliers" ? [esc(item.email || "—")] : []),
      '<div class="d-flex gap-2"><button class="btn btn-sm btn-outline-secondary" data-edit="' + item.id + '">Edit</button><button class="btn btn-sm btn-outline-danger" data-delete="' + item.id + '">Delete</button></div>'
    ])));
  function open(item = {}) {
    const fields = field("Name", "name", item.name, "text", 'required maxlength="' + (kind === "categories" ? 100 : 150) + '"') +
      (kind === "suppliers" ? field("Email", "email", item.email, "email") : "");
    editor((item.id ? "Edit " : "Add ") + singular, fields, async values => {
      if (kind === "suppliers" && !values.email) values.email = null;
      await send("/" + kind + (item.id ? "/" + item.id : ""), item.id ? "PUT" : "POST", values);
      await refresh(true);
    });
  }
  $("#add").onclick = () => open();
  $("#results").onclick = async event => {
    const edit = event.target.closest("[data-edit]");
    const remove = event.target.closest("[data-delete]");
    try {
      if (edit) open(await api("/" + kind + "/" + edit.dataset.edit));
      if (remove && confirm("Delete this " + singular + "?")) {
        await send("/" + kind + "/" + remove.dataset.delete, "DELETE");
        toast(singular + " deleted.");
        await refresh();
      }
    } catch (error) { toast(error.message, true); }
  };
  $("#search").oninput = debounce(() => refresh(true));
  await refresh();
}
