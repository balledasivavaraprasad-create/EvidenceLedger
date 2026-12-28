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
      authed = true;
      return route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          id: SAMPLE_USER.id,
          email: SAMPLE_USER.email,
          username: SAMPLE_USER.username,
          email_verified: false,
          user: { ...SAMPLE_USER, email_verified: false },
        }),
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

    if (url.endsWith("/api/v1/research/runs/run-e2e-1/view")) {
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

    if (url.endsWith("/api/v1/research/run-summaries")) {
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
      await page.goto("/");
      await expect(page.getByRole("banner")).toBeVisible();
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth + 2,
      );
      expect(overflow).toBe(false);
    }

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/");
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

  test("opens the workspace directly after signup", async ({
    page,
  }) => {
    await installApiMocks(page, { signedIn: false });
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/");

    await expect(page.locator("#concept-opening")).toBeVisible();

    await page.goto("/auth/sign-up");
    await page.getByLabel(/First name/i).fill("Elena");
    await page.getByLabel(/Last name/i).fill("Vance");
    await page.getByLabel(/Email address/i).fill(SAMPLE_USER.email);
    await page.getByLabel(/Unique handle/i).fill(SAMPLE_USER.username);
    await page.getByLabel(/^Password/i).fill("ResearchPass2026");
    await page.getByLabel(/^Re-enter password/i).fill("ResearchPass2026");
    await page.getByRole("button", { name: /Create Account & Continue/i }).click();

    await expect(page.getByRole("heading", { name: /Research workspace/i })).toBeVisible();
  });
});

test("command palette contains focus and composing Enter does not submit research", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  await page.goto("/app");
  await page.getByRole("button", { name: /Search workspace/ }).click();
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
  await page.getByRole("button", { name: "Search workspace (Cmd+K)" }).click();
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

test("workspace navigation remains usable while a view downloads and the last route wins", async ({ page }) => {
  // Explicitly exercise a cold route when speculative downloads are unavailable.
  await page.addInitScript(() => Object.defineProperty(navigator, "connection", { configurable: true, value: { saveData: true } }));
  await installApiMocks(page, { signedIn: true });
  await page.goto("/app");
  await expect(page.getByRole("heading", { name: "Research workspace." })).toBeVisible();
  await page.route("**/assets/ProjectsPage-*.js", async route => { await new Promise(resolve => setTimeout(resolve, 1400)); await route.continue().catch(() => undefined); });
  const navigation = page.getByRole("navigation", { name: "Primary research navigation" });
  await navigation.getByRole("link", { name: "Projects", exact: true }).click();
  await expect(page.getByRole("status", { name: "" }).filter({ hasText: "Opening view…" })).toBeVisible();
  await expect(navigation).toBeVisible();
  await navigation.getByRole("link", { name: "Research History", exact: true }).click();
  await expect(page).toHaveURL(/\/app\/history$/);
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  await page.waitForTimeout(1500);
  await expect(page).toHaveURL(/\/app\/history$/);
  await expect(navigation.getByRole("link", { name: "Research History", exact: true })).toHaveAttribute("aria-current", "page");
});

test("a failed route download offers recovery without blocking workspace navigation", async ({ page }) => {
  // Explicitly exercise a cold route when speculative downloads are unavailable.
  await page.addInitScript(() => Object.defineProperty(navigator, "connection", { configurable: true, value: { saveData: true } }));
  await installApiMocks(page, { signedIn: true });
  await page.goto("/app");
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  await page.route("**/assets/ProjectsPage-*.js", route => route.abort("failed"));
  const navigation = page.getByRole("navigation", { name: "Primary research navigation" });
  await navigation.getByRole("link", { name: "Projects", exact: true }).click();
  await expect(page.getByRole("heading", { name: "This view couldn’t load." })).toBeVisible();
  await expect(page.getByRole("button", { name: "Reload view" })).toBeEnabled();
  await navigation.getByRole("link", { name: "Research History", exact: true }).click();
  await expect(page).toHaveURL(/\/app\/history$/);
  await expect(page.locator("#workspace-main h1")).toBeVisible();
});

test("hero sign-in prefetches on focus and opens without waiting for the session API", async ({ page }) => {
  await installApiMocks(page, { signedIn: false });
  await page.route("**/api/v1/auth/me", async route => { await new Promise(resolve => setTimeout(resolve, 3000)); await route.fulfill({status:401,json:{detail:"Not authenticated"}}).catch(() => undefined); });
  const chunk = page.waitForResponse(response => /SignInPage-.*\.js/.test(response.url()));
  await page.goto("/");
  const signIn = page.locator(".concept-secondary-cta");
  await expect(signIn).toBeInViewport();
  await signIn.focus();
  await chunk;
  await signIn.click();
  await expect(page.getByRole("heading", {name:"Sign in to EvidenceLedger."})).toBeVisible({timeout:1500});
  await expect(page.getByLabel(/Email address or @username/)).toBeEditable();
});

test("registration prefetches from sign-in and opens while the session API is delayed", async ({ page }) => {
  await installApiMocks(page, { signedIn: false });
  await page.route("**/api/v1/auth/me", async route => { await new Promise(resolve => setTimeout(resolve, 3000)); await route.fulfill({ status: 401, json: { detail: "Not authenticated" } }).catch(() => undefined); });
  const chunk = page.waitForResponse(response => /SignUpPage-.*\.js/.test(response.url()));
  await page.goto("/auth/sign-in");
  const registration = page.getByRole("link", { name: "Create a researcher account" });
  await registration.focus();
  await chunk;
  await registration.click();
  await expect(page.getByRole("heading", { name: "Create your ledger account." })).toBeVisible({ timeout: 1500 });
  await expect(page.getByLabel(/First name/)).toBeEditable();
});

test("workspace intent loads route code and data before navigation without duplicate requests", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  let projectRequests = 0;
  await page.route("**/api/v1/projects", async route => {
    projectRequests++;
    await new Promise(resolve => setTimeout(resolve, 300));
    await route.fulfill({ status: 200, json: [] });
  });
  const chunk = page.waitForResponse(response => /ProjectsPage-.*\.js/.test(response.url()), { timeout: 3000 });
  await page.goto("/app/profile");
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  const projects = page.getByRole("navigation", { name: "Primary research navigation" }).getByRole("link", { name: "Projects", exact: true });
  const data = page.waitForResponse(response => response.url().endsWith("/api/v1/projects"), { timeout: 3000 });
  await projects.focus();
  await Promise.all([chunk, data]);
  const start = Date.now();
  await projects.click();
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  await expect(page.getByRole("button", { name: /Create Project/i })).toBeEnabled();
  const elapsed = Date.now() - start;
  console.log(`Prefetched projects click-to-ready: ${elapsed}ms`);
  expect(projectRequests).toBe(1);
  await page.goBack();
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  await projects.click();
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  expect(projectRequests).toBe(1);
});

test("measures cold and warm workspace navigation", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  await page.route("**/assets/ProjectsPage-*.js", async route => { await new Promise(resolve => setTimeout(resolve, 250)); await route.continue(); });
  await page.route("**/api/v1/projects", async route => { await new Promise(resolve => setTimeout(resolve, 300)); await route.fulfill({ status: 200, json: [] }); });
  await page.goto("/app/profile");
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  const projects = page.getByRole("navigation", { name: "Primary research navigation" }).getByRole("link", { name: "Projects", exact: true });
  // Start the same intent window before each measured click.
  await projects.focus();
  await page.waitForTimeout(650);
  const markClick = () => page.evaluate(() => {
    document.addEventListener("click", () => performance.mark("route-click"), { once: true, capture: true });
  });
  const elapsed = () => page.evaluate(() => Math.round(performance.now() - performance.getEntriesByName("route-click").at(-1)!.startTime));
  await markClick();
  await projects.click();
  await expect(page.getByRole("heading", { name: "Create your first research project" })).toBeVisible();
  console.log(`Cold destination, 650ms keyboard intent (actual click-to-ready): ${await elapsed()}ms`);
  await page.goBack();
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  await markClick();
  await projects.click();
  await expect(page.getByRole("heading", { name: "Create your first research project" })).toBeVisible();
  console.log(`Warm destination (actual click-to-ready): ${await elapsed()}ms`);
});


test("data saver avoids speculative workspace requests while navigation still works", async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(navigator, "connection", { configurable: true, value: { saveData: true, effectiveType: "4g" } }));
  await installApiMocks(page, { signedIn: true });
  let requests = 0;
  page.on("request", request => { if (/ProjectsPage-.*\.js/.test(request.url()) || request.url().endsWith("/api/v1/projects")) requests++; });
  await page.goto("/app/profile");
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  const projects = page.getByRole("navigation", { name: "Primary research navigation" }).getByRole("link", { name: "Projects", exact: true });
  await projects.focus();
  await page.waitForTimeout(200);
  expect(requests).toBe(0);
  await projects.click();
  await expect(page.getByRole("heading", { name: "Create your first research project" })).toBeVisible();
  expect(requests).toBe(2);
});


test("primary routes prepare while idle without requesting their API data", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  let projectsApiRequests = 0;
  page.on("request", request => { if (request.url().endsWith("/api/v1/projects")) projectsApiRequests++; });
  const prepared = page.waitForResponse(response => /ProjectsPage-.*\.js/.test(response.url()));
  await page.goto("/app/profile");
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  await prepared;
  expect(projectsApiRequests).toBe(0);
  await page.getByRole("navigation", { name: "Primary research navigation" }).getByRole("link", { name: "Projects", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Create your first research project" })).toBeVisible();
  expect(projectsApiRequests).toBe(1);
});

test("new research opens from its accepted response without a second detail request", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  let reads = 0;
  page.on("request", request => { if (request.method() === "GET" && /\/research\/runs\/run-e2e-1/.test(request.url())) reads++; });
  await page.goto("/app");
  await page.getByRole("textbox", { name: "Research question", exact: true }).fill("How does speculative decoding affect throughput?");
  await page.getByRole("button", { name: "Run Synthesis", exact: true }).click();
  await expect(page).toHaveURL(/\/app\/research\/run-e2e-1$/);
  await expect(page.getByRole("heading", { name: "Speculative decoding latency on H100", exact: true })).toBeVisible();
  expect(reads).toBe(0);
});


test("prepared navigation reveals the destination before a slow API finishes", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  await page.route("**/api/v1/projects", async route => {
    await new Promise(resolve => setTimeout(resolve, 1500));
    await route.fulfill({ status: 200, json: [] });
  });
  const prepared = page.waitForResponse(response => /ProjectsPage-.*\.js/.test(response.url()));
  await page.goto("/app/profile");
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  await prepared;
  await page.evaluate(() => document.addEventListener("click", () => performance.mark("workspace-click"), { capture: true, once: true }));
  await page.getByRole("navigation", { name: "Primary research navigation" }).getByRole("link", { name: "Projects", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Research Projects", exact: true })).toBeVisible();
  await expect(page.locator("[data-skeleton]").first()).toBeVisible();
  const elapsed = await page.evaluate(() => Math.round(performance.now() - performance.getEntriesByName("workspace-click")[0].startTime));
  console.log(`First click destination heading with 1500ms API: ${elapsed}ms`);
  expect(elapsed).toBeLessThan(400);
  await expect(page.getByRole("heading", { name: "Create your first research project" })).toBeVisible();
});

test("workspace links reset reading position and focus the new view", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  await page.goto("/app");
  await expect(page.locator("#workspace-main h1")).toBeVisible();
  await page.evaluate(() => window.scrollTo(0, 500));
  await page.getByRole("navigation", { name: "Primary research navigation" }).getByRole("link", { name: "Research History", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Research & Literature Search History", exact: true })).toBeVisible();
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  await expect(page.locator("#workspace-main")).toBeFocused();
});

test("project list records open immediately without downloading the same project again", async ({ page }) => {
  await installApiMocks(page, { signedIn: true });
  const project = {
    _id: "project-cached", owner_user_id: SAMPLE_USER.id, title: "Cached research project",
    description: "Test fixture", research_question: "Does paging affect serving throughput?",
    pico: Object.fromEntries(["population", "intervention", "comparison", "outcome"].map(key => [key, { value: "", source: "uncertain" }])),
    paper_ids: [], evidence_record_ids: [], created_at: "2026-01-01T00:00:00Z", updated_at: "2026-01-01T00:00:00Z",
  };
  await page.route("**/api/v1/projects", route => route.fulfill({ status: 200, json: [project] }));
  let detailReads = 0;
  page.on("request", request => { if (request.url().endsWith("/api/v1/projects/project-cached")) detailReads++; });
  await page.goto("/app/projects");
  await page.getByRole("link", { name: "Cached research project", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Cached research project", exact: true })).toBeVisible();
  await expect(page.getByRole("textbox", { name: "Active Research Question", exact: true })).toHaveValue(project.research_question);
  expect(detailReads).toBe(0);
});

test.describe("Mobile Google sign-in", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });

  test("prepared Google login skips the extra request on tap", async ({ page }) => {
    await installApiMocks(page, { signedIn: false });
    await page.route("**/auth/capabilities?prepare_google=true", route => route.fulfill({
      json: { google_oauth_enabled: true, authorization_url: "/auth/oauth/callback?error=access_denied" },
    }));
    let starts = 0;
    page.on("request", request => { if (request.url().endsWith("/google/start")) starts++; });
    await page.goto("/auth/sign-in");
    await page.getByRole("button", { name: "Continue with Google" }).tap();
    await expect(page).toHaveURL(/callback.*access_denied/);
    expect(starts).toBe(0);
  });

  test("one tap starts one redirect and the callback owns session setup", async ({ page }) => {
    await installApiMocks(page, { signedIn: false });
    let starts = 0;
    let exchanges = 0;
    let probes = 0;
    await page.route("**/api/v1/auth/oauth/google/start", async route => {
      starts++;
      await route.fulfill({ json: { authorization_url: "/auth/oauth/callback?code=test&state=test" } });
    });
    await page.route("**/api/v1/auth/oauth/google/callback", async route => {
      exchanges++;
      await route.fulfill({ json: { status: "authenticated", user: SAMPLE_USER } });
    });
    await page.goto("/auth/sign-in");
    const button = page.getByRole("button", { name: "Continue with Google" });
    await expect(button).toBeVisible();
    page.on("request", request => {
      if (/auth\/(me|refresh)$/.test(request.url()) && page.url().includes("/oauth/callback")) probes++;
    });
    await button.tap();
    await expect(page).toHaveURL(/\/app$/);
    expect({ starts, exchanges, probes }).toEqual({ starts: 1, exchanges: 1, probes: 0 });
  });

  test("slow startup, cancellation, network failure and manual retry", async ({ page }) => {
    await installApiMocks(page, { signedIn: false });
    await page.clock.install();
    let starts = 0;
    let release!: () => void;
    const held = new Promise<void>(resolve => { release = resolve; });
    await page.route("**/api/v1/auth/oauth/google/start", async route => {
      const attempt = ++starts;
      if (attempt === 1) await held;
      if (attempt === 2) return route.abort();
      await route.fulfill({ json: { authorization_url: "/auth/oauth/callback?error=access_denied" } });
    });
    await page.goto("/auth/sign-in");
    const button = page.getByRole("button", { name: "Continue with Google" });
    await button.tap();
    await expect.poll(() => starts).toBe(1);
    await page.clock.fastForward(30_000);
    await page.getByRole("button", { name: "Cancel", exact: true }).tap();
    release();
    await button.tap();
    await expect(page.getByText(/Check your connection and try again/)).toBeVisible();
    await button.tap();
    await expect(page).toHaveURL(/callback.*access_denied/);
    expect(starts).toBe(3);
  });
});

test("mobile recovery accepts six digits including a leading zero and shows readable feedback", async ({page}) => {
  await page.setViewportSize({width:390,height:844});
  await installApiMocks(page, {signedIn:false});
  await page.route("**/api/v1/auth/recover-account", route => route.fulfill({json:{message:"Check your email."}}));
  await page.route("**/api/v1/auth/reset-password", route => {
    const {email, code} = route.request().postDataJSON();
    return email === SAMPLE_USER.email && code === "012345"
      ? route.fulfill({json:{message:"Password updated."}})
      : route.fulfill({status:400,json:{detail:"Incorrect code."}});
  });
  await page.goto("/auth/recover-account");
  await page.getByLabel(/Email address/).fill(SAMPLE_USER.email);
  await page.getByRole("button",{name:"Send reset code"}).click();
  await expect(page.getByLabel(/Email address/)).toHaveValue(SAMPLE_USER.email);
  const code = page.getByLabel(/Six-digit code/);
  await code.fill("999999");
  await page.getByLabel(/^New password/).fill("ResearchPass2026");
  await page.getByLabel(/^Confirm new password/).fill("ResearchPass2026");
  const submit = page.getByRole("button",{name:"Update Password"});
  await submit.click();
  await expect(page.getByText("Incorrect code.")).toBeVisible();
  await assertZeroCriticalA11y(page);
  await code.fill("012345");
  await submit.click();
  await expect(page.getByRole("heading",{name:"Password updated."})).toBeVisible();
  await assertZeroCriticalA11y(page);
  await page.goto("/auth/verify-email");
  await expect(page).toHaveURL(/auth\/sign-in/);
});
