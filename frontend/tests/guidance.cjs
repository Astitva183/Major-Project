// Real local catalogue, fictional DOCX, no external provider traffic.
const { chromium } = require("playwright-core");
const { execFileSync } = require("node:child_process");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
  });
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(90000);
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const button = (name) =>
      page.getByRole("button", { name, exact: true }).first();
    const cards = page.locator(".guidance li[data-code]");
    const code = (r) => r.occupation.occupation_id;
    async function show(trigger) {
      const pending = page.waitForResponse(
        (r) =>
          r.request().method() === "POST" &&
          r.url().endsWith("/recommendations/guidance"),
      );
      await trigger.click();
      if (!(await page.locator("#recommendation-strategy").count())) {
        await button("Research comparisons").click();
        await page.locator("#recommendation-strategy").selectOption("historical");
      }
      const response = await pending;
      assert.equal(response.status(), 200);
      assert.equal(response.headers()["cache-control"], "no-store");
      const data = await response.json();
      if (data.strategy === "profile") {
        assert(!("answers" in response.request().postDataJSON()));
        assert(
          data.suggestions.every(
            (r) => r.rating === null && r.interest_rank === null,
          ),
        );
      }
      await cards.first().waitFor();
      assert.deepEqual(
        await cards.evaluateAll((nodes) => nodes.map((n) => n.dataset.code)),
        data.suggestions.map(code),
      );
      for (const width of [1280, 768, 390, 320]) {
        await page.setViewportSize({ width, height: 860 });
        assert(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
        );
      }
      return data;
    }
    const submit = async () => {
      await page.locator("button[type=submit]").click();
      return show(page.locator(".profile-matches"));
    };
    const edit = () => page.locator('nav a[href="#profile"]').click();
    await page.goto("http://127.0.0.1:5173/#profile");
    const interests = page.locator("[name=interests]");
    await interests.fill("mathematics");
    await page.locator(".research-only summary").first().click();
    await page
      .locator(".academic-entry .lab-question select")
      .first()
      .selectOption("5");
    const original = await submit();
    assert.equal(original.strategy, "profile");
    await edit();
    async function upload() {
      const panel = page.locator(".resume-review");
      await panel.locator("summary").click();
      await panel.locator("input[type=file]").setInputFiles({
        name: "fiction.docx",
        mimeType:
          "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        buffer: execFileSync(".venv/bin/python", [
          "-c",
          "from backend.tests.test_resumes import docx;import sys;sys.stdout.buffer.write(docx(['Skills: Programming']))",
        ]),
      });
      await panel.getByRole("checkbox").check();
      await button("Review résumé").click();
      await button("Add selected (0)").waitFor();
      return panel.locator(".resume-entry").filter({ hasText: "Programming" });
    }
    const suggestion = await upload();
    await suggestion.waitFor();
    assert.deepEqual(await submit(), original);
    await edit();
    await (await upload()).getByRole("checkbox").check();
    await button("Add selected (1)").click();
    const confirmed = await submit();
    assert.notEqual(
      code(original.suggestions[0]),
      code(confirmed.suggestions[0]),
    );
    assert(
      confirmed.suggestions[0].reasons.some(
        (r) => r.node_name === "Programming" && r.input_field === "skills",
      ),
    );
    await edit();
    await button("Spatial thinker").click();
    const spatial = await submit();
    assert.equal(spatial.strategy, "hybrid");
    assert.equal(spatial.profile_percent, 70);
    assert(
      spatial.candidates <= 48 &&
        spatial.suggestions.every((r) => r.rating >= 1 && r.rating <= 5),
    );
    assert.deepEqual(
      await show(button("See wider profile matches")),
      confirmed,
    );
    assert.deepEqual(await show(button("Include academic interest")), spatial);
    const first = cards.first();
    await first.getByText("Explore source evidence", { exact: true }).click();
    await first.getByText("Find evidence", { exact: true }).click();
    await first.locator("article.evidence-passage").first().waitFor();
    await first.locator(".skill-panel > summary").click();
    await first.locator(".comparison-counts").waitFor();
    await first.locator(".plan-link").click();
    await page.locator(".plan-goals").first().waitFor();
    await edit();
    await button("Language enthusiast").click();
    const language = await submit();
    assert.notDeepEqual(
      language.suggestions.map(code),
      spatial.suggestions.map(code),
    );
    await edit();
    await interests.fill("illustration");
    const changed = await submit();
    assert.notDeepEqual(
      changed.suggestions.map(code),
      language.suggestions.map(code),
    );
    assert.deepEqual(errors, []);
    console.log(
      "Profile, unconfirmed and confirmed DOCX, partial answers, hybrid, wider catalogue and counterfactuals passed",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
