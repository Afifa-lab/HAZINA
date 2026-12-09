# HAZINA — Discover Your Treasure.

HAZINA is a full-stack Django e-commerce web application built with server-side validation, session-based shopping cart persistence, user authentication, atomic checkout processing, and a responsive burgundy-and-ivory editorial storefront.

> [!NOTE]
> Checkout uses **simulated payment confirmation** (`simulated_paid`). No live payment gateway, automated email delivery, or production deployment is configured out of the box.

---

## Features

- **Storefront Homepage (`/`)**
  - Curated hero banner (`static/images/hazina-hero.png`), category navigation (`Fashion`, `Technology`, `Lifestyle`, `Accessories`), featured product collection (`is_featured=True`), brand story section, and responsive layout.
- **Product Catalogue (`/products/`)**
  - Displays all database products with `GET ?category=` filtering (`fashion`, `technology`, `lifestyle`, `accessories`, plus `All Products`), safe fallback to `All Products` on invalid category values, and graceful empty-state handling.
- **Product Detail (`/product/<id>/`)**
  - Shows product image (with a `✧` placeholder fallback when no image is uploaded), category breadcrumb, INR (`₹`) pricing, stock availability badge, description, and an accessible `−` / `+` quantity stepper with manual numeric entry clamped between `1` and available stock.
- **Session-Based Shopping Cart (`/cart/`)**
  - Guest-friendly Django session cart merged by product ID (preventing duplicate rows), `Decimal` unit/line/cart subtotal calculations, quantity increment/decrement/remove actions, live stock validation, stale/out-of-stock item cleanup, `sessionStorage` scroll restoration across quantity updates, and a persistent `Cart (n)` badge in the navigation bar.
- **Authentication & User Profile (`/register/`, `/login/`, `/logout/`, `/profile/`)**
  - Account registration with case-insensitive email uniqueness and Django password validators, login with safe `next` redirect validation (`url_has_allowed_host_and_scheme`), CSRF-protected `POST`-only logout, and cart preservation across registration, login, and logout.
  - Authenticated navbar displays a circular initial profile icon linking to a login-protected **My Profile** page (`request.user` only—no user ID or username in the URL).
- **Checkout & Order Processing (`/checkout/`, `/orders/`, `/orders/<order_number>/confirmation/`)**
  - Login-required delivery form (`full_name`, normalized `10–15` digit `phone`, `address`, `city`, `state`, normalized `6`-digit `pin_code`) with clear validation summaries.
  - Server-side `Decimal` pricing (browser-submitted totals/prices are ignored), `transaction.atomic()` order creation with `Order` / `OrderItem` name & price snapshots (`HZN-YYYYMMDD-XXXXXX`), conditional atomic stock deduction (`WHERE stock >= qty`), one-time session `checkout_token` + PRG duplicate-submission protection, owner-only confirmation pages, and order history.
- **Django Admin (`/admin/`)**
  - Registered management interfaces for `Product`, `Order` (with inline `OrderItem` details), and `OrderItem`.

---

## Tech Stack

| Layer | Technology / Version |
| :--- | :--- |
| Language | Python `3.13.14` |
| Web Framework | Django `6.1.4` |
| Image Processing | Pillow `13.0.0` |
| Database | SQLite (`db.sqlite3` locally; isolated in-memory SQLite for tests) |
| Supporting Packages | `asgiref==3.13.0`, `sqlparse==0.6.1`, `tzdata==2026.6` |
| Frontend | HTML5, CSS3 (vanilla responsive layout), Vanilla JavaScript |

---

## Project Structure

```text
.
├── config/
│   ├── asgi.py
│   ├── settings.py               # Environment-driven dev/prod configuration
│   ├── urls.py                   # Store, cart, auth, profile, checkout, and order routes
│   └── wsgi.py
├── media/
│   └── products/                 # Sample catalog product images
├── static/
│   ├── css/
│   │   └── style.css             # Legacy/unused stylesheet (active styles are inline in templates)
│   ├── images/
│   │   └── hazina-hero.png       # Homepage hero banner
│   └── js/
│       └── script.js             # Legacy/unused script (active scripts are inline in templates)
├── store/
│   ├── migrations/
│   │   ├── 0001_initial.py       # Product model
│   │   └── 0002_order_orderitem.py # Order & OrderItem models
│   ├── admin.py                  # Admin registrations for Product, Order, OrderItem
│   ├── context_processors.py     # Global cart_item_count for navigation
│   ├── forms.py                  # RegisterForm & CheckoutForm
│   ├── models.py                 # Product, Order, OrderItem
│   ├── tests.py                  # 30 automated unit & integration tests
│   └── views.py                  # Storefront, cart, auth, profile, checkout, orders
├── templates/
│   └── store/
│       ├── cart.html
│       ├── checkout.html
│       ├── home.html
│       ├── login.html
│       ├── order_confirmation.html
│       ├── order_history.html
│       ├── product_detail.html
│       ├── product_list.html
│       ├── profile.html
│       └── register.html
├── .env.example                  # Safe environment variable template
├── .gitignore                    # Excludes db.sqlite3, venv/, .env, __pycache__/
├── manage.py
└── requirements.txt
```

---

## Local Setup & Running

### 1. Clone the Repository

```bash
git clone https://github.com/Afifa-lab/HAZINA.git
cd HAZINA
```

### 2. Create and Activate a Virtual Environment

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Create Your Local `.env` File

Copy `.env.example` to `.env` (`.env` is already ignored by `.gitignore`; never commit your `.env` file or real secrets):

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

Generate a fresh secret key using Django's built-in utility:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Open `.env` and update the local development values:

```ini
DJANGO_DEBUG=True
DJANGO_SECRET_KEY=<paste-your-generated-secret-key-here>
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

### 5. Set Up the Database & Migrations

Apply all Django and `store` migrations (`0001_initial` and `0002_order_orderitem`):

```bash
python manage.py migrate
```

> [!IMPORTANT]
> Fresh installations do **not** include `db.sqlite3`, sample products, or user accounts. After running `migrate`, create an admin account and add products through Django Admin before browsing the storefront.

Create a superuser account:

```bash
python manage.py createsuperuser
```

### 6. Run the Development Server

Verify the project configuration and start the server:

```bash
python manage.py check
python manage.py runserver
```

1. Visit `http://127.0.0.1:8000/admin/` and log in with your superuser account to add `Product` records (you can reuse the sample product images included in `media/products/` and mark featured items with `is_featured=True`).
2. Visit `http://127.0.0.1:8000/` to browse the HAZINA storefront.

---

## Environment Variables Reference

All configuration variables documented in [`.env.example`](.env.example):

| Variable | Default / Required | Description |
| :--- | :--- | :--- |
| `DJANGO_DEBUG` | Defaults to `False` | Accepts `1`, `true`, `yes`, `on`, `0`, `false`, `no`, `off` (invalid values raise `ImproperlyConfigured`). Set to `True` for local HTTP development. |
| `DJANGO_SECRET_KEY` | **Required** | Unique 50+ character random key. Missing keys raise `ImproperlyConfigured`; `django-insecure-` keys are rejected when `DJANGO_DEBUG=False`. |
| `DJANGO_ALLOWED_HOSTS` | Local: `127.0.0.1,localhost` / Prod: **Required** | Comma-separated hostnames. Must be explicitly provided when `DJANGO_DEBUG=False`. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Optional | Comma-separated trusted HTTPS origins (e.g., `https://example.com,https://www.example.com`). |
| `DJANGO_SECURE_SSL_REDIRECT` | `True` when `DEBUG=False` | Redirects HTTP requests to HTTPS in production mode. |
| `DJANGO_SECURE_HSTS_SECONDS` | `3600` when `DEBUG=False` | HTTP Strict Transport Security duration in seconds when `DEBUG=False`. |
| `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` | `False` | Enables `includeSubDomains` on HSTS when `DEBUG=False`. |
| `DJANGO_SECURE_HSTS_PRELOAD` | `False` | Enables HSTS `preload` directive when `DEBUG=False`. |
| `DJANGO_USE_X_FORWARDED_PROTO` | `False` | Enables `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')` when `DEBUG=False` behind a trusted TLS-terminating reverse proxy. |

---

## Running Automated Tests

HAZINA includes **30 automated tests** across **6 test classes** in `store/tests.py`, executed against Django's isolated in-memory test database (without modifying your local `db.sqlite3`):

- `AuthFeatureTests` (`6` tests): registration auto-login, duplicate username & case-insensitive email rejection, password validators, login success/failure, `POST`-only logout, cart preservation across auth transitions, and safe `next` redirect validation.
- `CatalogueAndEdgeCaseTests` (`5` tests): featured vs. full catalogue filtering, invalid category fallback, empty category/catalogue states, missing-image `✧` fallback, out-of-stock UI/server rejection, and `404` on invalid product IDs.
- `CartTests` (`5` tests): empty cart display, merging duplicate product entries, session persistence across pages, `+`/`−` updates and minimum-quantity guard, invalid/over-stock quantity rejection, multi-product `Decimal` subtotals, and item removal.
- `CheckoutAndOrderTests` (`8` tests): `@login_required` redirects, empty cart handling, invalid form retry preservation, phone & PIN normalization + validation display, server-side pricing immunity against tampered form values, `OrderItem` snapshots, atomic stock rollback, duplicate `checkout_token` submission rejection, and owner-only confirmation & order history.
- `ProfileTests` (`4` tests): login protection on `/profile/`, own-account display & order count, strict `request.user` isolation (`404` on `/profile/<id>/`), and circular initial profile icon vs. guest navigation.
- `SecurityAndEndpointMethodTests` (`2` tests): `Client(enforce_csrf_checks=True)` rejecting `POST` requests without CSRF tokens (`403`), and `GET` rejection (`405`) on `POST`-only cart endpoints.

Run the system check and test suite:

```bash
python manage.py check
python manage.py test store -v 2
```

---

## Current Limitations & Production Considerations

- **Simulated Payment Only:** Placing an order records `payment_status = 'simulated_paid'` immediately. Integrate a real payment gateway with server-side webhook/signature verification before accepting real transactions.
- **No Seed Data / Fixtures:** Fresh clones start with an empty database; products must be created via Django Admin (`/admin/`).
- **No Email Sending Implemented:** The application does not currently send emails. Registration emails, order confirmation emails, and password-reset email flows are not implemented. Django's default development `MAILERS['default']['BACKEND']` is configured as `django.core.mail.backends.console.EmailBackend`; no production email delivery is configured.
- **Regional Formatting Defaults:** Prices are formatted in INR (`₹`), and checkout validates 6-digit PIN codes and 10–15 digit phone numbers.
- **Production Serving & Checklist:** When deploying with `DJANGO_DEBUG=False`, run `python manage.py collectstatic` (`STATIC_ROOT` points to `staticfiles/`), configure external static and media file serving, ensure HTTPS and `DJANGO_ALLOWED_HOSTS` are set, and review `python manage.py check --deploy`.
