import { test, expect } from "../frontend/node_modules/@playwright/test";
test("review adjustment", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Explore synthetic demo").click();
  await expect(page.getByText("₹1,250").first()).toBeVisible();
  await page.getByText(/pending verification/).click();
  await page.getByText("Accept values").click();
  await expect(
    page.getByText(/Manual|CSV row 2 · accepted/).first(),
  ).toBeVisible();
  await page.getByText("Overview", { exact: true }).click();
  await expect(page.getByText("₹1,000").first()).toBeVisible();
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
