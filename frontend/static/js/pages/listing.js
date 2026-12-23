import { $, pagination, toast } from "../ui.js";

export function pagedList(load, render) {
  let page = 1;
  let request = 0;
  async function refresh(reset = false) {
    if (reset) page = 1;
    const current = ++request;
    try {
      const result = await load(page);
      if (current !== request) return;
      render(result.items);
      pagination("#results", result, next => { page = next; refresh(); });
    } catch (error) {
      if (current !== request) return;
      $("#results").innerHTML = '<div class="empty-state">Unable to load records.</div>';
      toast(error.message, true);
    }
  }
  return refresh;
}
