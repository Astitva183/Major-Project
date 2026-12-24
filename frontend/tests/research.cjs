const { readFileSync } = require("node:fs");
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
  });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("request", (r) => {
      if (
        r.method() === "POST" &&
        (r.url() !== "http://127.0.0.1:8011/simulate" || r.headers().cookie)
      )
        errors.push("unexpected data transfer");
    });
    const click = (name) =>
      page.getByRole("button", { name, exact: true }).click();
    async function layout() {
      for (const width of [1280, 768, 390, 320]) {
        await page.setViewportSize({ width, height: 850 });
        assert(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
          "overflow at " + width,
        );
      }
    }
    await page.goto("http://127.0.0.1:5173/");
    await page.locator('a[href="#research"]').click();
    await page.locator(".research-summary").waitFor();
    await page.getByText("GMF · 132 inputs", { exact: true }).waitFor();
    // Read published Markdown only, never the underlying partitions.
    const archived = readFileSync("evaluation/scibs_results.md", "utf8")
      .split("## Held-out comparison")[1]
      .split("\n");
    const development = readFileSync("docs/scibs_dev/README.md", "utf8").split(
      "\n",
    );
    const metrics = (lines, method) =>
      lines
        .filter((line) => line.startsWith("| " + method + " |"))
        .flatMap((line) =>
          line
            .split("|")
            .slice(2, -1)
            .map((cell) => cell.trim().split(" ")[0]),
        );
    async function checkTable(label, expected) {
      const rows = page
        .getByRole("region", { name: label })
        .locator("tbody tr");
      assert.equal(await rows.count(), expected.length);
      for (const [i, values] of expected.entries()) {
        assert.deepEqual(
          await rows.nth(i).locator("td").allTextContents(),
          values,
        );
      }
    }
    await checkTable(
      "Original test results",
      ["Occupation mean", "Ridge", "GCN", "GMF", "GCN–GMF fusion"].map((name) =>
        metrics(archived, name),
      ),
    );
    const winner = "GMF, items and composites / selected fusion";
    await checkTable(
      "Development validation results",
      [
        "Occupation mean",
        "Ridge, six composites, penalty 0.1",
        "GCN, centered, combined loss",
        "Matched graph-free control",
        winner,
        winner,
      ].map((name) => metrics(development, name)),
    );
    for (const s of await page.locator(".research summary").all())
      await s.click();
    await page.evaluate(() =>
      Promise.all(
        Array.from(document.querySelectorAll(".research img"), (img) =>
          img.decode(),
        ),
      ),
    );
    await layout();
    await page.getByText("0.63176 NDCG@10", { exact: true }).waitFor();
    await click("Model walkthrough");
    await page.getByText(/3.090495/).waitFor();
    for (const step of await page
      .locator("section .lab-actions button:visible")
      .all()) {
      await step.click();
      assert.equal(await step.getAttribute("aria-pressed"), "true");
      await layout();
    }
    await click("Try a simulation");
    assert(
      await page.getByRole("button", { name: "Compare models" }).isDisabled(),
    );
    await layout();
    await click("Language enthusiast");
    assert.equal(
      await page.locator(".lab-question:visible select").nth(3).inputValue(),
      "1",
    );
    await page.locator(".lab-question:visible select").nth(3).selectOption("7");
    assert.match(
      await page.locator(".lab-domains button:visible").first().innerText(),
      /6.4/,
    );
    const url = "http://127.0.0.1:8011/simulate";
    await page.route(url, (r) => r.abort());
    await click("Compare models");
    await page.locator(".research [role=alert]").waitFor();
    await page.unroute(url);
    if (process.env.RESEARCH_DEMO === "1") {
      let previous;
      for (const name of [
        "Language enthusiast",
        "Spatial thinker",
        "Sports enthusiast",
      ]) {
        await click(name);
        const response = page.waitForResponse(url);
        await click("Compare models");
        const result = await response;
        assert.equal(result.status(), 200);
        const data = await result.json();
        assert.equal(data.length, 48);
        assert(data.every((r) => r.gmf === r.fusion));
        if (previous) {
          assert.deepEqual(
            previous.map((r) => r.mean),
            data.map((r) => r.mean),
          );
          for (const key of ["gmf", "gcn", "control", "ridge"])
            assert(previous.some((r, i) => r[key] !== data[i][key]));
        }
        previous = data;
        await page.locator("#simulation-results").waitFor();
        assert.equal(
          await page.locator("#simulation-results tbody tr").count(),
          48,
        );
        await page.locator("#simulation-results select").selectOption("ridge");
        assert.equal(
          await page.locator(".lab-sorted").first().innerText(),
          Math.max(...data.map((r) => r.ridge)).toFixed(2),
        );
        await layout();
        await click("Clear answers");
        assert.equal(await page.locator("#simulation-results").count(), 0);
      }
      console.log(
        "3 fictional presets × 48 occupations, live local inference and sorting passed",
      );
    }
    await page.locator('a.nav-item[href="#home"]').click();
    await page.locator(".welcome").waitFor();
    await page.locator('a[href="#research"]').click();
    await click("Try a simulation");
    assert.equal(
      await page.locator(".lab-question:visible select").first().inputValue(),
      "0",
    );
    assert.deepEqual(errors, []);
    console.log(
      "Research dashboard, architecture, scoring, failure handling and responsive checks passed",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
