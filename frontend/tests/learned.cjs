// Local disposable account, fictional presets and two independently running inference paths.
const { execFileSync } = require("node:child_process");
const joint = process.env.JOINT_DEMO === "1";
const jointMethods = joint ? ["joint_ordinal", "joint_combined"] : [];
const kgMethods = process.env.KG_DEMO === "1"
  ? ["sum", "concat", "neighbor", "weighted", "generated"].map((m) => "joint_kg_" + m)
  : [];
const kgReferences = new Map();
function reference(strategy, preset) {
  const profile = preset.split(" ")[0].toLowerCase();
  if (strategy.startsWith("joint_kg_")) {
    if (!kgReferences.has(profile)) {
      kgReferences.set(profile, JSON.parse(execFileSync(".venv/bin/python", [
        "-m", "ml.joint.kg_frozen", profile,
      ], { encoding: "utf8" })));
    }
    return kgReferences.get(profile)[strategy];
  }
  const output = execFileSync(".venv/bin/python", [
    "-m", "ml.joint.frozen", "predict", "--objective", strategy.slice(6),
    "--profile", profile, "--seed", "42", "--top", "48",
  ], { encoding: "utf8" });
  return output.trim().split("\n").slice(1).map((line) => {
    const [,code, score] = line.trim().split(/\s+/);
    return { code, [strategy]: Number(score) };
  });
}
const { chromium } = require("playwright-core");
const { randomUUID } = require("node:crypto");
const assert = require("node:assert/strict");
const origin = "http://127.0.0.1:5173";
async function main() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
  });
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(30000);
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("dialog", (d) => d.accept());
    page.on("request", (r) => {
      if (r.method() !== "POST") return;
      if (!r.url().startsWith("http://127.0.0.1:" + (process.env.TEST_API_PORT || 8000) + "/"))
        errors.push("nonlocal post");
      if (
        !/\/(learned|guidance|recommendation|explain)$/.test(r.url()) &&
        r.postData()?.includes('"answers"')
      )
        errors.push("unexpected questionnaire transfer");
    });
    const button = (name) =>
      page.getByRole("button", { name, exact: true }).first();
    const save = async (name) => {
      const b = button(name);
      await b.click();
      await b.locator("..").getByText("Saved to dashboard.").waitFor();
    };
    const nav = (hash) =>
      page.locator('a.nav-item[href="#' + hash + '"]').click();
    const picker = page.locator("#recommendation-strategy");
    async function layout() {
      for (const width of [1280, 768, 390, 320]) {
        await page.setViewportSize({ width, height: 850 });
        assert(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
          "Overflow " + width,
        );
      }
      await page.setViewportSize({ width: 1280, height: 850 });
    }
    const pass = randomUUID();
    await page.goto(origin + "/#dashboard");
    await button("Create a student account").click();
    await page.locator("input[name=username]").fill("lab_" + randomUUID());
    await page.locator("input[name=password]").first().fill(pass);
    await button("Create account").click();
    await page.locator(".account-check input").check();
    await button("Enable storage").click();
    await page.getByText("Student profile", { exact: true }).waitFor();
    await nav("profile");
    await page
      .locator("[name=interests]")
      .fill("writing, mathematics, biology, teaching");
    await page.locator(".skill-name input").fill("Writing");
    await page
      .locator(".skill-possession select")
      .selectOption("does_not_have_skill");
    let savedHybrid = false;
    const submit = async () => {
      await page.locator("button[type=submit]").click();
      await page.locator(".explore-action").click();
      await page.getByRole("heading", { name: "Your career matches" }).waitFor();
      assert.equal(await page.locator("#recommendation-strategy").count(),0);
      await button("Research comparisons").click();
      if (kgMethods.length) {
        await page.locator(".learned .preview-results > li").first().waitFor({timeout:90000});
        await picker.selectOption("historical");
        await page.locator(".guidance .preview-results > li").first().waitFor();
        await layout();
        if (!savedHybrid) {
          await save("Save recommendation");
          savedHybrid = true;
        }
        await picker.selectOption("joint_kg_weighted");
      }
      await page.getByRole("heading", { name: "Your occupational interest ranking" }).waitFor();
      assert.equal(await picker.inputValue(), "joint_kg_weighted");
    };
    const entry = page.locator(".academic-entry");
    await page.locator(".research-only > summary").press("Enter");
    await entry.locator("h2").waitFor();
    const responseBox = entry.locator(".lab-question select").first();
    await responseBox.selectOption("6");
    await button("Next domain").press("Enter");
    await entry.locator("h3:focus").waitFor();
    await responseBox.selectOption("3");
    await entry.getByText("2 / 60 answered").waitFor();
    await nav("career");
    await page.goBack();
    await entry.getByText(/Domain 2 of 6/).waitFor();
    assert.equal(await responseBox.inputValue(), "3");
    await page.goForward();
    await page.locator("#career-query").waitFor();
    await page.goBack();
    await button("Previous domain").click();
    assert.equal(await responseBox.inputValue(), "6");
    await button("Clear answers").click();
    await entry.getByText("0 / 60 answered").waitFor();
    await page.locator("button[type=submit]").click();
    await page.locator(".profile-matches").waitFor();
    assert(await page.locator(".explore-action").isDisabled());
    await entry.scrollIntoViewIfNeeded();
    for (let section = 0; section < 6; section++) {
      for (let i = 0; i < 10; i++) {
        if (section === 2 && i === 3) continue;
        await entry.locator(".lab-question select").nth(i).selectOption("4");
      }
      if (section < 5) await button("Next domain").click();
    }
    await entry.getByText("59 / 60 answered").waitFor();
    assert(await page.locator(".explore-action").isDisabled());
    await button("Next incomplete domain").click();
    await entry.getByText(/Domain 3 of 6/).waitFor();
    await entry.locator(".lab-question select").nth(3).selectOption("4");
    assert(await page.locator(".explore-action").isEnabled());
    await button("Clear answers").click();
    assert(await page.locator(".explore-action").isDisabled());
    await page.locator(".profile-matches").click();
    await page.getByRole("button", { name: "Research comparisons" }).click();
    await page.getByText(/Complete all 60/).waitFor();
    await picker.selectOption("semantic_graph");
    await page.locator(".concept-path").first().waitFor({ timeout: 120000 });
    await picker.selectOption("gcn");
    await page.getByText(/Complete all 60/).waitFor();
    await picker.selectOption("semantic_graph");
    assert.equal(await picker.inputValue(), "semantic_graph");
    let jointMax = 0, jointCount = 0;
    let max = 0,
      total = 0;
    for (const preset of [
      "Spatial thinker",
      "Language enthusiast",
      "Sports enthusiast",
    ]) {
      await nav("profile");
      await page.locator(".research-only > summary").waitFor();
      if (!(await page.locator(".research-only").evaluate((el) => el.open))) await page.locator(".research-only > summary").click();
      await button(preset).click();
      await layout();
      const primary = "joint_kg_weighted";
      const initial = page.waitForResponse((r) => r.url().endsWith("/recommendations/learned") && r.request().method() === "POST");
      await submit();
      const response = await initial;
      assert(!("strategy" in response.request().postDataJSON()));
      if (kgMethods.length) {
        assert.equal(response.status(), 200);
        const data = await response.json();
        assert.equal(data.strategy, primary);
        assert(data.suggestions.every((r) => r.semantic_rank === null && r.mean_rank === null));
        const frozen = reference(primary, preset);
        assert.equal(data.suggestions.length, 48);
        data.suggestions.forEach((row, i) => {
          assert.equal(row.occupation.occupation_id, frozen[i].code);
          assert.equal(row.rating, frozen[i][primary]);
        });
        const top = page.locator(".learned .preview-results > li").first();
        await top.waitFor();
        await layout();
        if (preset === "Spatial thinker") {
          await top.locator(".skill-panel > summary").click();
          await top.locator(".plan-link").click();
          await page.locator(".plan-goals label").filter({ hasText: "Writing" })
            .first().getByRole("checkbox").check();
          await button("Create my roadmap").click();
          await page.locator(".plan-output").waitFor();
          await nav("results");
          await top.waitFor();
          assert.equal(await picker.inputValue(), "joint_kg_weighted");
        }
      }
      let expected, gmf;
      for (const strategy of ["gcn", "gmf", "fusion", "combined", ...jointMethods, ...kgMethods]) {
        const result = page.waitForResponse(
          (r) =>
            r.url().endsWith("/recommendations/learned") &&
            r.request().method() === "POST",
          { timeout: 120000 },
        );
        await picker.selectOption(strategy);
        const res = await result;
        assert.equal(res.status(), 200);
        const { answers } = res.request().postDataJSON();
        if (!expected) {
          const ref = await page.request.post(
            "http://127.0.0.1:8011/simulate",
            { headers: { Origin: origin }, data: { answers } },
          );
          assert.equal(ref.status(), 200);
          expected = new Map((await ref.json()).map((r) => [r.code, r]));
        }
        const {
          suggestions: rows, gcn_weight, seed,
          catalogue_size,
          panel_size,
        } = await res.json();
        assert.equal(catalogue_size, 1016);
        assert.equal(panel_size, 48);
        const first = page.locator(".learned .preview-results > li").first();
        await first.waitFor();
        assert.equal(
          await first.getAttribute("data-code"),
          rows[0].occupation.occupation_id,
        );
        if (strategy === "combined") {
          assert(rows.length > 0 && rows.length <= 48);
          assert(
            rows.every(
              (r, i) =>
                r.semantic_rank &&
                r.mean_rank === (r.model_rank + r.semantic_rank) / 2 &&
                (!i || r.mean_rank >= rows[i - 1].mean_rank),
            ),
          );
        } else {
          assert.equal(rows.length, 48);
          const jointModel = strategy.startsWith("joint_");
          assert.equal(seed, 42);
          assert.equal(gcn_weight, jointModel ? null : 0);
          const ordered = jointModel ? reference(strategy, preset) : [...expected.values()].sort(
            (a, b) => b[strategy] - a[strategy] || a.code.localeCompare(b.code),
          );
          assert.equal(ordered.length, 48);
          rows.forEach((r, i) => {
            assert.equal(r.occupation.occupation_id, ordered[i].code);
            const diff = Math.abs(r.rating - ordered[i][strategy]);
            if (jointModel) {
              jointMax = Math.max(jointMax, diff);
              jointCount++;
            }
            max = Math.max(max, diff);
            total++;
          });
          if (strategy === "gmf") gmf = rows;
          if (strategy === "fusion") assert.deepEqual(rows, gmf);
        }
        if (preset === "Spatial thinker") {
          await layout();
          await save("Save experimental recommendation");
          if (strategy === primary) {
            await first.locator(".skill-panel > summary").click();
            await first.locator(".comparison-counts").waitFor();
            await first.locator(".plan-link").waitFor();
            await first.getByText(/Explain occupational evidence/).click();
            await first.locator(".explanation-consent input").check();
            await button("Explain this match").click();
            await first.getByRole("alert").waitFor();
          }
          if (strategy === "gcn") {
            await save("Bookmark career");
            await first.locator(".skill-panel > summary").click();
            await first.locator(".comparison-counts").waitFor();
            await first
              .getByText("Explore source evidence", { exact: true })
              .click();
            await first.getByText("Find evidence", { exact: true }).click();
            await first
              .locator(".evidence-id")
              .first()
              .waitFor({ state: "attached", timeout: 90000 });
            await first.getByText(/Explain occupational evidence/).click();
            assert(await button("Explain this match").isDisabled());
            await first.locator(".explanation-consent input").check();
            await button("Explain this match").click();
            await first.getByRole("alert").waitFor();
            assert(await button("Try again").isDisabled());
            await first.locator("h2 a").click();
            await page
              .getByText("Back to your exploration", { exact: true })
              .click();
            await first.waitFor();
            await first.locator(".plan-link").click();
            await page
              .locator(".plan-goals label")
              .filter({ hasText: "Writing" })
              .first()
              .getByRole("checkbox")
              .check();
            await button("Create my roadmap").click();
            await page.locator(".plan-output").waitFor();
            await save("Save roadmap");
            await nav("results");
            await first.waitFor();
          }
        }
      }
    }
    console.log(
      "Frozen parity comparisons",
      total,
      "max absolute difference",
      max,
    );
    assert(max < 1e-6);
    if (joint || kgMethods.length) {
      assert.equal(jointCount, (jointMethods.length + kgMethods.length) * 144);
      console.log("Joint vs 6-decimal CLI", jointCount, "max absolute difference", jointMax);
    }
    const history = page.waitForResponse(
      (r) =>
        r.url().endsWith("/account/dashboard") &&
        r.request().method() === "GET",
    );
    await nav("dashboard");
    const data = await (await history).json();
    if (kgMethods.length) {
      const saved = data.items.find(item => item.strategy === "hybrid");
      assert(saved && saved.payload.profile_points > 0 && saved.payload.rating >= 1);
    }
    assert(!JSON.stringify(data).includes('"answers"'));
    assert.equal(
      data.items.filter((i) => i.kind === "recommendation").length,
      4 + jointMethods.length + kgMethods.length + Number(savedHybrid),
    );
    await page
      .getByText("Experimental prediction details", { exact: true })
      .first()
      .click();
    await page
      .getByText(/Experimental interest .* candidates/)
      .first()
      .waitFor();
    await page.locator(".activity select").first().selectOption("completed");
    await page
      .getByText(/1 of .* activities completed/)
      .first()
      .waitFor();
    await layout();
    await page.getByText("Privacy and deletion").click();
    await page.locator("input[name=password]").fill(pass);
    await button("Delete account and data").click();
    await button("Create a student account").waitFor();
    assert.deepEqual(errors, []);
    console.log(
      "Unified rankings, overlap, detail, evidence, consent, skill comparison, roadmap, history, progress and deletion passed",
    );
  } finally {
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
