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
    await page.goto(
      (process.env.TEST_ORIGIN || "http://127.0.0.1:5173") + "/#profile",
    );
    const term = page.locator(".skill-name input").first();
    await term.fill("Python programming language");
    await page.getByRole("button", { name: "Find supported concepts" }).click();
    await page
      .getByRole("button", { name: /Use Python · semantic/ })
      .click({ timeout: 120000 });
    assert.equal(await term.inputValue(), "Python");
    assert.equal(
      await page.locator(".skill-possession select").first().inputValue(),
      "unknown",
    );
    await term.fill("");
    const panel = page.locator(".resume-review");
    await panel.locator("summary").click();
    await panel.locator("input[type=file]").setInputFiles({
      name: "fiction.docx",
      mimeType:
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      buffer: execFileSync(".venv/bin/python", [
        "-c",
        "from backend.tests.test_resumes import docx;from evaluation.skills_audit import LINES;import sys;sys.stdout.buffer.write(docx(LINES))",
      ]),
    });
    await panel.getByRole("checkbox").check();
    await panel.getByRole("button", { name: "Review résumé" }).click();
    await panel.getByText("Add selected (0)").waitFor();
    const boxes = panel
      .locator(".resume-entry")
      .filter({ has: page.locator("select") })
      .locator("input[type=checkbox]");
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
    assert.equal(data.method, "cc-sk4-context");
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
    await cards.first().getByText("Inspect score calculation").click();
    await cards
      .first()
      .getByText(/Standardized neural/)
      .waitFor();
    await cards.first().getByText("Vectors and attention weights").click();
    const trace = JSON.parse(await cards.first().locator("pre").innerText());
    assert.equal(trace.score, data.suggestions[0].score);
    assert(Math.abs(trace.reconstructed - trace.score) < 1e-5);
    assert.equal(trace.student.length, 32);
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
    await first.locator(".technical > summary").click();
    await first
      .locator(".technical li")
      .filter({ hasText: "Python · Reported present" })
      .first()
      .waitFor();
    await first.locator(".plan-link").click();
    await page.locator(".technical-goals summary").click();
    const goal = page
      .locator(".technical-goals label")
      .filter({ hasText: /^PythonReported present/ })
      .first()
      .getByRole("checkbox");
    assert(!(await goal.isChecked()));
    await goal.check();
    await page
      .locator(".plan-goals label")
      .filter({ hasText: "Complex Problem Solving" })
      .first()
      .getByRole("checkbox")
      .check();
    await page.getByRole("button", { name: "Create my roadmap" }).click();
    await page
      .locator('.plan-output a[href="https://docs.python.org/3/tutorial/"]')
      .waitFor();
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    await page.goto(
      (process.env.TEST_ORIGIN || "http://127.0.0.1:5173") + "/#profile",
    );
    const context = page.locator(".context-review");
    await context.locator("summary").click();
    await context.locator("select").selectOption("activity");
    await context.locator("input").fill("Design software applications.");
    await context.getByRole("button", { name: "Search context" }).click();
    await context
      .getByRole("button", {
        name: /Confirm Preferred activity · Design software applications/,
      })
      .first()
      .click();
    await page.locator("button[type=submit]").click();
    await page
      .locator(".reviewed-choices")
      .getByText(/Design software applications/)
      .waitFor();
    const rerank = page.waitForResponse(
      (r) =>
        r.request().method() === "POST" &&
        r.url().endsWith("/recommendations/skills"),
    );
    await page.locator(".profile-matches").click();
    const updated = await (await rerank).json();
    assert.equal(updated.context_used.length, 1);
    assert(updated.suggestions.some((s) => s.context_points > 0));
    await page.getByText(/Reviewed context ·/).waitFor();
    await first.locator(".skill-panel > summary").click();
    await first.getByText("Knowledge, tasks and typical preparation").click();
    await first.getByText(/US occupational observations only/).waitFor();
    await first.getByText(/Job Zone Reference.txt/).waitFor();
    await first
      .getByText(/Related Occupations.txt/)
      .first()
      .waitFor();
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    assert.deepEqual(errors, []);
    console.log(
      "CC-SK4 confirmed software, eight exact scores, responsive results and roadmap entry passed",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
