import { send, signOut } from "./api.js";

const paths = {
  box: '<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 5v9l9 5 9-5V8M12 13v9"/>',
  dashboard: '<rect x="3" y="3" width="8" height="8" rx="2"/><rect x="14" y="3" width="7" height="5" rx="2"/><rect x="3" y="14" width="8" height="7" rx="2"/><rect x="14" y="11" width="7" height="10" rx="2"/>',
  tag: '<path d="M3 4h9l9 9-8 8-10-10V4Z"/><circle cx="8" cy="8" r="1.3"/>',
  layers: '<path d="m12 3 10 5-10 5L2 8l10-5Zm-10 9 10 5 10-5M2 16l10 5 10-5"/>',
  truck: '<path d="M2 5h13v12H2zM15 9h4l3 4v4h-7"/><circle cx="6" cy="18" r="2"/><circle cx="18" cy="18" r="2"/>',
  down: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
  up: '<path d="M12 16V4m-5 5 5-5 5 5M4 16v5h16v-5"/>',
  history: '<path d="M3 12a9 9 0 1 0 3-7L3 8m0-5v5h5m4-2v6l4 3"/>',
  chart: '<path d="M3 3v18h18M7 16v-4m5 4V7m5 9v-6"/>',
  alert: '<path d="m12 3 10 18H2L12 3Zm0 6v5m0 3h.01"/>',
  wallet: '<rect x="3" y="5" width="18" height="15" rx="3"/><path d="M3 9h18m-5 5h5"/>',
  menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
  arrow: '<path d="M4 12h16m-6-6 6 6-6 6"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-5 4-8 8-8s8 3 8 8"/>'
};
export function icon(name) {
  return '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (paths[name] || "") + '</svg>';
}
export function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
}
export const $ = selector => document.querySelector(selector);
export const money = value => new Intl.NumberFormat(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Number(value || 0));
export const dateTime = value => value ? new Date(value.endsWith("Z") ? value : value + "Z").toLocaleString() : "—";
export const debounce = (fn, delay = 300) => {
  let timer;
  return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), delay); };
};

const pages = {
  dashboard: ["Dashboard", "Inventory overview and recent activity.", "dashboard"],
  products: ["Products", "Manage your product catalog and stock levels.", "box"],
  categories: ["Categories", "Organize products into categories.", "layers"],
  suppliers: ["Suppliers", "Manage your supplier directory.", "truck"],
  "stock-in": ["Stock In", "Receive inventory through purchase transactions.", "down"],
  "stock-out": ["Stock Out", "Record sales and reduce available stock.", "up"],
  history: ["Transaction History", "Review recorded purchases and sales.", "history"],
  reports: ["Reports", "Analyze inventory transaction totals.", "chart"]
};

export function mountShell(page, user) {
  const link = key => '<a class="side-link ' + (key === page ? "active" : "") + '" href="/' + key + '"' +
    (key === page ? ' aria-current="page"' : "") + '>' + icon(pages[key][2]) + pages[key][0] + '</a>';
  const brand = '<span class="brand-mark">' + icon("box") + '</span><span><span class="brand-name">StockFlow</span><span class="brand-caption d-block">Inventory workspace</span></span>';
  const workspaceLinks = user.role === "admin" ? ["dashboard", "products", "categories", "suppliers"] : ["products"];
  const operationLinks = user.role === "admin" ? ["stock-in", "stock-out", "history", "reports"] : ["stock-in", "stock-out", "history"];
  $("#shell").innerHTML = `
    <aside class="sidebar" id="sidebar">
      <a class="brand" href="${user.role === "admin" ? "/dashboard" : "/products"}">${brand}</a>
      <nav aria-label="Main navigation">
        <div class="nav-label">Workspace</div>${workspaceLinks.map(link).join("")}
        <div class="nav-label mt-3">Operations</div>${operationLinks.map(link).join("")}
      </nav>
      <div class="sidebar-footer">StockFlow · Inventory system</div>
    </aside>
    <div class="sidebar-backdrop" id="backdrop"></div>
    <div class="workspace">
      <header class="topbar">
        <div class="d-flex align-items-center gap-3">
          <button class="btn btn-outline-secondary menu-toggle" id="menu-toggle" aria-label="Open navigation" aria-expanded="false">${icon("menu")}</button>
          <div class="crumb"><span class="crumb-parent">Workspace /</span><strong>${pages[page][0]}</strong></div>
        </div>
        <div class="account"><span class="avatar" id="avatar">${icon("user")}</span><span class="account-email" id="account-email">Account</span>
          <button class="btn btn-outline-secondary btn-sm" id="logout">Sign out</button></div>
      </header>
      <main class="content">
        <div class="page-heading"><span class="eyebrow">StockFlow workspace</span><h1>${pages[page][0]}</h1><p>${pages[page][1]}</p></div>
        <div id="page-body"></div>
      </main>
    </div>
    <div class="modal fade" id="editor-modal" tabindex="-1" aria-labelledby="modal-title" aria-hidden="true">
      <div class="modal-dialog modal-dialog-centered modal-dialog-scrollable"><div class="modal-content">
        <div class="modal-header"><h2 class="modal-title fs-5" id="modal-title"></h2><button class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button></div>
        <div id="modal-body"></div>
      </div></div>
    </div>
    <div class="toast-container position-fixed bottom-0 end-0 p-3" id="toasts" aria-live="polite"></div>`;
  $("#page-body").append($("#page-content").content.cloneNode(true));
  document.querySelectorAll("[data-icon]").forEach(element => {
    element.innerHTML = icon(element.dataset.icon);
  });
  $("#logout").addEventListener("click", async () => {
    try {
      await send("/auth/logout", "POST");
      signOut();
    } catch (error) { toast(error.message, true); }
  });
  const toggle = open => {
    $("#sidebar").classList.toggle("open", open);
    $("#backdrop").classList.toggle("open", open);
    $("#menu-toggle").setAttribute("aria-expanded", String(open));
  };
  $("#menu-toggle").onclick = () => toggle(!$("#sidebar").classList.contains("open"));
  $("#backdrop").onclick = () => toggle(false);
  document.addEventListener("keydown", event => { if (event.key === "Escape") toggle(false); });
  $("#account-email").textContent = user.email;
  $("#avatar").textContent = user.email[0].toUpperCase();
}

export function toast(message, error = false) {
  const container = $("#toasts");
  if (!container) return;
  const element = document.createElement("div");
  element.className = "toast align-items-center border-0 " + (error ? "text-bg-danger" : "text-bg-success");
  element.setAttribute("role", error ? "alert" : "status");
  element.innerHTML = '<div class="d-flex"><div class="toast-body"></div><button class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button></div>';
  element.querySelector(".toast-body").textContent = message;
  container.append(element);
  element.addEventListener("hidden.bs.toast", () => element.remove());
  new bootstrap.Toast(element, { delay: 4500 }).show();
}

export function metrics(target, cards) {
  $(target).innerHTML = cards.map(([label, value, note, symbol]) => `
    <article class="metric"><div class="metric-top"><span class="metric-label">${esc(label)}</span>
    <span class="metric-icon">${icon(symbol)}</span></div><div class="metric-value">${esc(value)}</div>
    <div class="metric-note">${esc(note)}</div></article>`).join("");
}

export function table(target, headers, rows, empty = "No records found.") {
  $(target).innerHTML = rows.length ? `<div class="table-responsive"><table class="table">
    <thead><tr>${headers.map(h => "<th scope='col'>" + esc(h) + "</th>").join("")}</tr></thead>
    <tbody>${rows.map(row => "<tr>" + row.map(cell => "<td>" + cell + "</td>").join("") + "</tr>").join("")}</tbody>
    </table></div>` : '<div class="empty-state">' + esc(empty) + '</div>';
}

export function pagination(target, result, change) {
  const element = document.createElement("div");
  element.className = "pagination-bar";
  const pages = Math.max(1, Math.ceil(result.total / result.size));
  element.innerHTML = `<span>${result.total} records · Page ${result.page} of ${pages}</span>
    <div class="d-flex gap-2"><button class="btn btn-sm btn-outline-secondary" ${result.page <= 1 ? "disabled" : ""}>Previous</button>
    <button class="btn btn-sm btn-outline-secondary" ${result.page >= pages ? "disabled" : ""}>Next</button></div>`;
  const buttons = element.querySelectorAll("button");
  buttons[0].onclick = () => change(result.page - 1);
  buttons[1].onclick = () => change(result.page + 1);
  $(target).append(element);
}

export function field(label, name, value = "", type = "text", attrs = "") {
  return `<div class="mb-3"><label class="form-label" for="f-${name}">${esc(label)}</label>
    <input class="form-control" id="f-${name}" name="${name}" type="${type}" value="${esc(value)}" ${attrs}></div>`;
}
export function selectField(label, name, options, value = "", required = false) {
  return `<div class="mb-3"><label class="form-label" for="f-${name}">${esc(label)}</label>
    <select class="form-select" id="f-${name}" name="${name}" ${required ? "required" : ""}>
    ${options.map(([id, title]) => `<option value="${esc(id)}" ${String(id) === String(value) ? "selected" : ""}>${esc(title)}</option>`).join("")}
    </select></div>`;
}
export function editor(title, fields, submit) {
  $("#modal-title").textContent = title;
  $("#modal-body").innerHTML = `<form id="editor-form"><div class="modal-body">${fields}
    <div class="alert alert-danger d-none" id="editor-error" role="alert"></div></div>
    <div class="modal-footer"><button type="button" class="btn btn-outline-secondary" data-bs-dismiss="modal">Cancel</button>
    <button class="btn btn-primary" type="submit">Save</button></div></form>`;
  const modal = bootstrap.Modal.getOrCreateInstance($("#editor-modal"));
  $("#editor-form").onsubmit = async event => {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.reportValidity()) return;
    const button = form.querySelector("[type=submit]");
    button.disabled = true;
    try {
      await submit(Object.fromEntries(new FormData(form)));
      modal.hide();
      toast("Changes saved.");
    } catch (error) {
      $("#editor-error").textContent = error.message;
      $("#editor-error").classList.remove("d-none");
    } finally { button.disabled = false; }
  };
  modal.show();
}
