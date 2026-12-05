# Vercel deployment

## Hosting boundary

Deploy `frontend/` as its own Vercel project. It is a Next.js 15 App Router application and Vercel's Next.js builder handles its pages, static assets, and routing. The FastAPI application and PostgreSQL database are a separate service: this repository does not define a Vercel Python Function adapter, and its current API connects to a persistent database. Deploy the backend to a Python-capable service and PostgreSQL to a managed database, then point the frontend at the public HTTPS API origin.

Do not use the repository root as the frontend project root. In Vercel, set **Root Directory** to `frontend`.

## Vercel project settings

| Setting | Value |
| --- | --- |
| Framework Preset | Next.js |
| Root Directory | `frontend` |
| Build Command | `npm run build` (or Vercel default) |
| Output Directory | Vercel/Next.js default; leave unset (do not use `out` or `public`) |
| Install Command | `npm install` until a lockfile is committed; then `npm ci` |
| Node.js version | 20.x |

`frontend/vercel.json` adds response security headers. No rewrite is required: Next.js App Router serves `/`, `/login`, `/register`, and `/dashboard` directly. There are no frontend API routes, feeds, generated search indexes, static export, or scheduled jobs in this repository.

## Build-time and runtime behavior

- Vercel installs the frontend dependencies and runs `next build`. The build compiles the App Router pages and bundles `NEXT_PUBLIC_API_URL` into browser code.
- The browser calls the FastAPI service for `/api/v1/auth/*`. Set `NEXT_PUBLIC_API_URL` to the backend origin without a trailing slash, for example `https://api.example.com`.
- The backend's `DATABASE_URL`, `SECRET_KEY`, `APP_ENV`, `ALLOWED_ORIGINS`, and logging settings belong on the backend host, not in the Vercel frontend project. Run Alembic migrations as a one-off release task against the production database; do not run migrations during the Next.js build.
- No scheduled feed/data pipeline exists. If one is added, run it as a GitHub Actions scheduled workflow or a dedicated job/queue, not as a Vercel build step. Vercel Cron would require an authenticated HTTP endpoint and is not currently needed.

## CORS and auth caveats

The frontend stores the bearer token in browser local storage and makes cross-origin API requests. Configure backend `ALLOWED_ORIGINS` to include the exact Vercel production origin and any preview origin you intend to use. Avoid `*` when credentials are enabled. Current requests do not use cookies, so cookie credential support is not required. `NEXT_PUBLIC_API_URL` is public and must never contain secrets.

The backend's default `ALLOWED_ORIGINS` only includes localhost; production login/register will fail browser preflight until configured. Its logging setup writes `logs/app.log`, which is ephemeral and potentially read-only on serverless platforms; use stdout/stderr or an external logging service if hosting the API serverlessly. The recommended separate container/Python service can also use persistent service-level logging.

## Environment variables

### Vercel frontend

Set `NEXT_PUBLIC_API_URL` for **Production**, **Preview**, and **Development** as appropriate. Use a reachable HTTPS backend URL for deployed environments. It is needed for functional authentication but the Next.js build can complete without it because the frontend falls back to localhost.

### Backend host

Set `DATABASE_URL` (PostgreSQL URL using the asyncpg driver), a cryptographically random `SECRET_KEY`, `APP_ENV=production`, and `ALLOWED_ORIGINS` as a JSON array, for example `["https://your-app.vercel.app"]`. Optional settings are `API_PORT`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `LOG_LEVEL`, and `LOG_FILE`. Do not seed the documented default admin account in production without changing its password.
