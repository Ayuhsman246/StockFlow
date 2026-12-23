import { api, getToken } from "./api.js";
import { $, mountShell, toast } from "./ui.js";

const page = location.pathname.split("/").filter(Boolean)[0] || "dashboard";
document.title = (page === "dashboard" ? "Dashboard" : page.replace(/-/g, " ").replace(/^./, c => c.toUpperCase())) + " · StockFlow";

async function start() {
  if (page === "login") {
    const login = await import("./pages/login.js");
    login.init();
    return;
  }
  if (!getToken()) { location.replace("/login"); return; }
  const user = await api("/auth/me");
  const staffPages = ["products", "stock-in", "stock-out", "history"];
  if (user.role !== "admin" && !staffPages.includes(page)) {
    location.replace("/products");
    return;
  }
  mountShell(page, user);
  const notice = sessionStorage.getItem("stockflow_notice");
  if (notice) {
    sessionStorage.removeItem("stockflow_notice");
    toast(notice);
  }
  if (page === "categories" || page === "suppliers") {
    const catalog = await import("./pages/catalog.js");
    await catalog.init(page);
  } else if (page === "stock-in" || page === "stock-out") {
    const stock = await import("./pages/stock.js");
    await stock.init(page === "stock-in" ? "PURCHASE" : "SALE", user);
  } else {
    const modules = {
      dashboard: () => import("./pages/dashboard.js"),
      products: () => import("./pages/products.js"),
      history: () => import("./pages/history.js"),
      reports: () => import("./pages/reports.js")
    };
    if (modules[page]) await (await modules[page]()).init(user);
  }
}

start().catch(error => {
  const target = $("#page-body");
  if (target) target.insertAdjacentHTML("afterbegin", '<div class="alert alert-warning">Unable to load this page. Refresh to retry.</div>');
  else {
    const message = document.createElement("p");
    message.className = "alert alert-warning m-4";
    message.textContent = error.message + " Refresh to retry.";
    document.body.append(message);
  }
  toast(error.message, true);
});
