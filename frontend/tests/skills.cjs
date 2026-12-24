// Prepared machine only. Synthetic document, default workflow, real API.
const { chromium } = require("playwright-core");
const { execFileSync } = require("node:child_process");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
  });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto("http://127.0.0.1:5173/#profile");
    const panel = page.locator(".resume-review");
    await panel.locator("summary").click();
    await panel.locator("input[type=file]").setInputFiles({
      name: "fiction.docx",
      mimeType:
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      buffer: execFileSync(".venv/bin/python", [
        "-c",
        "from backend.tests.test_resumes import docx;import sys;sys.stdout.buffer.write(docx(['Skills: Programming, Python, PostgreSQL, Git, Django, Docker']))",
      ]),
    });
    await panel.getByRole("checkbox").check();
    await panel.getByRole("button", { name: "Review résumé" }).click();
    await panel.getByText("Add selected (0)").waitFor();
    const boxes = panel.locator(".resume-entry input[type=checkbox]");
    assert.equal(await boxes.count(), 6);
    for (const box of await boxes.all()) await box.check();
    await panel.getByText("Add selected (6)").click();
    await page.locator("button[type=submit]").click();
    const pending = page.waitForResponse(
      (r) =>
        r.request().method() === "POST" &&
        r.url().endsWith("/recommendations/skills"),
    );
    await page.locator(".profile-matches").click();
    const response = await pending;
    assert.equal(response.status(), 200);
    assert(!("answers" in response.request().postDataJSON()));
    const data = await response.json();
    assert.equal(data.encoded.length, 6);
    assert.equal(data.suggestions.length, 8);
    const cards = page.locator(".skill-ranking li[data-code]");
    await cards.first().waitFor();
    assert.deepEqual(
      await cards.evaluateAll((nodes) =>
        nodes.map((n) => [n.dataset.code, Number(n.dataset.score)]),
      ),
      data.suggestions.map((r) => [r.occupation.occupation_id, r.score]),
    );
    for (const width of [1280, 768, 390, 320]) {
      await page.setViewportSize({ width, height: 844 });
      assert(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      );
    }
    const first = cards.first();
    await first.locator(".skill-panel > summary").click();
    await first.locator(".comparison-counts").waitFor();
    await first.locator(".plan-link").click();
    await page.locator(".plan-goals").waitFor();
    assert.deepEqual(errors, []);
    console.log(
      "CC-SK1 confirmed software, eight exact scores, responsive results and roadmap entry passed",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
