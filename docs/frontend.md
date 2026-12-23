# StockFlow frontend guide

## Pages

| URL | Purpose |
| --- | --- |
| `/login` | Sign in using the authentication API |
| `/dashboard` or `/` | Live inventory summary, low stock and recent transactions |
| `/products` | Search, filter, paginate, add, edit and remove products |
| `/categories` | Manage categories |
| `/suppliers` | Manage suppliers |
| `/stock-in` | Record a purchase |
| `/stock-out` | Record a sale |
| `/history` | Filter and review transaction history |
| `/reports` | Summarize transactions over an optional UTC date range |

Sign in with an account created through the admin setup command or users API. The backend needs a migrated MySQL database and a configured JWT secret. See [the API guide](api.md) for first-account setup. Prices use two decimal places. Stock changes are submitted through the transaction API.

## Files

HTML lives in `frontend/index.html` and `frontend/pages/`. Each page contains a template with its own controls. The shared shell adds navigation and the page heading.

`frontend/static/css/style.css` supplies the sidebar, cards, spacing, responsive breakpoints and colors. The Bootstrap 5 CSS and JavaScript bundle live in `frontend/static/vendor/` so the interface can work without a CDN.

## JavaScript walkthrough

- `app.js` identifies the page from the URL, checks for a saved session token and loads that page's module.
- `api.js` wraps `fetch()`. It sends the bearer token, parses JSON, converts API errors into readable messages and redirects expired sessions to login. `send()` serializes form data as JSON.
- `ui.js` builds the shared sidebar and top bar. It also provides table, pagination, modal, form and toast helpers. The `esc()` helper escapes text inserted into HTML.
- `pages/dashboard.js` fetches the summary and daily activity in parallel using `Promise.all()`, then updates the cards, tables and chart.
- `pages/products.js` builds search and filter queries with `URLSearchParams`. Its modal submits validated product fields to POST or PUT.
- `pages/catalog.js` shares the category and supplier forms and list behavior.
- `pages/stock.js` selects a product, suggests its price and posts a purchase or sale. The server makes the final stock check.
- `pages/history.js` filters the transaction list. `pages/listing.js` handles page changes and ignores stale responses after a newer search.
- `pages/reports.js` converts selected dates into report query parameters.
- `pages/login.js` submits credentials to the login endpoint and stores the returned token in session storage for the current tab.

## How a request works

When a user saves a product, the form uses browser validation and `FormData` to collect values. JavaScript converts ID and quantity fields to numbers, then calls `send()`. FastAPI validates the JSON and the service writes to MySQL. The page reloads its list after success and shows a toast. API errors appear inside the modal.

The browser checks improve usability. Server-side validation and authorization remain authoritative. For a public deployment, use HTTPS and consider secure HTTP-only session cookies, content security policy and role-based access. Session storage tokens can be read by scripts running on the same origin.
