# KaamKaHisaab
**Every hour. Every task. Every rupee accounted for.**

Compare task rates, receipts, incentives and deductions. Every counted record links back to evidence. A difference is a prompt to check records, never an allegation.

## Run with Docker Desktop or Linux Compose
Use a clean checkout with Docker running. Copy .env.example to .env if absent and set POSTGRES_PASSWORD to a new random alphanumeric string. Keep it stable for the lifetime of the volume. This development workspace already has an ignored .env.

```sh
docker compose up -d --build --wait
docker compose ps
```

Open [the local app](http://127.0.0.1:37651) and select **Explore synthetic demo**. Health is available at [/api/health](http://127.0.0.1:37651/api/health). Set WEB_PORT in .env if needed. Stop with `docker compose stop`. Restart with `docker compose start`. Preserve the ledger volume.

## Local development
Use Python 3.12, uv, Node 22.17+ and npm. Install Tesseract with English and Hindi trained data on PATH for scanned evidence. Without OCR, CSV and manual review work. From backend run each command in order.

```sh
uv sync --frozen
uv run alembic upgrade head
uv run pytest -q --cov=app
uv run uvicorn app.main:app --no-access-log
```

The API defaults to backend/ledger.db for development. Set DATABASE_URL to a postgresql+psycopg URL before migration for PostgreSQL. In another terminal from frontend run

```sh
npm ci
npm test
npm run lint
npm run build
npm run dev
```

Visit http://127.0.0.1:5173 (or the hostname Vite prints). For mobile tests stop both development processes first. From frontend run `npx playwright install chromium webkit firefox` then `npm run e2e`. It starts its own API with browser.db and Vite. Use npm 11 if npm 10 reports edgesOut during dependency resolution.

## Read next
- [Worker guide and demo script](docs/USER_GUIDE.md)
- [Problem](docs/PROBLEM_STATEMENT.md), [research and interviews](docs/RESEARCH.md), [design decisions](docs/ARCHITECTURE.md), [flow](docs/HLD.md), [schema](docs/LLD.md) and [API](docs/API.md)
- [Privacy](docs/SECURITY.md), [deployment and AI](docs/DEPLOY.md), [limitations](docs/LIMITATIONS.md)
- [Progress and submission checklist](docs/PROGRESS.md), [engineering evidence](evidence/INDEX.md)

Use synthetic data for evaluation. Review limitations before any use with personal records.
