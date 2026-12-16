import { expect, test } from "@playwright/test";

test("loads the viewer and palace model", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));

  const modelResponsePromise = page.waitForResponse((response) =>
    response.url().endsWith("/assets/sanssouci.glb"),
  );
  await page.goto("/EternalSunshine/SchlossSanssouci/");
  const modelResponse = await modelResponsePromise;

  await expect(page.getByRole("heading", { name: "Explore the palace" })).toBeVisible();
  await expect(page.locator("#error")).toBeHidden();
  expect(modelResponse.status()).toBe(200);
  expect(pageErrors).toEqual([]);
});
