// Opt-in, real loopback frontend and backend. No request interception or provider mocks.
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");

if (process.argv.slice(2).join(" ") !== "--confirmed-free-tier-adult-test") {
  console.error("Requires explicit confirmation of an authorized adult Free Tier test.");
  process.exit(2);
}

let stage = "reviewed fixture";
(async () => {
  const bytes = readFileSync(
    join(__dirname, "../../evaluation/fixtures/professor_profiles.json"),
  );
  assert.equal(
    createHash("sha256").update(bytes).digest("hex"),
    "46753b77f62ba12ab55888a5f03279cc368dedee7e269c14265bab6cc14c0aa3",
  );
  const { profile } = JSON.parse(bytes).profiles.find((p) => p.id === "visual_arts");
  stage = "browser startup";
  const { chromium } = require("playwright-core");
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
    headless: true,
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    page.setDefaultTimeout(30000);
    const url = "http://127.0.0.1:8000/recommendations/explain";
    const requests = [];
    let errors = 0;
    page.on("pageerror", () => errors++);
    page.on("request", (req) => {
      if (req.url() === url && req.method() === "POST") requests.push(req);
    });
    stage = "profile and preview";
    await page.goto("http://127.0.0.1:5173/#profile");
    for (const field of ["level", "field_of_study"]) {
      await page.locator("[name=" + field + "]").fill(profile.education[field]);
    }
    await page.locator("[name=interests]").fill(profile.interests.join(", "));
    await page.locator("button[type=submit]").click();
    await page.locator(".profile-matches").click();
    await page.getByRole("button", { name: "Research comparisons" }).click();
    await page.locator("#recommendation-strategy").selectOption("lexical");
    const titles = page.locator(".preview-results > li > h2");
    await titles.first().waitFor();
    const before = await titles.allTextContents();
    const card = page.locator(".preview-results > li").filter({ hasText: "27-1013.00" });
    stage = "consent";
    const summary = card.locator("summary").filter({ hasText: "Why this career?" });
    await summary.click();
    const panel = summary.locator("..");
    const button = panel.getByRole("button", { name: "Explain this match" });
    assert(await button.isDisabled());
    assert.equal(requests.length, 0);
    await panel.getByRole("checkbox").check();
    assert(await button.isEnabled());
    stage = "live explanation";
    const pending = page.waitForResponse(
      (r) => r.url() === url && r.request().method() === "POST",
      { timeout: 125000 },
    );
    await button.click();
    const response = await pending;
    stage = "HTTP " + response.status();
    if (!response.ok()) {
      const failure = await response.json();
      const code = failure?.detail?.code;
      if (["insufficient", "invalid", "limited", "unavailable", "timeout", "evidence_unavailable"].includes(code))
        stage += " (" + code + ")";
      await panel.getByRole("alert").waitFor();
      assert(await panel.getByRole("button", { name: "Try again" }).isDisabled());
      assert.deepEqual(await titles.allTextContents(), before);
      assert.equal(requests.length, 1);
      stage += " · safe error, renewed consent gate and unchanged ranking verified";
    }
    assert.equal(response.status(), 200);
    assert.equal(response.headers()["cache-control"], "no-store");
    assert.equal(requests.length, 1);
    const body = requests[0].postDataJSON();
    assert.equal(body.adult_consent, true);
    assert.equal(body.occupation_id, "27-1013.00");
    assert.deepEqual(body.profile.interests, profile.interests);
    const data = await response.json();
    assert.equal(data.persisted, false);
    assert.equal(data.generation, body.generation);
    assert.equal(data.occupation_id, body.occupation_id);
    assert.equal(data.claims[0].kind, "reason");
    stage = "claim rendering";
    await panel.getByText("Why this appeared", { exact: true }).waitFor();
    const claims = panel.locator(".evidence-passage");
    assert.equal(await claims.count(), data.claims.length);
    for (const [i, { text, citation }] of data.claims.entries()) {
      stage = "citation " + (i + 1);
      const item = claims.nth(i);
      assert.equal(await item.locator(":scope > p").innerText(), text);
      await item.locator("summary").click();
      assert.equal(await item.locator("details p").innerText(), citation.excerpt);
      assert.equal(await item.locator(".evidence-id").innerText(), citation.evidence_id);
      assert.equal(citation.occupation_id, data.occupation_id);
      assert(citation.references.length > 0);
      const refs = await item.locator("li").allTextContents();
      assert.deepEqual(refs, citation.references.map((r) =>
        r.source_file + " · " + r.source_field +
        (r.source_row === null ? "" : " · row " + r.source_row),
      ));
    }
    stage = "ranking and layout";
    assert.deepEqual(await titles.allTextContents(), before);
    for (const width of [1280, 390, 320]) {
      await page.setViewportSize({ width, height: 844 });
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    assert.equal(errors, 0);
    assert.equal(requests.length, 1);
    const reasons = data.claims.filter((c) => c.kind === "reason").length;
    console.log("Verified one live POST, consent, citations and layout.", {
      reasons, localClaims: data.claims.length - reasons, suggestions: before.length,
    });
  } finally {
    await browser.close();
  }
})().catch(() => {
  console.error("Browser verification failed at " + stage);
  process.exitCode = 1;
});
