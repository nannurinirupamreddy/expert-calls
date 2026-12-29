import { expect, test } from "@playwright/test";

test("search finds churn reasons and filters to churned speakers", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("topic").fill("why did customers churn");
  await page.getByRole("button", { name: "Go" }).click();
  await expect(page.getByTestId("quote").first()).toBeVisible();
  await page.getByRole("button", { name: "Churned" }).click();
  await expect(page.getByTestId("results")).toHaveAttribute("aria-busy", "false");
  await expect(page.getByTestId("quote").filter({ hasNotText: "Churned" })).toHaveCount(0);
  await expect(page.getByTestId("quote").first()).toContainText("Churned");
});

test("a quote's reference opens the transcript at that moment", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("topic").fill("win rate against Paywise");
  await page.getByRole("button", { name: "Go" }).click();
  await page.getByRole("link", { name: "CP1@00:45" }).click();
  await expect(page.getByTestId("highlighted")).toContainText("we win about 40 percent of deals");
});

test("compare shows all four perspectives on one topic", async ({ page }) => {
  await page.goto("/#/compare");
  await page.getByTestId("topic").fill("multi-entity");
  await page.getByRole("button", { name: "Go" }).click();
  for (const role of ["customer", "churned", "competitor", "expert"]) await expect(page.getByTestId(`col-${role}`)).toBeVisible();
  await expect(page.getByTestId("col-churned")).toContainText("five legal entities");
});

test("memo without a model shows verbatim quotes with working citations", async ({ page }) => {
  await page.goto("/#/memo");
  await page.getByTestId("topic").fill("Sage Intacct sync problems");
  await page.getByRole("button", { name: "Go" }).click();
  await expect(page.getByTestId("memo")).toContainText("No model configured");
  const first = page.getByTestId("claim").first();
  await expect(first).toContainText("Sage Intacct");
  await first.locator("a.cite").click();
  await expect(page.getByTestId("highlighted")).toContainText("Sage Intacct");
});
