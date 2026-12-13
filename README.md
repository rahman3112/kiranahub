# KiranaHub: Quick-commerce price comparison + multi-vendor marketplace

Submission for the **B-Power Industries technical assessment** (AI-Powered Full-Stack Developer / Product Builder).

KiranaHub does two things:

1. **Compare prices.** Search a grocery item and see its price on Blinkit, Zepto and Swiggy Instamart side by side, with discount, stock, delivery time and when the price was last updated. The lowest price is highlighted.
2. **Shop from local stores.** Customers buy from several independent vendors in one checkout. The order is split per vendor automatically, each vendor fulfils its part, and the platform keeps a commission before paying vendors out.

| Layer | Technology |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS 4, React Router |
| Backend | Python, FastAPI, SQLAlchemy 2, Pydantic 2, JWT (PyJWT), bcrypt |
| Database | PostgreSQL in Docker / Supabase-ready (`DATABASE_URL`); SQLite file for quick local runs |
| Data collection | requests (retries, rate limiting, pagination), BeautifulSoup, optional Playwright |
| Tests | pytest + coverage (39 tests, 97%), Vitest + React Testing Library |
| AI | Claude (Anthropic), used as the coding agent (see "AI usage") |

![Price comparison](docs/screenshots/compare-search.png)

---

## How the assignment maps to the code

| Task | Where |
|---|---|
| **1. Price comparison (35)**: search, name and image, price per platform, discount and availability, lowest highlighted, platform and last-updated time, filter and sort | `backend/app/pipeline/`, `backend/app/services/compare.py`, `frontend/src/pages/ComparePage.jsx` |
| **2. Multi-vendor marketplace (30)**: customer, vendor and admin features; bonus: order splitting, commission, settlement | `backend/app/services/catalog.py`, `orders.py`, `frontend/src/pages/` |
| **3. Backend and database (15)**: all 11 required entities, REST CRUD, relationships, auth and roles, validation, error handling | `backend/app/models.py`, `schemas.py`, `deps.py`, `routers/` |
| **4. AI and GitHub (10)**: AI coding agent, meaningful commits, README, env variables, deployment | this README, git history, `.env.example`, `docker-compose.yml` |
| **5. Explanation (10)**: code, database, APIs, data extraction | the sections below |

---

## Features

### Price comparison (Task 1)
- Search by name; the search matches word prefixes, so "amul mil" finds the milk.
- Each product card shows the image, brand, size, and every platform's price, MRP, % off, stock, delivery minutes and "updated x min ago".
- The **lowest in-stock price** is highlighted, with "Cheapest on Zepto at ₹32, save up to ₹2". Out-of-stock prices never count as the lowest.
- Filters: category, platform, max price, in-stock only. Sort: price low→high, high→low, biggest saving, relevance.
- The sample data includes B-Power's own test prices (Amul Milk 500ml ₹34/₹32, Tata Salt 1kg ₹28/₹26, Aashirvaad Atta 5kg ₹265/₹259, Fortune Oil 1L ₹145/₹149, Maggi 70g ₹14/₹15), plus 9 more items and a third platform.

### Marketplace (Task 2)
- **Customer:**
  - Product list and detail page, search, category chips, price range, sorting.
  - Cart, grouped by store; it explains that the order will arrive as N shipments.
  - Checkout with an address and cash on delivery or demo online payment.
  - Order history with each store's status.
- **Vendor:**
  - Registers a store, which starts as *pending*.
  - Once approved: add, edit and delete products, set price, MRP and stock.
  - Sees orders for their store and moves them through `placed → accepted → shipped → delivered` (or cancels).
  - Sees earnings per order: gross, commission, payout, settled or not.
- **Admin:**
  - Approves or rejects vendors.
  - Manages categories and all products (hide or delete).
  - Sees all orders and a settlement view per vendor, and pays out delivered orders.
  - Can trigger a price refresh.
- **Bonus: order splitting, commission and settlement:**
  - Checkout creates one `order`, one `vendor_order` per vendor, and a `commission` row for each vendor order.
  - `commission = round(subtotal × vendor rate)` and `payout = subtotal − commission`, so the two always add up exactly.
  - Cancelling a vendor order returns its stock and voids its payout.
  - Admin settlement pays only the commissions whose vendor order is **delivered**.

Demo data: **3 vendors** (2 approved, 1 pending) and **13 products** across 6 categories.

### Rules that keep data correct
- **No overselling:** stock is reserved with a guarded update, `UPDATE inventory SET quantity = quantity - n WHERE product_id = ? AND quantity >= n`. If any line fails, the whole checkout is rolled back.
- **Prices fixed at purchase:** each order item stores its product name and unit price at the moment of purchase, so later edits don't change past orders.
- **History is kept:** a product that appears in past orders is hidden instead of deleted, so order history keeps working.
- **Vendors only touch their own data:** a vendor can change only their own products and orders. Pending or rejected vendors can't sell.
- **Validation and clear errors:** money fields use `Decimal` (never float); request bodies are validated by Pydantic (422). Business errors come back as `{"detail": "Only 1 left of 'Milk'"}` with 400, 401, 403, 404 or 409.

---

## Data collection: how prices get from Blinkit and Zepto into KiranaHub

```
 collectors ──► Listing objects ──► product matching ──► upsert market_products + product_prices
 (one per                            (brand + name +          (latest price per platform,
  platform)                           normalised size)          with fetched_at timestamp)
```

**1. Collectors** (`app/pipeline/collectors/`) all return the same `Listing` object, so the rest of the pipeline doesn't care where data came from.

| Collector | What it does |
|---|---|
| `MockCollector` | Reads `data/sample_listings.json`. It powers the demo and tests. Each platform's names are written in that platform's style on purpose. |
| `HttpJsonCollector` | For a **permitted JSON source** (an official partner or affiliate API, a licensed data provider, or a retailer's own export). It has timeouts, automatic retries with exponential backoff on 429/5xx (`urllib3.Retry`, honouring `Retry-After`), a minimum delay between requests, pagination until an empty page, and configurable field mapping (e.g. `pricing.selling_price`). Malformed rows are skipped instead of failing the run. |
| `HtmlCardsCollector` | Parses product cards from HTML with **BeautifulSoup**. Selectors are configuration. |
| `playwright_render.py` | Renders JavaScript pages with **Playwright** for sources where browser automation is permitted. The HTML then goes to the BeautifulSoup parser. |

**2. Product matching** (`app/pipeline/matching.py`). The same item has different names on each app:

```
Blinkit:   "Amul Taaza Toned Fresh Milk 500 ml"
Zepto:     "Amul Taaza Toned Milk (500ml)"
Instamart: "Amul Taaza Toned Milk Pouch 500ml"
```

- Sizes are normalised: `500 ml` → `500ml`, `1 Ltr` → `1l`, `1000 g` → `1kg`.
- Filler words such as "fresh" and "pouch" are dropped.
- The key is built as `brand | sorted name tokens | size`. All three names above give `amul|milk taaza toned|500ml`.
- If no exact key exists, a fuzzy match (Python `difflib`) is tried, but only between products with the **same brand and size**. That way "Parle-G 800g" never merges with "Parle-G 250g".
- All 14 sample products match correctly across platforms; this is covered by tests.

**3. Scheduled refresh** (`app/pipeline/refresh.py`):
- `python -m app.pipeline.refresh` runs once.
- `--loop` repeats every `PRICE_REFRESH_SECONDS`. It can also run from cron or a hosted scheduler, and admins can trigger it from the UI.
- **One failing source never stops the others.** The run report shows `ok` or `error` per platform.

**About Blinkit and Zepto specifically.** Both apps use bot protection (Cloudflare, dynamic rendering, CAPTCHAs), and their terms don't allow automated scraping. This project deliberately does **not** try to get around CAPTCHAs, logins or bot detection. The sustainable approach for a real product is:
- partner or affiliate APIs;
- licensed price-data providers;
- vendors' own feeds;
- browser automation only where it's permitted.

The collector interface makes switching a platform from the mock feed to a real permitted source a configuration change, not a rewrite. The behaviour that matters in production (retries, rate limits, pagination, matching, freshness timestamps, isolating failures) is implemented and tested.

---

## Database design

Eleven required entities, plus `vendor_orders` (the per-vendor split) and `market_products` (the matched comparison item):

```mermaid
erDiagram
    users ||--o| vendors : "owns (role=vendor)"
    vendors ||--o{ products : sells
    categories ||--o{ products : groups
    products ||--|| inventory : "stock"
    users ||--o{ orders : places
    orders ||--|{ vendor_orders : "split per vendor"
    vendors ||--o{ vendor_orders : fulfils
    vendor_orders ||--|{ order_items : contains
    orders ||--|| payments : "paid by"
    vendor_orders ||--|| commissions : "fee + payout"
    platforms ||--o{ product_prices : lists
    market_products ||--o{ product_prices : "priced on"
```

| Table | Key columns |
|---|---|
| `users` | email (unique), hashed_password, role: customer, vendor or admin |
| `vendors` | user_id (unique), store_name (unique), status: pending, approved or rejected; commission_rate |
| `categories` | name, slug (unique) |
| `products` | vendor_id, category_id, name, price, mrp, image_url, is_active |
| `inventory` | product_id (unique), quantity |
| `orders` | customer_id, total_amount, shipping_address |
| `vendor_orders` | order_id, vendor_id, status, subtotal |
| `order_items` | order_id, vendor_order_id, product_id, product_name and unit_price (snapshots), quantity, line_total |
| `payments` | order_id (unique), amount, method (cod or mock_online), status |
| `commissions` | vendor_order_id (unique), rate, commission_amount, payout_amount, settlement_status: pending, settled or void |
| `platforms` | slug, name, base_url |
| `market_products` | match_key (unique), name, brand, size, category, image_url |
| `product_prices` | (market_product_id, platform_id) unique, listed_name, price, mrp, in_stock, delivery_minutes, fetched_at |

---

## API

Interactive docs are at `http://localhost:8000/docs`. Protected routes need `Authorization: Bearer <token>`.

| Area | Endpoints |
|---|---|
| Auth | `POST /api/auth/register`, `POST /api/auth/register-vendor`, `POST /api/auth/login`, `GET /api/auth/me` |
| Price comparison (public) | `GET /api/compare?q=&category=&platform=&in_stock_only=&min_price=&max_price=&sort=`, `GET /api/compare/platforms`, `GET /api/compare/categories` |
| Catalogue (public) | `GET /api/categories`, `GET /api/products?q=&category=&vendor_id=&min_price=&max_price=&sort=`, `GET /api/products/{id}` |
| Customer | `POST /api/orders`, `GET /api/orders/me`, `GET /api/orders/{id}` |
| Vendor | `GET/POST /api/vendor/products`, `PUT/DELETE /api/vendor/products/{id}`, `GET /api/vendor/orders`, `PATCH /api/vendor/orders/{id}`, `GET /api/vendor/earnings` |
| Admin | `GET /api/admin/vendors`, `PATCH /api/admin/vendors/{id}`, `POST/DELETE /api/admin/categories`, `GET/PUT/DELETE /api/admin/products`, `GET /api/admin/orders`, `GET /api/admin/commissions`, `GET /api/admin/settlements`, `POST /api/admin/settlements/{vendor_id}`, `POST /api/admin/prices/refresh` |

---

## Running it

### Option A: Docker (PostgreSQL, one command)
```bash
docker compose up --build        # open http://localhost:8080
docker compose exec api python -m scripts.seed_demo
```

### Option B: Local development
```bash
# backend: http://localhost:8000
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m scripts.seed_demo                             # demo users, vendors, products, prices
uvicorn app.main:app --reload

# frontend: http://localhost:5173 (proxies /api to :8000)
cd frontend
npm install
npm run dev
```

**Demo accounts** (created by the seed script):

| Role | Email | Password |
|---|---|---|
| Customer | customer@kiranahub.dev | customer123 |
| Vendor (approved) | ravi@freshmart.dev, sana@dailybasket.dev | vendor123 |
| Vendor (pending) | kiran@organicroots.dev | vendor123 |
| Admin | admin@kiranahub.dev | admin123 |

**Environment variables** (see `backend/.env.example` and `frontend/.env.example`):
- `DATABASE_URL` (Postgres or Supabase: `postgresql+psycopg://...`)
- `JWT_SECRET`
- `BCRYPT_ROUNDS`
- `ADMIN_EMAIL` and `ADMIN_PASSWORD`
- `CORS_ORIGINS`
- `PRICE_REFRESH_SECONDS`
- `VITE_API_URL`

No secrets are committed; `.env` is git-ignored.

**Deployment** (any of these works):
- **Database:** Supabase Postgres; set `DATABASE_URL`.
- **API:** Render or Railway, built from `backend/Dockerfile`.
- **Frontend:** Vercel or Netlify, with `VITE_API_URL` pointing at the API.
- **Price refresh:** a scheduled job running `python -m app.pipeline.refresh`.

### Tests
```bash
cd backend && pytest --cov=app      # 39 tests, 97% coverage
cd frontend && npm test             # 9 tests: cart split, comparison card, formatting, API client
```

The backend tests cover:
- auth and role checks;
- vendor ownership and pending vendors being blocked;
- catalogue filters;
- vendor-wise order splitting with exact commission maths;
- stock never going negative, with the whole order rolled back;
- the order status flow, cancel restoring stock, and settling only delivered orders;
- size normalisation and cross-platform matching;
- JSON collector pagination, rate limiting and field mapping;
- HTML parsing;
- a failing collector not stopping the refresh;
- the comparison API highlighting the lowest price and ignoring out-of-stock prices.

---

## Screenshots

| | |
|---|---|
| ![Compare](docs/screenshots/compare.png) | ![Shop](docs/screenshots/shop.png) |
| Price comparison for all products | Marketplace |
| ![Cart](docs/screenshots/cart-split.png) | ![Orders](docs/screenshots/orders.png) |
| Cart split into 2 shipments | Customer order history |
| ![Vendor products](docs/screenshots/vendor-products.png) | ![Vendor orders](docs/screenshots/vendor-orders.png) |
| Vendor products and stock | Vendor order status and payout |
| ![Admin vendors](docs/screenshots/admin-vendors.png) | ![Settlements](docs/screenshots/admin-settlements.png) |
| Admin vendor approval | Commission and settlement |
| ![Price refresh](docs/screenshots/admin-price-refresh.png) | ![Mobile](docs/screenshots/mobile-compare.png) |
| Admin price refresh report | Mobile |

---

## AI usage

**Tool:** Claude (Anthropic), used as the AI coding agent through the Claude desktop app.

**How it was used**
- Turning the assessment PDF into a plan: entities, endpoints, screens, and how to cover each task.
- Generating the FastAPI backend, the data pipeline, the React frontend, the tests, the Docker set-up and this README.
- Running the test suites and a headless-browser walkthrough of every flow (compare, shop, checkout split, vendor status updates, admin approval and settlement) to catch bugs. The screenshots above come from that run.

**Debugging AI-generated code (real examples from this build)**
- The first checkout tests failed with `TypeError: 'order' is an invalid keyword argument for OrderItem`. The generated model had no relationship from an order item back to its order. Adding `OrderItem.order` fixed it, and the test suite caught it before the UI was built.
- The first version of product matching relied only on exact keys. "Parle-G Original Glucose Biscuits 800 g" and "Parle G Glucose Biscuits Original (800g)" didn't merge. A fuzzy fallback was added, limited to the same brand and size so that different pack sizes never merge.
- A frontend test expected `₹1,299.5`, but the currency formatter returns `₹1,299.50`. The test was corrected to match the intended display.

**How the AI-generated code was checked:** nothing was committed until the full backend and frontend test suites passed, and every bug listed above was caught by a failing test or by the browser walkthrough. The business-critical parts have targeted tests and are the parts to understand line by line: stock reservation in `services/orders.py`, the commission and payout maths (`split_commission`), the status flow (`OrderStatus.FLOW`) and product matching (`pipeline/matching.py`). A fresh clone was installed and tested from scratch to confirm the setup steps in this README.

**What would come next:** pagination and full-text search for large catalogues; price history with price-drop alerts; a real payment gateway (e.g. Razorpay) with webhooks; database migrations with Alembic; a React Native / Expo mobile app on the same API; and CI on GitHub Actions running both test suites on every push.
