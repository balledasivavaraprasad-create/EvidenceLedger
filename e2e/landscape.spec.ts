import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/**", (route) => route.fulfill({ status: 401, json: { detail: "Not authenticated" } }));
});

test("separate landscape concept keeps its opening usable across breakpoints", async ({ page }) => {
  const errors: string[] = [];
  const frames: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (request) => { if (request.url().includes("/frames/")) frames.push(request.url()); });
  for (const width of [320, 390, 768, 856, 1024, 1440, 1920]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("A clearer viewof the evidence.");
    await expect(page.getByRole("link", { name: "Follow a claim" })).toBeInViewport();
    await expect(page.getByRole("link", { name: "Sign in", exact: true }).first()).toBeInViewport();
    expect(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 2)).toBe(false);
  }
  expect(frames).toEqual([]);
  expect(errors).toEqual([]);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const result = await new AxeBuilder({ page }).analyze();
  expect(result.violations.filter((item) => item.impact === "critical" || item.impact === "serious")).toEqual([]);
});

test("phone sample reveals its exact source nearby without moving the claim", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("link", { name: "Try a sample", exact: true }).click();
  await expect(page.locator("#concept-sample-heading")).toBeFocused();
  await expect(page.locator(".concept-source")).not.toHaveAttribute("open", "");
  const claim = page.locator(".concept-finding");
  const before = await claim.boundingBox();
  await page.locator(".concept-source summary").click();
  await expect(page.locator(".concept-source blockquote")).toBeInViewport();
  const after = await claim.boundingBox();
  expect(Math.abs((after?.y ?? 0) - (before?.y ?? 0))).toBeLessThan(2);
  await page.locator(".concept-source summary").click({ clickCount: 3, delay: 75 });
  await expect(page.locator(".concept-source")).not.toHaveAttribute("open", "");
  await page.getByRole("button", { name: /Step 3/ }).click();
  await expect(page.getByRole("button", { name: /Step 3/ })).toHaveAttribute("aria-current", "step");
  await expect(page.locator("#concept-step-2")).toBeInViewport();
});

test("desktop pinned steps settle on the final selection and reverse", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await page.locator(".concept-process").evaluate((element) => window.scrollTo(0, element.getBoundingClientRect().top + scrollY));
  const first = page.getByRole("button", { name: /Step 1/ });
  const second = page.getByRole("button", { name: /Step 2/ });
  const third = page.getByRole("button", { name: /Step 3/ });
  await third.click();
  await expect(page.locator("#concept-step-2")).toBeFocused();
  await expect(third).toHaveAttribute("aria-current", "step");
  await first.click();
  await third.click();
  await second.click();
  await expect(page.locator("#concept-step-1")).toBeFocused();
  await expect(second).toHaveAttribute("aria-current", "step");
  await expect(page.locator("#concept-step-1")).toBeInViewport();
  await first.click();
  await page.waitForTimeout(100);
  await page.mouse.wheel(0, -600);
  await page.waitForTimeout(800);
  await expect(page.locator("#concept-step-0")).not.toBeFocused();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(page.locator(".pin-spacer")).toHaveCount(0);
  await expect(page.locator(".concept-process-track > li")).toHaveCount(3);
});

test("keyboard and reduced motion preserve the sample and the original landing", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const sample = page.getByRole("link", { name: "Try a sample", exact: true });
  await sample.focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("#concept-sample-heading")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.locator(".concept-source summary")).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator(".concept-source blockquote")).toBeInViewport();
  await page.goto("/archive/film");
  await expect(page).toHaveURL("/");
  await expect(page.locator("#concept-opening")).toBeVisible();
});

test("desktop atmosphere follows the pointer and settles when reduced motion is enabled", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  const landscape = page.locator(".concept-hero .folio-pan");
  await expect(landscape).toBeVisible();
  await page.mouse.move(1200, 450);
  await expect.poll(() => landscape.evaluate(el => new DOMMatrix(getComputedStyle(el).transform).m41)).toBeGreaterThan(3);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect.poll(() => landscape.evaluate(el => getComputedStyle(el).transform)).toBe("none");
  await page.mouse.move(200, 250);
  await expect(landscape).toHaveCSS("transform", "none");
});

test("field chapters respond to changes and the archive opens after the pinned steps", async ({ page }) => {
  await page.setViewportSize({width: 1440, height: 850});
  await page.goto("/");
  await expect(page.locator(".concept-overview + .field-deck + .concept-sample")).toHaveCount(1);
  await page.getByRole("button", {name:"Latency", exact:true}).click();
  await expect(page.getByText("How long did each user wait?")).toBeVisible();
  await page.getByRole("button", {name:"Astronomy", exact:true}).click();
  await expect(page.locator(".deck-copy .field-answer")).toContainText("lunar eclipse");
  const archive = page.locator(".concept-invitation");
  const opacity = () => archive.locator("a").evaluate(a => Number(getComputedStyle(a).opacity));
  await archive.evaluate(el => el.scrollIntoView({block:"start"}));
  await expect.poll(opacity).toBeGreaterThan(.95);
  await page.locator(".field-deck").evaluate(el => el.scrollIntoView({block:"start"}));
  await expect.poll(opacity).toBeLessThan(.1);
  await page.emulateMedia({reducedMotion:"reduce"});
  await expect.poll(opacity).toBe(1);
  await page.getByRole("link", {name:"Open draft"}).click();
  await expect.poll(() => page.evaluate(() => sessionStorage.getItem("evidenceledger:prepared-question"))).toContain("lunar eclipse");
});

test("rapid topic changes settle the matching illustration and respect motion changes", async ({page}) => {
  await page.goto("/");
  const topics = page.getByRole("group", {name:"Question topic"});
  await topics.scrollIntoViewIfNeeded();
  for (const name of ["Plants", "Astronomy", "Oceans", "Plants"]) {
    await topics.getByRole("button", {name}).click();
  }
  const flower = page.locator(".specimen-leaf").nth(1);
  await expect(flower).toHaveCSS("z-index","3");
  await expect(page.locator(".deck-copy .field-answer")).toContainText("rainfall");
  await page.emulateMedia({reducedMotion:"reduce"});
  await topics.getByRole("button", {name:"Astronomy"}).click();
  await expect(page.locator(".specimen-leaf").last()).toHaveCSS("z-index","3");
});
