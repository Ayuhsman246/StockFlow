const TOKEN_KEY = "stockflow_token";

export function getToken() { return sessionStorage.getItem(TOKEN_KEY); }
export function setToken(token) { sessionStorage.setItem(TOKEN_KEY, token); }
export function signOut() {
  sessionStorage.removeItem(TOKEN_KEY);
  location.assign("/login");
}

export async function api(path, options = {}) {
  const headers = new Headers(options.headers);
  if (getToken()) headers.set("Authorization", "Bearer " + getToken());
  if (options.body) headers.set("Content-Type", "application/json");
  let response;
  try {
    response = await fetch("/api" + path, { ...options, headers });
  } catch {
    throw new Error("Cannot reach StockFlow. Check your connection and try again.");
  }
  if (response.status === 401 && !path.startsWith("/auth/login")) {
    signOut();
    throw new Error("Your session has expired.");
  }
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map(item => item.msg).join(". ")
      : detail || "Request failed (" + response.status + ")";
    throw new Error(message);
  }
  return data;
}

export function send(path, method, data) {
  return api(path, { method, ...(data === undefined ? {} : { body: JSON.stringify(data) }) });
}

export async function allItems(path) {
  const items = [];
  for (let page = 1; ; page++) {
    const result = await api(path + "?size=100&page=" + page);
    items.push(...result.items);
    if (items.length >= result.total || result.items.length === 0) return items;
  }
}

export async function downloadCsv(path, filename) {
  let response;
  try {
    response = await fetch("/api" + path, { headers: { Authorization: "Bearer " + getToken() } });
  } catch {
    throw new Error("Cannot reach StockFlow.");
  }
  if (response.status === 401) { signOut(); return; }
  if (!response.ok) throw new Error("CSV export failed (" + response.status + ").");
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
