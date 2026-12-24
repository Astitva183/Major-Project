// Explicitly authorized, fictional adult only. One consented provider request.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
if (process.argv.slice(2).join(" ") !== "--confirmed-free-tier-adult-test")
  process.exit(2);
let stage = "startup";
async function check() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
  });
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(120000);
    let calls = 0;
    page.on("request", (r) => {
      if (r.method() === "POST" && r.url().endsWith("/explain")) calls++;
    });
    await page.goto("http://127.0.0.1:5173/#profile");
    stage = "fictional profile";
    await page.locator(".academic-entry summary").click();
    await page.getByRole("button", { name: "Spatial thinker" }).click();
    await page
      .locator("[name=interests]")
      .fill("writing, mathematics, biology, teaching");
    await page.locator("button[type=submit]").click();
    await page.locator(".explore-action").click();
    await page.getByRole("button", { name: "Research comparisons" }).click();
    await page.locator("#recommendation-strategy").selectOption("gmf");
    const cards = page.locator(".learned .preview-results > li");
    const card = cards.filter({ hasText: "Inspect semantic matches" }).first();
    await card.waitFor();
    const before = await cards.locator("h2").allTextContents();
    await card.getByText(/Explain occupational evidence/).click();
    const button = card.getByRole("button", { name: "Explain this match" });
    assert((await button.isDisabled()) && calls === 0);
    await card.locator(".explanation-consent input").check();
    stage = "live request";
    const pending = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().endsWith("/explain"),
    );
    await button.click();
    const response = await pending;
    stage = "HTTP " + response.status();
    assert.equal(calls, 1);
    assert.deepEqual(await cards.locator("h2").allTextContents(), before);
    if (!response.ok()) {
      await card.getByRole("alert").waitFor();
      assert(
        await card.getByRole("button", { name: "Try again" }).isDisabled(),
      );
      stage += " · safe error and ranking preservation verified";
      throw Error();
    }
    stage = "claim validation";
    const data = await response.json();
    assert.equal(data.occupation_id, await card.getAttribute("data-code"));
    assert.equal(response.headers()["cache-control"], "no-store");
    assert(data.claims.some((c) => c.kind === "reason"));
    await card.getByText(/Occupational evidence · separate/).waitFor();
    for (const [i, c] of data.claims.entries()) {
      assert(
        c.citation.occupation_id === data.occupation_id &&
          c.citation.references.length,
      );
      assert(!c.text.includes("contributed to"));
      const item = card.locator(".evidence-passage").nth(i);
      await item.locator("summary").click();
      assert.equal(
        await item.locator(".evidence-id").innerText(),
        c.citation.evidence_id,
      );
      assert.equal(
        await item.locator("details p").innerText(),
        c.citation.excerpt,
      );
    }
    console.log(
      "One live GMF evidence explanation verified, claims:",
      data.claims.length,
    );
  } finally {
    await browser.close();
  }
}
check().catch(() => {
  console.error("Learned explanation check failed at", stage);
  process.exitCode = 1;
});
