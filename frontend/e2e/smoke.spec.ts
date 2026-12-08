import { test, expect } from "@playwright/test";
test("muestra el inicio de sesión sin sesión", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Stock Vision" })).toBeVisible();
  await expect(page.getByPlaceholder("Email")).toBeVisible();
});
