# Smart Inventory Management System — Database Optimization & Performance Tuning

A production-style Django & Django REST Framework project built for the **Database Optimization & Performance Tuning** internship assignment. It demonstrates real, measurable database performance improvements across **10,000+ products**, **2,000+ customers**, and **5,000+ orders** using query optimization, B-tree indexing, multi-tier caching, Django Debug Toolbar, and an interactive Bootstrap 5 + Chart.js performance dashboard.

---

## Features

- **Smart Inventory Domain**: `Category`, `Product`, `InventoryStock` (OneToOne), `Customer`, `Order`, `OrderItem` with database-level `UniqueConstraint` and `CheckConstraint` rules.
- **Query Optimization**: Side-by-side unoptimized vs. optimized implementations using `select_related()`, `prefetch_related()`, `Prefetch()`, `only()`, `defer()`, `values()`, `values_list()`, `annotate()`, `aggregate()`, `bulk_create()`, and `bulk_update()`.
- **Database Indexing**: Strategic single-column and composite `Meta.indexes` plus `EXPLAIN QUERY PLAN` (SQLite) and `EXPLAIN ANALYZE` (PostgreSQL) inspection.
- **Multi-Backend Caching**: `LocMemCache` for local development and `RedisCache` (`django-redis`) for production, featuring `@cache_page`, low-level `cache.get()` / `cache.set()` / `cache.delete()`, hit/miss telemetry, and signal-driven cache invalidation.
- **Django Debug Toolbar**: Enabled only in `DEBUG=True` with `INTERNAL_IPS` configured for SQL query inspection.
- **REST APIs**: Full CRUD & performance endpoints with DRF pagination, filtering, and validation.
- **Performance Dashboard**: Bootstrap 5 + Chart.js UI showing live KPIs, cache hit rates, query counts, response times, and real benchmark comparisons.

---

## Technologies Used

- Python 3.14+
- Django 5.2 LTS
- Django REST Framework 3.16
- SQLite (development) / PostgreSQL (production-ready)
- Django Debug Toolbar 6.3
- Django Cache Framework (`LocMemCache` & `RedisCache` via `django-redis`)
- Bootstrap 5.3 & Chart.js 4.4

---

## Project Architecture

```text
Database_Optimization/
├── config/
│   ├── settings/
│   │   ├── base.py          # Shared settings, DB & Cache toggles
│   │   ├── development.py   # DEBUG=True, Debug Toolbar
│   │   └── production.py    # DEBUG=False, security headers
│   └── urls.py
├── inventory/               # Category, Product, InventoryStock, queries, seed_data
├── customers/               # Customer model & indexes
├── orders/                  # Order, OrderItem, queries, signals
├── performance/             # Benchmarks, cache_utils, middleware, EXPLAIN, dashboard views
├── templates/               # Bootstrap 5 dashboard & sub-pages
├── static/                  # Custom CSS
├── tests/                   # Unit, API, index, optimization & cache tests
├── requirements.txt
├── .env.example
└── manage.py
```

---

## Installation & Setup

### 1. Navigate to the Project Directory
```powershell
cd "c:\Users\DELL\OneDrive\Desktop\Database_Optimization"
```

### 2. Activate the Virtual Environment
```powershell
.\venv\Scripts\Activate.ps1
```
*(If creating a fresh environment: `python -m venv venv` then `pip install -r requirements.txt`)*

### 3. Configure Environment Variables
```powershell
copy .env.example .env
```

### 4. Run Database Migrations
```powershell
python manage.py makemigrations
python manage.py migrate
```

### 5. Seed Sample Data (10,000 Products & 5,000 Orders)
```powershell
python manage.py seed_data
```

### 6. Start the Development Server
```powershell
python manage.py runserver
```
Open **http://127.0.0.1:8000/** in your browser.

---

## PostgreSQL & Redis Setup (Production)

### PostgreSQL
1. Install `psycopg2-binary`: `pip install psycopg2-binary`
2. Set in `.env`:
   ```env
   DB_ENGINE=postgresql
   DB_NAME=smart_inventory
   DB_USER=postgres
   DB_PASSWORD=your_password
   DB_HOST=localhost
   DB_PORT=5432
   ```
3. Inspect query plans in PostgreSQL with:
   ```sql
   EXPLAIN (ANALYZE, BUFFERS) SELECT id, name FROM inventory_product WHERE sku = 'SKU-000100';
   ```

### Redis
1. Start a Redis server (`redis-server` or Docker: `docker run -p 6379:6379 redis:7`).
2. Set in `.env`:
   ```env
   USE_REDIS=True
   REDIS_URL=redis://127.0.0.1:6379/1
   ```

---

## Django Debug Toolbar Configuration

- Configured in `config/settings/development.py` (`DEBUG = True` only).
- `INTERNAL_IPS = ["127.0.0.1", "localhost"]`.
- Mounted at `/__debug__/` in `config/urls.py` only when `settings.DEBUG` is `True`.
- **How to use the SQL Panel**:
  1. Open any page (e.g., `http://127.0.0.1:8000/products/`).
  2. Click **SQL** in the right-hand Debug Toolbar.
  3. Inspect total query count, execution time (ms), and duplicate/similar query highlights.

---

## REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/products/` | Paginated, cached product list (`select_related`) |
| `POST` | `/api/products/` | Create product + stock & invalidate cache |
| `GET` | `/api/products/{id}/` | Retrieve product details |
| `PUT` | `/api/products/{id}/` | Update product & invalidate cache |
| `DELETE` | `/api/products/{id}/` | Delete product & invalidate cache |
| `GET` | `/api/categories/` | Cached category list with `annotate()` counts |
| `GET` | `/api/orders/` | Paginated orders (`select_related` + `prefetch_related`) |
| `GET` | `/api/dashboard/stats/` | Cached dashboard KPIs + cache/request metrics |
| `GET` | `/api/performance/slow-query/` | Live unoptimized N+1 query measurement |
| `GET` | `/api/performance/optimized-query/` | Live optimized `select_related` + `only()` measurement |
| `GET` | `/api/performance/cached-summary/` | `@cache_page` decorated category summary |
| `POST` | `/api/performance/run-benchmark/` | Execute full benchmark suite and persist results |
| `GET` | `/api/performance/benchmarks/` | Benchmark history + `EXPLAIN QUERY PLAN` output |

---

## Running Performance Benchmarks & Tests

### Run CLI Benchmarks
```powershell
python manage.py run_benchmarks
```

### Measured Results (10,000 Products / 5,000 Orders on SQLite)

| Benchmark | Unoptimized Queries | Optimized Queries | Unoptimized Time | Optimized Time |
| :--- | :---: | :---: | :---: | :---: |
| Products List (100 rows) | 201 | 1 | 139.91 ms | 5.50 ms |
| Orders + Items (50 orders) | 201 | 2 | 163.22 ms | 12.86 ms |
| Category Aggregation (20 categories) | 21 | 1 | 395.23 ms | 125.34 ms |
| Category Summary (Uncached vs Cached) | 1 | 0 | 97.33 ms | 0.06 ms |

### Run Automated Tests
```powershell
python manage.py test tests -v 2
```
