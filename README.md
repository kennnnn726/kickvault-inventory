# KickVault Inventory

KickVault uses Python Reflex, PostgreSQL, and Redis-backed Reflex state in production. The admin dashboard manages sneaker inventory by US size, fulfillment, and analytics. The public storefront is at `/`. Customers can register at `/login`, browse or fill a bag as a guest, and sign in to place an order or view their own history. Checkout records the selected payment method for fulfillment. The digital payment choices are demonstrations without a payment gateway.

## Local development

Use Python 3.12 and a PostgreSQL database. Set `DATABASE_URL` in `.env` from `.env.example`.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m inventory_app.seed admin admin
python -m inventory_app.seed customer user
reflex run
```

The account command prompts for a unique password of at least 12 characters. It also resets an existing account by username and invalidates its previous sessions. The old shipped default passwords cannot sign in. Other legacy passwords are upgraded to Argon2id at sign-in. Account hashes remain server-side.

### Existing PostgreSQL installations

Take a database backup and verify it by restoring it on staging first. Stop the previous application before running `alembic upgrade head` against the existing PostgreSQL URL. The migration adopts existing KickVault tables and adds checkout keys, indexes, notifications, login throttling, and payment-method storage. Product, user, and order records are retained. Existing orders without a recorded method default to Cash on Delivery. Reset any accounts that used the original default passwords before reopening access.

Archiving is the inventory delete action. It hides a sneaker from the storefront and retains its order references. Restore is available from **Show Archived**. Automatic tags flag 1–5 available pairs as low stock and 50 or more as overstock. Zero stock always shows as out of stock. An admin edit opened before a checkout must be reopened with the latest stock before saving.

## Production with Docker Compose

1. Set `SITE_ADDRESS` to the public hostname and `PUBLIC_ORIGIN` to its HTTPS origin. Point DNS at the host and allow inbound TCP 80 and 443 for Caddy. Set `POSTGRES_PASSWORD`, `DATABASE_URL`, and `REFLEX_SECRET_KEY` in the deployment environment. Generate URL-safe database and signing secrets, for example with `openssl rand -hex 32`. Keep the signing key stable across restarts and replicas.
2. For the bundled PostgreSQL instance, use hostname `postgres`, user/database `kickvault`, and the same password in its URL and `POSTGRES_PASSWORD`. For a managed instance, set its URL and provider-required TLS settings.
3. Run `docker compose config --quiet` and `docker compose up -d --build`. The migration container must succeed before the app starts. Caddy serves the exported Reflex frontend and forwards `/api/*`, including WebSocket and session routes, to the backend. The backend, PostgreSQL, and Redis have no published ports. The configuration trusts one reverse proxy hop.
4. Provision accounts with `docker compose exec backend python -m inventory_app.seed admin admin` and `docker compose exec backend python -m inventory_app.seed customer user` on a new installation. Use the production HTTPS origin for the final sign-in and checkout smoke test.

For a local Compose smoke test, set `SITE_ADDRESS=:8080`, `HTTP_PORT=8080`, and `PUBLIC_ORIGIN=http://localhost:8080` before building. Rebuild the frontend whenever the public origin changes.

### Health and logs

- `GET /api/ping` checks the Reflex process. `GET /api/ready` returns HTTP 200 after the expected migration, a PostgreSQL change-stream connection, and Redis (when enabled) are healthy. Configure uptime monitoring for both endpoints and alert on repeated readiness failures.
- Use `docker compose ps` and `docker compose logs --since 15m proxy backend migrate postgres redis` to diagnose failures. Caddy writes JSON access logs. Backend logs include login success, checkout commits, order status changes, change-stream reconnects, and database failures. Compose rotates stdout logs.
- PostgreSQL sends a notification only after commit. One asynchronous listener per backend process wakes the relevant sessions, which read a consistent snapshot without blocking the event loop. Sessions resync periodically and after the listener reconnects. Under normal conditions the UI updates when it receives the commit notification.
- Back up the PostgreSQL volume or managed database and the `sneaker_photos` volume regularly. Older loopback photo links are resolved against the current storefront origin. The Caddy data volume holds certificates. Redis stores session state and a failed Redis readiness check means review the Redis service before reopening traffic.

## Verification

Run the tests only against a **dedicated test database**. The tests create users, products, and orders.

```sh
pip install pytest playwright
playwright install chromium
DATABASE_URL="<test-db-url>" alembic upgrade head
DATABASE_URL="<test-db-url>" python -m pytest -q tests/test_inventory.py
DATABASE_URL="<test-db-url>" KICKVAULT_TEST_URL=http://localhost:8080 python -m pytest -q tests/test_browser.py
```

The browser suite expects the running app to use that same test database. Set `CHROMIUM_PATH` when using an installed Chromium executable. The tests use separate browser contexts for admin, customer, and anonymous sessions.

| Rubric criterion | Points | Implementation and verification |
|---|---:|---|
| Authentication and role control | 20 | Reflex session binding, server-owned roles, server-side event and database guards, route and render guards, login throttling, Argon2id, account revocation, and guarded export. Tests cover anonymous routes, cross-role routes, cross-role service calls, and login throttling. |
| Admin inventory CRUD and stock | 25 | Create, list, edit, archive/restore, per-size quantities, automatic and manual stock tags, and stale edit rejection. Tests cover CRUD, thresholds, and simultaneous inventory changes. |
| User cart and checkout | 20 | Per-size bag quantities, immediate totals, purchase confirmation, money rounding, atomic stock writes, and checkout idempotency. Tests cover competing checkouts, replay, changed prices, rollback, and visible totals. |
| Real-time sync and stock update | 15 | Committed PostgreSQL notifications refresh admin orders, inventory, and customer history. Tests cover checkout propagation and cancellation/reopen stock adjustments. |
| Reflex code architecture | 10 | Typed DTOs, separate Reflex UI/state modules, focused database transaction services, and a shared asynchronous change listener. |
| UI/UX and cross-device responsiveness | 10 | Existing desktop design with mobile navigation, contained table scrolling, bounded dialogs, live badges, and toasts. Chromium checks page overflow at 320, 390, 768, and 1280 pixels. |
| Data visualization and streaming | 15 | Existing responsive Recharts charts react to committed stock and order changes. Background reads run outside the Reflex state lock with explicit loading, failure, and retry handling. |
| Performance and state optimization | 10 | Auth, live data, admin, and cart substates, backend-only sensitive fields, cached computed variables, debounced search, batched order queries, and equality checks before sending state changes. |
| Deployment and observability | 10 | Production frontend/backend images, Caddy with automatic TLS, PostgreSQL, Redis, Alembic startup, dependency health checks, rotating logs, and backup/monitoring instructions. |

The rubric weights total 135 points. The instructor determines the awarded score.
