// Production build with the reviewed catalogue, local embeddings and evidence index.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const {
  profiles,
} = require("../../evaluation/fixtures/professor_profiles.json");
const origin = (process.env.TEST_ORIGIN || "http://127.0.0.1:5173") + "/";
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
  });
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(30000);
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("request", (r) => {
      if (
        r.url().endsWith("/explain") ||
        (r.url().includes("/account/") && r.method() === "POST")
      )
        errors.push("unexpected private or provider request");
    });
    async function layout(view) {
      for (const width of [1280, 768, 390, 320]) {
        await page.setViewportSize({ width, height: 850 });
        assert(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
          view + " overflow " + width,
        );
      }
    }
    await page.goto(origin);
    await page.locator(".welcome").waitFor();
    await layout("home");
    await page.locator(".welcome a[href='#career']").click();
    await page.locator("#career-query").fill("27-1013.00");
    await page.locator(".career-search button").click();
    await page.locator('.career-results a[href*="27-1013.00"]').first().click();
    await page.locator(".occupation-details").waitFor();
    await page.locator(".catalogue-source summary").press("Enter");
    await page.locator(".catalogue-source .career-source").waitFor();
    await page.locator(".catalogue-source summary").press("Enter");
    await layout("occupation");
    await page.locator(".career-back").click();
    await page.locator("#career-query").waitFor();
    await page
      .locator('.career-results a[href*="27-1013.00"]')
      .first()
      .waitFor();
    assert.equal(await page.locator(".occupation-details").count(), 0);
    assert.equal(await page.locator(".evidence-panel:visible").count(), 0);
    assert.equal(
      await page.locator("#career-query").inputValue(),
      "27-1013.00",
    );
    await page.goto(origin + "#results");
    await page
      .getByRole("heading", { name: "Start with your profile" })
      .waitFor();
    for (const id of ["commerce", "engineering", "health"]) {
      await page.goto(origin);
      await page.reload();
      await page.locator(".welcome .primary").click();
      await page.locator("main:focus").waitFor();
      const { profile } = profiles.find((p) => p.id === id);
      const fill = (k, v) => page.locator("[name=" + k + "]").fill(v);
      assert.equal(
        await page.locator(".background-fields").evaluate((el) => el.open),
        false,
      );
      assert(await page.locator(".skill-name input").isVisible());
      await page.locator(".background-fields > summary").click();
      await fill("level", profile.education.level);
      await fill("field_of_study", profile.education.field_of_study);
      for (const k of ["interests", "subjects"])
        await fill(k, profile[k].join(", "));
      const skill = {
        commerce: "Mathematics",
        engineering: "Programming",
        health: "Active Listening",
      }[id];
      await page.locator(".skill-name input").fill(skill);
      await page.locator(".skill-possession select").selectOption("has_skill");
      if (id === "commerce") await layout("profile");
      await page.locator("button[type=submit]").click();
      await page.locator(".success-heading h2:focus").waitFor();
      assert.equal(
        await page.locator(".success-panel .skill-tags li").innerText(),
        skill,
      );
      await page.locator(".profile-matches").click();
      const first = page.locator(".preview-results > li").first();
      await first.locator("h2 a").waitFor();
      if (id === "health") {
        await first.locator(".skill-panel > summary").click();
        await first.locator(".comparison-counts").waitFor();
        assert.equal(await first.locator(".comparison-counts dd").count(), 3);
        await layout("comparison");
        await first
          .getByText("Explore source evidence", { exact: true })
          .click();
        await first.getByText("Find evidence", { exact: true }).click();
        await first
          .locator("article.evidence-passage summary")
          .first()
          .click({ timeout: 90000 });
        await first.locator("article .evidence-id").first().waitFor();
      }
      assert.equal(await page.locator(".preview-results > li").count(), 8);
      assert.equal(
        await page.locator("#recommendation-strategy, .academic-entry").count(),
        0,
      );
      await layout("skills");
      await page.locator(".skill-ranking > a[href='#profile']").click();
      await fill("interests", "");

      await page.locator("nav a[href='#results']").click();
      await page
        .getByRole("heading", { name: "Start with your profile" })
        .waitFor();
      assert.equal(await page.locator(".preview-results").count(), 0);
      console.log(id, "passed");
    }
    await page.goto(origin + "#profile");
    await page.locator(".skill-name input").fill("Writing");
    await page.locator(".skill-possession select").selectOption("has_skill");
    await page.locator(".skill-name input").fill("Design");
    assert.equal(
      await page.locator(".skill-possession select").inputValue(),
      "unknown",
    );
    await page.locator("button[type=submit]").click();
    await page.locator(".profile-matches").waitFor();
    assert(await page.locator(".profile-matches").isDisabled());
    await page.locator(".skill-name input").fill("   ");
    await page.locator(".skill-possession select").selectOption("has_skill");
    await page.locator("button[type=submit]").click();
    await page.locator(".error-panel h2:focus").waitFor();
    assert.equal(await page.locator(".explore-action").count(), 0);
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
