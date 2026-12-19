import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const SAMPLE_USER = {
  id: "usr-e2e-1",
  email: "e2e@evidenceledger.org",
  username: "e2e_researcher",
  first_name: "Elena",
  last_name: "Vance",
  full_name: "Elena Vance",
  role: "researcher",
  is_active: true,
  email_verified: true,
  totp_enabled: false,
  needs_username_onboarding: false,
  google_linked: false,
  created_at: "2026-01-01T00:00:00Z",
};

const SAMPLE_RECORD_A = {
  _id: "rec-e2e-1",
  paper_id: "pap-e2e-1",
  extraction_run_id: "ing-e2e-1",
  claim: {
    verbatim_quote: "FP8 quantized decoding reduces median TPOT to 11.4 ms/token on H100.",
    chunk_id: "chk-e2e-1",
    char_span: [0, 68],
    claim_category: "latency",
  },
  measurement: {
    metric_name: "TPOT_p50",
    numeric_value: 11.4,
    unit: "ms/token",
    aggregation: "p50",
    speedup_multiplier: 1.9,
    baseline_description: "BF16 autoregressive baseline",
  },
  conditions: {
    model_name: "Llama-3-8B",
    precision: "FP8",
    hardware_sku: "H100-80GB",
    isl: 512,
    osl: 128,
    batch_policy: "continuous",
  },
  source_evidence: {
    artifact_id: "art-e2e-1",
    chunk_id: "chk-e2e-1",
    page_number: 5,
    location_label: "Table 1",
    cell_id: "r0c1",
    raw_cell_text: "11.4",
  },
  review_history: {
    status: "schema_checked",
    disclosed_fields: ["model_name", "precision", "hardware_sku"],
    missing_fields: [],
    grounding_checks: { value_found_in_source: true, quote_found_in_source: true },
    completeness_flags: [],
    extraction_run_id: "ing-e2e-1",
    updated_at: "2026-01-02T00:00:00Z",
  },
};

const SAMPLE_RECORD_B = {
  ...SAMPLE_RECORD_A,
  _id: "rec-e2e-2",
  measurement: {
    metric_name: "throughput_per_gpu",
    numeric_value: 1850,
    unit: "tok/s",
    aggregation: "mean",
  },
  conditions: {
    ...SAMPLE_RECORD_A.conditions,
    hardware_sku: "A100-80GB",
  },
};

async function installApiMocks(page: Page, opts: { signedIn: boolean }) {
  let authed = opts.signedIn;

  await page.route("**/api/v1/**", async (route) => {
    const req = route.request();
    const url = req.url();
    const method = req.method();

    if (url.includes("/auth/capabilities")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          google_oauth_enabled: true,
          smtp_configured: true,
          smtp_from_email: "balledasivavaraprasad@gmail.com",
        }),
      });
    }

    if (url.includes("/auth/register") && method === "POST") {
      return route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          id: SAMPLE_USER.id,
          email: SAMPLE_USER.email,
          username: SAMPLE_USER.username,
          email_verified: false,
          next_step: "verify_email",
          message: "Verification email sent.",
          email_delivery_status: "dev_fallback",
          debug_verification_token: "e2e-verify-tok-1234567890abcd",
        }),
      });
    }

    if (url.includes("/auth/verify-email") && method === "POST") {
      authed = true;
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(SAMPLE_USER),
      });
    }

    if (url.includes("/auth/me")) {
      if (!authed) {
        return route.fulfill({
          status: 401,
          contentType: "application/json",
          body: JSON.stringify({ detail: "Not authenticated" }),
        });
      }
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(SAMPLE_USER),
      });
    }

    if (url.includes("/auth/refresh")) {
      return route.fulfill({
        status: 401,
        contentType: "application/json",
        body: JSON.stringify({ detail: "No refresh session" }),
      });
    }

    if (url.includes("/auth/check-username")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ available: true, normalized: "e2e_researcher" }),
      });
    }

    if (url.includes("/auth/login") && method === "POST") {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          token_type: "bearer",
          expires_in_seconds: 0,
          mfa_required: true,
          challenge_token: "e2e-mfa-challenge-token-1234567890",
        }),
      });
    }

    if (url.includes("/auth/mfa/challenge") && method === "POST") {
      authed = true;
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          token_type: "bearer",
          expires_in_seconds: 900,
          mfa_required: false,
          user: SAMPLE_USER,
        }),
      });
    }

    if (url.endsWith("/api/v1/projects")) {
      return route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    }

    if (url.endsWith("/api/v1/watchlists")) {
      return route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    }

    if (url.includes("/research/runs") && method === "POST") {
      return route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          _id: "run-e2e-1",
          owner_user_id: SAMPLE_USER.id,
          question: "Speculative decoding latency on H100",
          pico: {
            population: { value: "Llama-3-8B", source: "ai_extracted" },
            intervention: { value: "Speculative decoding", source: "ai_extracted" },
            comparison: { value: "BF16", source: "user" },
            outcome: { value: "TPOT p50", source: "ai_extracted" },
          },
          status: "completed",
          stages: [
            {
              seq: 1,
              step_key: "preparing_synthesis",
              label: "Synthesis complete",
              status: "completed",
              detail: "Grounded 1 experimental claim.",
              timestamp: "2026-01-01T00:00:00Z",
            },
          ],
          paper_ids: ["pap-e2e-1"],
          evidence_record_ids: ["rec-e2e-1"],
          synthesis: {
            supporting_findings: ["FP8 median TPOT reaches 11.4 ms/token on H100-80GB."],
            contradictory_findings: [],
            limitations: ["Illustrative test harness dataset."],
            citations: [
              {
                paper_id: "pap-e2e-1",
                paper_title: "Inference Scaling Notes",
                evidence_record_id: "rec-e2e-1",
                location_label: "Table 1 (p. 5)",
                verification_status: "schema_checked",
              },
            ],
            insufficient_evidence: false,
            summary_note: "Grounded synthesis complete.",
          },
          created_at: "2026-01-01T00:00:00Z",
          updated_at: "2026-01-01T00:00:00Z",
        }),
      });
    }

    if (url.endsWith("/api/v1/research/runs/run-e2e-1")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          _id: "run-e2e-1",
          owner_user_id: SAMPLE_USER.id,
          question: "Speculative decoding latency on H100",
          pico: {
            population: { value: "Llama-3-8B", source: "ai_extracted" },
            intervention: { value: "Speculative decoding", source: "ai_extracted" },
            comparison: { value: "BF16", source: "user" },
            outcome: { value: "TPOT p50", source: "ai_extracted" },
          },
          status: "completed",
          stages: [
            {
              seq: 1,
              step_key: "preparing_synthesis",
              label: "Synthesis complete",
              status: "completed",
              detail: "Grounded 1 experimental claim.",
              timestamp: "2026-01-01T00:00:00Z",
            },
          ],
          paper_ids: ["pap-e2e-1"],
          evidence_record_ids: ["rec-e2e-1"],
          synthesis: {
            supporting_findings: ["FP8 median TPOT reaches 11.4 ms/token on H100-80GB."],
            contradictory_findings: [],
            limitations: ["Illustrative test harness dataset."],
            citations: [
              {
                paper_id: "pap-e2e-1",
                paper_title: "Inference Scaling Notes",
                evidence_record_id: "rec-e2e-1",
                location_label: "Table 1 (p. 5)",
                verification_status: "schema_checked",
              },
            ],
            insufficient_evidence: false,
            summary_note: "Grounded synthesis complete.",
          },
          created_at: "2026-01-01T00:00:00Z",
          updated_at: "2026-01-01T00:00:00Z",
        }),
      });
    }

    if (url.endsWith("/api/v1/research/runs")) {
      return route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    }

    if (url.includes("/api/v1/search/evidence")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          total: 2,
          limit: 50,
          offset: 0,
          items: [SAMPLE_RECORD_A, SAMPLE_RECORD_B],
        }),
      });
    }

    if (url.endsWith("/api/v1/compare/pareto")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          x_metric: "TPOT_p50",
          y_metric: "throughput_per_gpu",
          reference_conditions: SAMPLE_RECORD_A.conditions,
          compatible_points: [
            {
              label: "Llama-3 FP8 H100",
              x_record_id: "rec-e2e-1",
              y_record_id: "rec-e2e-1",
              x_value: 11.4,
              y_value: 2450,
              conditions: SAMPLE_RECORD_A.conditions,
              compatible: true,
              on_frontier: true,
              mismatch_reasons: [],
              undisclosed_warnings: [],
            },
          ],
          excluded_points: [
            {
              label: "Baseline A100",
              x_record_id: "rec-e2e-2",
              y_record_id: "rec-e2e-2",
              x_value: 18.2,
              y_value: 1850,
              conditions: SAMPLE_RECORD_B.conditions,
              compatible: false,
              on_frontier: false,
              mismatch_reasons: ["Hardware SKU differs: A100-80GB vs H100-80GB"],
              undisclosed_warnings: [],
            },
          ],
        }),
      });
    }

    return route.fulfill({
      status: 404,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Mock endpoint not implemented" }),
    });
  });
}

async function assertZeroCriticalA11y(page: Page) {
  await page
    .waitForFunction(
      () =>
        Array.from(document.querySelectorAll<HTMLElement>("[data-motion]")).every(
          (el) => Number.parseFloat(getComputedStyle(el).opacity || "1") >= 0.99,
        ),
      undefined,
      { timeout: 5000 },
    )
    .catch(() => undefined);
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  const severe = results.violations.filter(
    (v) => v.impact === "critical" || v.impact === "serious",
  );
  expect(severe).toEqual([]);
}

test.describe("EvidenceLedger Landing, Auth & Research Workspace E2E", () => {
  test("preserves landing page on desktop, tablet, and mobile with clean accessibility and auth links", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await installApiMocks(page, { signedIn: false });

    for (const vp of [
      { width: 1440, height: 900 },
      { width: 834, height: 1194 },
      { width: 375, height: 812 },
    ]) {
      await page.setViewportSize(vp);
      await page.goto("/archive/film");
      await expect(page.getByRole("banner")).toBeVisible();
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth + 2,
      );
      expect(overflow).toBe(false);
    }

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/archive/film");
    await assertZeroCriticalA11y(page);
    expect(errors).toEqual([]);
  });

  test("gates protected /app route, signs in with 2FA challenge, and loads research workspace cleanly", async ({
    page,
  }) => {
    await installApiMocks(page, { signedIn: false });

    await page.goto("/app");
    await expect(page.getByRole("heading", { name: /Sign in to EvidenceLedger/i })).toBeVisible();
    await assertZeroCriticalA11y(page);

    await page.getByLabel(/Email address or @username/i).fill("e2e_researcher");
    await page.getByLabel(/^Password/i).fill("StrongResearch!2026");
    await page.getByRole("button", { name: /^Sign In$/i }).click();

    await expect(page.getByRole("heading", { name: /Enter two-factor code/i })).toBeVisible();
    await page.getByLabel(/6-digit authenticator code/i).fill("123456");
    await page.getByRole("button", { name: /Verify & Enter Workspace/i }).click();

    await expect(page.getByRole("heading", { name: /Research workspace/i })).toBeVisible();
    await assertZeroCriticalA11y(page);
  });

  test("executes research synthesis and condition-gated Pareto comparison cleanly", async ({
    page,
  }) => {
    await installApiMocks(page, { signedIn: true });

    await page.goto("/app");
    await page
      .getByLabel(/Research question/i)
      .fill("Speculative decoding latency on H100");
    await page.getByRole("button", { name: /Run Synthesis/i }).click();

    await expect(page.getByText(/FP8 median TPOT reaches 11.4 ms\/token/i)).toBeVisible();

    await page.goto("/app/evidence");
    const compareBtn = page.getByRole("button", { name: /Compute Condition Frontier/i });
    await expect(compareBtn).toBeEnabled();
    await compareBtn.click();

    await expect(page.getByText(/Condition-Checked Frontier/i)).toBeVisible();
    await page.getByRole("button", { name: "Baseline A100" }).click();
    await expect(page.getByText(/Hardware SKU differs: A100-80GB vs H100-80GB/i)).toBeVisible();
    await assertZeroCriticalA11y(page);
  });

  test("scrolls cinematic film canvas smoothly and signs up -> verifies -> enters workspace", async ({
    page,
  }) => {
    await installApiMocks(page, { signedIn: false });
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/archive/film");

    const canvas = page.locator("#cinematic-film canvas");
    await expect(canvas).toBeVisible();

    await page.evaluate(() => window.scrollTo({ top: 1400, behavior: "instant" }));
    await page.waitForFunction(() => {
      const val = getComputedStyle(document.documentElement).getPropertyValue("--el-film-progress");
      return Number.parseFloat(val || "0") > 0.05;
    });

    await page.goto("/auth/sign-up");
    await page.getByLabel(/First name/i).fill("Elena");
    await page.getByLabel(/Last name/i).fill("Vance");
    await page.getByLabel(/Email address/i).fill(SAMPLE_USER.email);
    await page.getByLabel(/Unique handle/i).fill(SAMPLE_USER.username);
    await page.getByLabel(/^Password/i).fill("ResearchPass2026");
    await page.getByLabel(/^Re-enter password/i).fill("ResearchPass2026");
    await page.getByRole("button", { name: /Create Account & Continue/i }).click();

    await expect(page.getByRole("heading", { name: /Verify your email address/i })).toBeVisible();
    await page.getByRole("button", { name: /Verify Email Address/i }).click();
    await expect(page.getByRole("heading", { name: /Email identity confirmed/i })).toBeVisible();
    await page.getByRole("button", { name: /Enter Research Workspace/i }).click();
    await expect(page.getByRole("heading", { name: /Research workspace/i })).toBeVisible();
  });
});

test("command palette contains focus and composing Enter does not submit research", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  await page.goto("/app");
  await page.getByRole("button", { name: /Open command palette/ }).click();
  const palette = page.getByRole("dialog", { name: "Workspace command palette" });
  await expect(palette).toBeVisible();
  await assertZeroCriticalA11y(page);
  for (let i = 0; i < 16; i++) await page.keyboard.press("Tab");
  expect(await palette.evaluate(el => el.contains(document.activeElement))).toBe(true);
  await page.keyboard.press("Escape");
  await expect(palette).not.toBeVisible();
  const question = page.getByLabel("Research question", { exact: true });
  await question.fill("A composing research question");
  await question.dispatchEvent("keydown", { key: "Enter", isComposing: true });
  await expect(page).toHaveURL(/\/app$/);
});

test("reverses disclosure motion and settles a shared selection indicator under rapid input", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  await page.goto("/app");
  const group = page.getByRole("group", { name: "Research execution profile" });
  await group.getByRole("button", { name: "Deep Research", exact: true }).click();
  await group.getByRole("button", { name: "Quick Research", exact: true }).click();
  await group.getByRole("button", { name: "Deep Research", exact: true }).click();
  await expect(group.getByRole("button", { name: "Deep Research", exact: true })).toHaveAttribute("aria-pressed", "true");
  await expect.poll(async () => group.evaluate(element => {
    const selected = element.querySelector('[aria-pressed="true"]')!.getBoundingClientRect();
    const indicator = element.querySelector(".selection-indicator")!.getBoundingClientRect();
    return Math.abs(selected.left - indicator.left) + Math.abs(selected.width - indicator.width);
  })).toBeLessThan(2);
  const disclosure = page.locator(".studio-examples");
  await disclosure.locator("summary").evaluate(summary => {
    for (let i = 0; i < 8; i++) (summary as HTMLElement).click();
  });
  await expect.poll(() => disclosure.evaluate(element => element.hasAttribute("open"))).toBe(false);
  await expect.poll(() => disclosure.evaluate(element => (element as HTMLElement).style.height)).toBe("");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await disclosure.locator("summary").click();
  await expect(disclosure).toHaveAttribute("open", "");
});

test.describe("Living Folio handoffs", () => {
  for (const width of [390, 856, 1440]) {
    test(`keeps index orientation and one-tap evidence at ${width}px`, async ({ page }) => {
      await installApiMocks(page, { signedIn: false });
      await page.setViewportSize({ width, height: 888 });
      await page.goto("/archive/film");
      const menu = page.getByRole("button", { name: "Open full chapter index" });
      await menu.click();
      const close = page.getByRole("button", { name: "Close chapter menu" });
      await expect(close).toBeFocused();
      const index = page.getByRole("navigation", { name: "Chapter index", exact: true });
      await expect(index.getByRole("link").first()).toBeInViewport();
      await index.evaluate((el) => { el.scrollTop = el.scrollHeight; });
      await expect(close).toBeInViewport();
      await page.keyboard.press("Escape");
      await expect(menu).toBeFocused();
      await menu.click();
      await expect(index.getByRole("link").first()).toBeInViewport();
      await index.getByRole("link", { name: /Source inspection/ }).click();
      const heading = page.locator("#proof-specimen-heading");
      await expect(heading).toBeFocused();
      const citation = page.getByRole("button", { name: /Kwon et al/ });
      await expect(citation).toHaveAttribute("aria-expanded", "false");
      const before = await citation.boundingBox();
      await citation.click();
      await expect(citation).toHaveAttribute("aria-expanded", "true");
      const passage = page.getByRole("region", { name: "Supporting source" });
      await expect(passage.getByRole("blockquote")).toBeInViewport();
      const after = await citation.boundingBox();
      expect(Math.abs((before?.y ?? 0) - (after?.y ?? 0))).toBeLessThan(2);
      await citation.click({ clickCount: 3, delay: 60 });
      await expect(citation).toHaveAttribute("aria-expanded", "false");
      await expect(passage).not.toBeVisible();
      await page.getByRole("banner").getByRole("link", { name: "EvidenceLedger", exact: true }).click();
      await expect(page.locator("#cinema-hero-heading")).toBeFocused();
      expect(await page.evaluate(() => scrollY)).toBeLessThan(2);
      await assertZeroCriticalA11y(page);
    });
  }

  test("supports keyboard sample navigation and reduced motion without frame downloads", async ({ page }) => {
    await installApiMocks(page, { signedIn: false });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    const frames: string[] = [];
    page.on("request", (request) => { if (request.url().includes("/frames/")) frames.push(request.url()); });
    await page.goto("/archive/film");
    const sample = page.getByRole("button", { name: "Try a sample", exact: true });
    await sample.focus();
    await page.keyboard.press("Enter");
    await expect(page.locator("#proof-specimen-heading")).toBeFocused();
    await page.keyboard.press("Tab");
    const citation = page.getByRole("button", { name: /Kwon et al/ });
    await expect(citation).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("region", { name: "Supporting source" }).getByRole("blockquote")).toBeInViewport();
    await page.getByRole("button", { name: "Open full chapter index" }).click();
    await page.getByRole("navigation", { name: "Chapter index", exact: true }).getByRole("link", { name: /Source inspection/ }).click();
    await expect(page.locator("#proof-specimen-heading")).toBeFocused();
    expect(frames).toEqual([]);
    await assertZeroCriticalA11y(page);
  });
});

test("film decode work settles after forward and reverse scrubbing", async ({ page }) => {
  await installApiMocks(page, { signedIn: false });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript(() => {
    const original = window.createImageBitmap.bind(window);
    Object.assign(window, { filmDecodes: 0 });
    window.createImageBitmap = ((...args: Parameters<typeof createImageBitmap>) => {
      const counters = window as typeof window & { filmDecodes: number };
      counters.filmDecodes += 1;
      return original(...args);
    }) as typeof createImageBitmap;
  });
  await page.goto("/archive/film");
  for (const y of [1300, 3100, 1600]) {
    await page.evaluate((top) => window.scrollTo(0, top), y);
    await page.waitForTimeout(600);
  }
  await page.waitForTimeout(1800);
  const before = await page.evaluate(() => (window as typeof window & { filmDecodes: number }).filmDecodes);
  expect(before).toBeGreaterThan(0);
  await page.waitForTimeout(700);
  const after = await page.evaluate(() => (window as typeof window & { filmDecodes: number }).filmDecodes);
  expect(after - before).toBe(0);
});

test("chapter jumps settle on the final choice and yield to wheel input", async ({ page }) => {
  await installApiMocks(page, { signedIn: false });
  await page.setViewportSize({ width: 1440, height: 888 });
  await page.goto("/archive/film");
  const chapters = page.getByRole("navigation", { name: "Cinematic chapters" });
  await chapters.getByRole("button", { name: /03/ }).click();
  await chapters.getByRole("button", { name: /05/ }).click();
  await chapters.getByRole("button", { name: /03/ }).click();
  await expect(page.locator("#film-heading-chapter-conditions")).toBeFocused();
  await chapters.getByRole("button", { name: /05/ }).click();
  await page.waitForTimeout(150);
  await page.mouse.wheel(0, -700);
  await page.waitForTimeout(1100);
  await expect(page.locator("#film-heading-chapter-resolution")).not.toBeFocused();
});

test("missing film media keeps a readable opening and bounds retries", async ({ page }) => {
  await installApiMocks(page, { signedIn: false });
  let requests = 0;
  await page.route("**/frames/**", async (route) => { requests += 1; await route.fulfill({ status: 404, body: "" }); });
  await page.goto("/archive/film");
  await expect(page.getByRole("button", { name: "Try a sample", exact: true })).toBeVisible();
  await page.waitForTimeout(3000);
  const before = requests;
  await page.waitForTimeout(400);
  expect(requests - before).toBeLessThan(4);
  await page.getByRole("button", { name: "Try a sample", exact: true }).click();
  await expect(page.locator("#proof-specimen-heading")).toBeFocused();
});

test("mobile workspace navigation reverses cleanly and exposes touch command search", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/app");
  const menu = page.getByRole("button", { name: "Open workspace menu" });
  for (let i = 0; i < 3; i++) {
    await menu.click();
    await expect(page.getByRole("button", { name: "Close workspace navigation" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(menu).toBeFocused();
  }
  await page.getByRole("button", { name: "Open command palette (Cmd+K)" }).click();
  await expect(page.getByPlaceholder("Search commands…")).toBeFocused();
  await page.keyboard.press("Escape");
  await assertZeroCriticalA11y(page);
});

test("authentication maintains separate readable columns and narrow header wrapping", async ({ page }) => {
  await installApiMocks(page, { signedIn: false });
  for (const width of [320, 390, 856, 1024, 1440]) {
    await page.setViewportSize({ width, height: 888 });
    await page.goto("/auth/sign-in");
    await expect(page.getByRole("heading", { name: /Sign in to EvidenceLedger/i })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 2)).toBe(false);
    const title = await page.locator("#auth-main > aside").boundingBox();
    const form = await page.locator("#auth-main > section").boundingBox();
    if (width >= 1024) expect((title?.x ?? 0) + (title?.width ?? 0)).toBeLessThan(form?.x ?? 0);
    else expect((title?.y ?? 0) + (title?.height ?? 0)).toBeLessThan(form?.y ?? 0);
  }
});

test("research guide carries a private draft into the workspace without executing it", async ({ page }) => {
  await installApiMocks(page, { signedIn: false });
  const executions: string[] = [];
  page.on("request", (request) => { if (request.method() === "POST" && request.url().includes("/research/runs")) executions.push(request.url()); });
  await page.goto("/research-guide");
  await page.getByLabel("Your question").fill("How does batching change throughput under a matched workload?");
  await page.getByLabel(/^Model/).fill("LLaMA-13B");
  await page.getByLabel(/^Hardware/).fill("A100");
  const prepared = await page.getByLabel("Prepared question").inputValue();
  await page.getByRole("link", { name: "Continue in workspace" }).click();
  await expect(page.getByRole("heading", { name: /Sign in to EvidenceLedger/i })).toBeVisible();
  await page.getByLabel(/Email address or @username/i).fill("e2e_researcher");
  await page.getByLabel(/^Password/i).fill("StrongResearch!2026");
  await page.getByRole("button", { name: /^Sign In$/i }).click();
  await page.getByLabel(/6-digit authenticator code/i).fill("123456");
  await page.getByRole("button", { name: /Verify & Enter Workspace/i }).click();
  await expect(page).toHaveURL("/app?draft=prepared");
  await expect(page.getByLabel("Research question", { exact: true })).toHaveValue(prepared);
  expect(page.url()).not.toContain("batching");
  expect(await page.evaluate(() => sessionStorage.getItem("evidenceledger:prepared-question"))).toBeNull();
  expect(executions).toEqual([]);
  await assertZeroCriticalA11y(page);
});

test("methodology signal explanations settle under rapid input and remain accessible", async ({ page }) => {
  await installApiMocks(page, { signedIn: false });
  for (const width of [390, 856, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/methodology");
    await page.getByRole("button", { name: "Curator review", exact: true }).click();
    await page.getByRole("button", { name: "Schema check", exact: true }).click();
    await page.getByRole("button", { name: "Excerpt match", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Find the words. Then read around them." })).toBeVisible();
    await expect(page.getByRole("button", { name: "Excerpt match", exact: true })).toHaveAttribute("aria-pressed", "true");
    expect(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 2)).toBe(false);
    await page.emulateMedia({ reducedMotion: "reduce" });
    await assertZeroCriticalA11y(page);
  }
});

test("workspace navigation marker follows routes and preserves reduced-motion behavior", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/app");
  const navigation = page.getByRole("navigation", { name: "Primary research navigation" }).filter({ visible: true });
  const marker = navigation.locator(".workspace-nav-marker");
  for (const label of ["Projects", "Research History", "Dashboard"]) {
    await navigation.getByRole("link", { name: label, exact: true }).click();
    await expect(navigation.getByRole("link", { name: label, exact: true })).toHaveAttribute("aria-current", "page");
  }
  await expect.poll(async () => {
    const active = await navigation.locator('a[aria-current="page"]').boundingBox();
    const surface = await marker.boundingBox();
    return Math.abs((active?.y ?? 0) - (surface?.y ?? 0));
  }).toBeLessThan(2);
  await expect(page.locator('.workspace-navigation .ledger-brand-mark').first()).toBeVisible();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await navigation.getByRole("link", { name: "Projects", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await assertZeroCriticalA11y(page);
});

test("PICO disclosure reverses without losing edits and submits the explicit structure", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  await page.goto("/app");
  const summary = page.locator(".workspace-pico > summary");
  const details = page.locator(".workspace-pico");
  await summary.click();
  await page.locator("#pico-intervention").fill("KV-cache paging");
  await summary.click();
  await summary.click();
  await expect(details).toHaveAttribute("open", "");
  await expect(page.locator("#pico-intervention")).toHaveValue("KV-cache paging");
  await page.getByLabel(/Research question/i).fill("How does KV-cache paging affect throughput?");
  const request = page.waitForRequest(request => request.method() === "POST" && request.url().includes("/research/runs"));
  await page.getByRole("button", { name: /Run Synthesis/i }).click();
  expect((await request).postDataJSON().pico.intervention).toEqual({ value: "KV-cache paging", source: "user" });
});
