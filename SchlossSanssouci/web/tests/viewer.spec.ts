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

test("supports reversed strafe, sprint, jump, and crawl controls", async ({ page }) => {
  await page.goto("/EternalSunshine/SchlossSanssouci/");
  await expect(page.getByRole("heading", { name: "Explore the palace" })).toBeVisible();
  await page.getByRole("button", { name: "Enter the palace" }).click();

  const canvas = page.locator("#viewport");
  await expect(page.locator("#control-instructions")).toContainText(
    "Browser shortcuts captured",
  );
  const readPosition = async () => {
    const position = await canvas.getAttribute("data-player-position");
    if (!position) throw new Error("Player position is unavailable.");
    return position.split(",").map(Number);
  };

  await page.keyboard.down("w");
  await page.waitForTimeout(3500);
  await page.keyboard.up("w");
  const [startX] = await readPosition();
  await page.keyboard.down("a");
  await page.waitForTimeout(350);
  await page.keyboard.up("a");
  const [afterA] = await readPosition();
  expect(afterA).toBeGreaterThan(startX);

  await page.keyboard.down("d");
  await page.waitForTimeout(350);
  await page.keyboard.up("d");
  const [afterD] = await readPosition();
  expect(afterD).toBeLessThan(afterA);

  await page.keyboard.press("r");
  const [, , startZ] = await readPosition();
  await page.keyboard.down("w");
  await page.waitForTimeout(2200);
  await page.keyboard.up("w");
  const [, , normalZ] = await readPosition();
  await page.keyboard.press("r");

  await page.keyboard.down("Shift");
  await page.keyboard.down("w");
  await page.waitForTimeout(2200);
  await page.keyboard.up("w");
  await page.keyboard.up("Shift");
  const [, , sprintZ] = await readPosition();
  const normalDistance = normalZ - startZ;
  const sprintDistance = sprintZ - startZ;
  expect(normalDistance).toBeGreaterThan(0.2);
  expect(sprintDistance).toBeGreaterThan(normalDistance * 1.25);

  await page.keyboard.press("r");
  const [, standingY] = await readPosition();
  await page.keyboard.down("Space");
  await expect
    .poll(
      async () => {
        const [, y] = await readPosition();
        return y;
      },
      { timeout: 3000, intervals: [50, 100, 250] },
    )
    .toBeGreaterThan(standingY + 0.4);
  await page.keyboard.up("Space");
  const [, jumpY] = await readPosition();
  expect(jumpY).toBeGreaterThan(standingY + 0.4);

  await page.keyboard.press("r");
  const [, standingAgainY] = await readPosition();
  await page.keyboard.down("c");
  await expect(canvas).toHaveAttribute("data-player-stance", "crawling");
  const [, crawlingY] = await readPosition();
  expect(crawlingY).toBeLessThan(standingAgainY - 0.5);
  await page.keyboard.up("c");
  await expect(canvas).toHaveAttribute("data-player-stance", "standing");
  const [, standingAfterCrawlY] = await readPosition();
  expect(standingAfterCrawlY).toBeGreaterThan(crawlingY + 0.5);

  await page.keyboard.press("Control+w");
  await expect(canvas).toBeVisible();

  await page.keyboard.press("Escape");
  await expect(page.getByRole("heading", { name: "Explore the palace" })).toBeVisible();
});
