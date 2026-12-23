import { send, setToken } from "../api.js";
import { $, icon } from "../ui.js";

export function init() {
  $("#shell").append($("#page-content").content.cloneNode(true));
  document.querySelectorAll("[data-icon]").forEach(element => { element.innerHTML = icon(element.dataset.icon); });
  const form = $("#login-form");
  form.onsubmit = async event => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const button = form.querySelector("button");
    button.disabled = true;
    $("#login-error").classList.add("d-none");
    try {
      const values = Object.fromEntries(new FormData(form));
      // The login fields have IDs for labels and names for FormData.
      const result = await send("/auth/login", "POST", values);
      setToken(result.access_token);
      location.assign("/dashboard");
    } catch (error) {
      $("#login-error").textContent = error.message;
      $("#login-error").classList.remove("d-none");
    } finally { button.disabled = false; }
  };
}
