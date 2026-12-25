// Run against isolated loopback servers with a disposable PROFILE_DB_PATH. See docs/accounts.md.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
    headless: true,
  });
  try {
    const context = await browser.newContext({
      viewport: { width: 1280, height: 900 },
    });
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const username = "e2e_" + require("node:crypto").randomUUID();
    const pass = require("node:crypto").randomUUID(),
      base = (process.env.TEST_ORIGIN || "http://127.0.0.1:5173") + "/#";
    const go = (hash) => page.goto(base + hash);
    const btn = (name) =>
      page.getByRole("button", { name, exact: true }).first().click();
    const wait = (t) => page.getByText(t, { exact: true }).first().waitFor();
    const login = async (n) => {
      await page.locator("input[name=username]").fill(username);
      await page.locator("input[name=password]").first().fill(pass);
      await btn(n);
    };
    const save = async (n) => {
      const button = page.getByRole("button", { name: n, exact: true }).first();
      await button.click();
      await button.locator("..").getByText("Saved to dashboard.").waitFor();
    };
    page.on("dialog", (d) => d.accept());

    await go("dashboard");
    const other = await page.context().newPage();
    await other.goto(base + "dashboard");
    await other
      .getByRole("button", { name: "Create a student account" })
      .waitFor();
    await btn("Create a student account");
    await login("Create account");
    await other.getByRole("heading", { name: username }).waitFor();
    await page.locator(".account-check input").check();
    await btn("Enable storage");
    await wait("Student profile");
    await go("profile");
    await page.locator(".background-fields > summary").click();
    await page.locator("[name=interests]").fill("agriculture");
    await page.locator(".skill-name input").fill("Writing");
    await page
      .locator(".skill-possession select")
      .selectOption("does_not_have_skill");
    await page.getByText("+ Add a skill", { exact: true }).click();
    await page.locator(".skill-name input").last().fill("Active Listening");
    await page
      .locator(".skill-possession select")
      .last()
      .selectOption("has_skill");
    await page.locator("button[type=submit]").click();
    await save("Save profile");
    await page.locator(".profile-matches").click();
    await save("Save recommendation");
    await save("Bookmark career");
    await page.locator(".preview-results .plan-link").first().click();
    await btn("Create my roadmap");
    await save("Save roadmap");
    console.log("saved profile, recommendation, bookmark and plan");
    await go("dashboard");
    await page
      .getByText("Source match explanation", { exact: true })
      .first()
      .click();
    await page
      .getByText(/Catalogue generation/)
      .first()
      .waitFor();
    await page.getByRole("button", { name: "Remove bookmark" }).waitFor();
    const activity = page.locator(".activity");
    await activity.locator("select").first().selectOption("completed");
    await wait("1 of 1 activities completed");
    await activity.locator("input").first().click();
    await page.getByText(/1 milestones marked/).waitFor();
    await page.locator(".account-feedback summary").first().click();
    await page.locator("select[name=rating]").first().selectOption("4");
    await page.locator("[name=consent]").first().check();
    await btn("Submit feedback");
    await wait("Feedback saved.");
    await page.getByText("Revisit full roadmap").click();
    for (const width of [1280, 390, 320]) {
      await page.setViewportSize({ width, height: 844 });
      assert(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        "overflow " + width,
      );
    }
    await btn("View and edit profile");
    assert.equal(
      await page.locator("[name=interests]").inputValue(),
      "agriculture",
    );
    // A new unsaved exploration must not replace the stored agriculture profile.
    await page.locator("[name=field_of_study]").fill("Commerce");
    await page.locator("[name=interests]").fill("accounting, finance");
    await page.locator("button[type=submit]").click();
    await page.locator(".profile-matches").click();
    await page.locator(".preview-results > li").first().waitFor();
    await go("dashboard");
    await page.getByText("Interests · agriculture", { exact: true }).waitFor();
    await btn("Sign out");
    await other
      .getByRole("button", { name: "Create a student account" })
      .waitFor();
    await other.close();
    await login("Sign in");
    await wait("1 of 1 activities completed");
    await page.getByText(/1 milestones marked/).waitFor();
    await wait("Your roadmap rating · 4/5");
    console.log(
      "verified progress, profile edit, feedback and responsive layout",
    );
    await page.getByText("Privacy and deletion").click();
    await btn("Withdraw and delete feedback");
    await wait("Dashboard updated.");
    assert.equal(await page.getByText(/Your roadmap rating/).count(), 0);
    await btn("Withdraw storage consent");
    await wait("Choose what to keep");
    await page.getByText("Privacy and deletion").click();
    await page.locator("input[name=password]").fill(pass);
    await btn("Delete account and data");
    await wait("Create a student account");
    assert.deepEqual(errors, []);
    console.log("withdrawal and deletion passed");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
