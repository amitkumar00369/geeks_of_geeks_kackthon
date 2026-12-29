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
test("new worker reviews CSV and tracks an open case",async({page})=>{
 await page.goto("/")
 await page.getByText("Create account").click()
 await page.getByLabel("Username").fill("trial"+Date.now())
 await page.getByLabel(/Password/).fill("synthetic-only")
 await page.getByText("Register",{exact:true}).click()
 await expect(page).toHaveURL(/\/settings$/)
 for (const [label, heading] of [
   ["Evidence", "Evidence"],
   ["Reconcile", "Reconciliation"],
   ["Reports", "Reports & cases"],
   ["Overview", "Earnings overview"],
   ["Settings", "Your work preferences"],
 ]) {
   await page.getByRole("link", {name: label, exact: true}).click()
   if (label === "Evidence") await page.reload()
   await expect(page.getByRole("heading", {name: heading, exact: true})).toBeVisible()
 }
 await page.getByText("Save preferences").click()
 await page.getByText("Add evidence").click()
 await page.locator('input[type=file]').setInputFiles("public/example.csv")
 await expect(page.getByText("Accept values")).toHaveCount(2)
 await page.getByText("Accept values").first().click()
 await expect(page.getByText(/CSV row 2 .* accepted/)).toBeVisible()
 await page.getByText("Accept values").last().click()
 await expect(page.getByText(/CSV row 3 .* accepted/)).toBeVisible()
 await page.getByText("Reports",{exact:true}).click()
 await page.getByText("Open case").click()
 await page.getByLabel("Follow-up note").fill("Requested itemisation")
 await page.getByText("Record update").click()
 await expect(page.getByText(/Requested itemisation/)).toBeVisible()
 await page.getByText("Sign out").click()
 await expect(page.getByText("Sign in",{exact:true})).toBeVisible()
})
