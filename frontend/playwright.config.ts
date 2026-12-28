import { defineConfig } from "@playwright/test";
export default defineConfig({
  projects: [
    {
      name: "chromium",
      use: { browserName: "chromium", hasTouch: true, isMobile: true },
    },
    {
      name: "webkit",
      use: { browserName: "webkit", hasTouch: true, isMobile: true },
    },
    { name: "firefox", use: { browserName: "firefox" } },
  ],
  workers: 1,
  testDir: "../tests",
  use: {
    baseURL: "http://127.0.0.1:5173",
    viewport: { width: 390, height: 844 },
  },
  webServer: [
    {
      command:
        "uv run alembic upgrade head && uv run uvicorn app.main:app --no-access-log",
      cwd: "../backend",
      env: { DATABASE_URL: "sqlite:///browser.db" },
      url: "http://127.0.0.1:8000/api/health",
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --strictPort",
      url: "http://127.0.0.1:5173",
    },
  ],
});
