// Run against the local build and disposable backend described in docs/resumes.md.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { join } = require("node:path");

const root = join(__dirname, "../..");
const docs = JSON.parse(
  execFileSync(
    join(root, ".venv/bin/python"),
    [
      "-c",
      `
import json, base64
from backend.tests.test_resumes import docx, pdf
lines=["Skills: Writing, Active Listenng","Education","Design studies","Projects",
       "Layout exercise","Certifications","Workshop"]
print(json.dumps([base64.b64encode(x).decode() for x in [pdf(lines),docx(lines),pdf(scan=True)]]))
`,
    ],
    { cwd: root },
  ),
);
const input = (i) => ({
  name: i === 1 ? "test.docx" : "test.pdf",
  mimeType:
    i === 1
      ? "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
      : "application/pdf",
  buffer: Buffer.from(docs[i], "base64"),
});

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
    headless: true,
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 1280, height: 900 },
    });
    page.setDefaultTimeout(20000);
    let uploads = 0,
      external = 0,
      errors = 0,
      saves = 0;
    page.on("pageerror", () => errors++);
    page.on("request", (req) => {
      if (req.method() !== "POST") return;
      if (req.url().endsWith("/resumes/review")) uploads++;
      if (req.url().includes("/account/")) saves++;
      if (
        req.url().includes("/explain") ||
        !req.url().startsWith("http://127.0.0.1:")
      )
        external++;
    });
    await page.goto("http://127.0.0.1:5173/#profile");
    const panel = page.locator(".resume-review");
    const button = (name) => panel.getByRole("button", { name, exact: true });
    const fit = async () => {
      for (const width of [1280, 390, 320]) {
        await page.setViewportSize({ width, height: 844 });
        assert(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
          "overflow " + width,
        );
      }
    };
    await page.locator("[name=interests]").fill("illustration");
    await page.locator(".skill-name input").fill("Writing");
    await page
      .locator(".skill-possession select")
      .selectOption("does_not_have_skill");
    await panel.locator("summary").click();
    const review = async (file) => {
      await panel.locator("input[type=file]").setInputFiles(file);
      assert(await button("Review résumé").isDisabled());
      await panel.getByRole("checkbox").check();
      await button("Review résumé").click();
    };
    await review(input(2));
    await panel.getByText(/Scanned or blank/).waitFor();
    await review({ ...input(0), buffer: Buffer.alloc(2097153) });
    await panel.getByText(/Choose a file up to/).waitFor();
    assert.equal(uploads, 1);
    await review(input(0));
    await button("Add selected (0)").waitFor();
    assert(await button("Add selected (0)").isDisabled());
    await fit();
    await button("Discard résumé").click();
    assert.equal(await page.locator("[name=projects]").inputValue(), "");
    await review(input(1));
    const exact = panel.locator(".resume-entry").filter({ hasText: "· exact" });
    const fuzzy = panel
      .locator(".resume-entry")
      .filter({ hasText: "· approximate" });
    await exact.getByRole("checkbox").check();
    assert(await fuzzy.getByRole("checkbox").isDisabled());
    await fuzzy.locator("select").selectOption({ index: 1 });
    await fuzzy.getByRole("checkbox").check();
    const project = panel
      .locator(".resume-entry")
      .filter({ hasText: "Edit projects" });
    await project.locator("input:not([type=checkbox])").fill("Revised layout");
    await project.getByRole("checkbox").check();
    await panel
      .locator(".resume-entry")
      .filter({ hasText: "Edit qualifications" })
      .getByRole("checkbox")
      .check();
    await button("Add selected (4)").click();
    await panel.getByRole("alert").waitFor();
    assert.equal(await page.locator("[name=projects]").inputValue(), "");
    await exact.getByRole("checkbox").uncheck();
    await button("Add selected (3)").click();
    assert.equal(
      await page.locator("[name=projects]").inputValue(),
      "Revised layout",
    );
    assert.equal(await page.locator("[name=certifications]").inputValue(), "");
    assert.equal(
      await page.locator("[name=interests]").inputValue(),
      "illustration",
    );
    await fit();
    const validated = page.waitForResponse(
      (r) =>
        r.url().endsWith("/profiles/validate") &&
        r.request().method() === "POST",
    );
    await page.locator("button[type=submit]").click();
    const profile = (await (await validated).json()).profile;
    assert.equal(profile.skills[0].possession, "does_not_have_skill");
    assert.equal(profile.skills[1].source, "resume_self_reported");
    assert.equal(profile.skills[1].name, "Active Listening");
    assert.equal(profile.skills[1].proficiency, "unknown");
    assert.deepEqual(profile.qualifications, ["Design studies"]);
    const preview = page.waitForRequest(
      (r) =>
        r.url().endsWith("/recommendations/preview") && r.method() === "POST",
    );
    await page.locator(".profile-matches").click();
    await page.getByRole("button", { name: "Research comparisons" }).click();
    await page.locator("#recommendation-strategy").selectOption("lexical");
    const sent = (await preview).postDataJSON();
    assert.deepEqual(sent.projects, []);
    assert.deepEqual(sent.qualifications, []);
    assert.deepEqual(sent.skills, profile.skills);
    const first = page.locator(".preview-results > li").first();
    await first.locator(".skill-panel summary").first().click();
    await first.getByText(/Skills you reported having/).waitFor();
    await first.locator(".plan-link").first().click();
    const present = page
      .locator(".plan-goals label")
      .filter({ hasText: "Active Listening" });
    await present.getByText(/Reported present/).waitFor();
    assert(!(await present.getByRole("checkbox").isChecked()));
    await page.getByRole("button", { name: "Create my roadmap" }).click();
    await page.locator(".plan-output").waitFor();
    assert.equal(uploads, 3);
    assert.equal(external + saves + errors, 0);
    console.log(
      "PDF, DOCX, scan, size, consent, discard, correction, conflicts, validation, preview, comparison, plan and responsive checks passed.",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
