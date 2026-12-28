import {
  test,
  expect,
  type Page,
} from "../frontend/node_modules/@playwright/test";

async function checkLayout(page: Page) {
  const overflow = await page.evaluate(() => {
    const root = document.documentElement;
    return [
      root,
      ...document.querySelectorAll(
        "nav, .metrics, form, article, details[open], main",
      ),
    ]
      .filter((el) => el.scrollWidth > el.clientWidth + 2)
      .map((el) => el.tagName + " " + el.clientWidth + "/" + el.scrollWidth);
  });
  expect(overflow).toEqual([]);
}
test("responsive worker journey", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await page.goto("/");
  const demo = page.getByText("Explore synthetic demo");
  await expect(demo).toBeVisible();
  await checkLayout(page);
  await demo.click();
  await expect(page.locator(".metrics")).toBeVisible();
  for (const [width, height] of [
    [320, 568],
    [360, 800],
    [390, 844],
    [430, 932],
    [844, 390],
    [768, 1024],
    [1024, 768],
    [1366, 768],
    [1440, 900],
    [1920, 1080],
  ]) {
    await page.setViewportSize({ width, height });
    await checkLayout(page);
  }
  for (const [label, title] of [
    ["Evidence", "Evidence"],
    ["Reconcile", "Reconciliation"],
    ["Reports", "Reports & cases"],
    ["Settings", "Your work preferences"],
  ]) {
    await page.setViewportSize({ width: 320, height: 568 });
    await page
      .getByRole("navigation")
      .getByText(label, { exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: title, exact: true }),
    ).toBeVisible();
    for (const width of [320, 390, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: 844 });
      await checkLayout(page);
    }
  }
});
