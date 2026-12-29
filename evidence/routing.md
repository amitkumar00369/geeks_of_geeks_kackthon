# Routing verification for 8777cfe

An empty profile previously hid every route behind Settings. The new worker test visits all five pages before saving and reloads Evidence.

- Backend `uv run pytest -q` passed 122 tests with a TestClient deprecation warning. `uv run ruff check app` passed. Earlier `uv run ruff check .` reported existing lint errors including migration imports.
- Frontend `npm.cmd test` passed 2 tests and `npm.cmd run build` succeeded. Sandbox access errors for uv and Vite required reruns outside the sandbox.
- `npm.cmd run e2e -- --config route-check.ts --project chromium -g "new worker"` passed once using browser.db and temporary Vite/API ports 5197/8097 to avoid active servers. Temporary configs removed. With default ports free use `npm run e2e -- --project chromium -g "new worker"`. Other browsers were not rerun.
