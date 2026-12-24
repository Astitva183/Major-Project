// Offline replays a checked TestClient response. Live mode requires separate authorization.
const { execFileSync } = require("node:child_process");
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const mode = process.argv.slice(2).join(" ");
const offline = mode === "--offline";
if (!offline && mode !== "--confirmed-free-tier-adult-test") process.exit(2);
let stage = "startup";
async function check() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
  });
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(120000);
    if (offline) {
      stage = "offline model, retrieval and SDK transport regression";
      const fixture = JSON.parse(
        execFileSync(
          ".venv/bin/python",
          ["-m", "evaluation.gemini_check", "--weighted-offline"],
          {
            encoding: "utf8",
            env: {
              ...process.env,
              HF_HUB_OFFLINE: "1",
              LLM_API_KEY: "",
              LLM_MODEL: "",
            },
          },
        ),
      );
      await page.route("**/recommendations/explain", async (route) => {
        const body = route.request().postDataJSON();
        const { profile, ...context } = fixture.request;
        assert.deepEqual(body.profile.interests, profile.interests);
        assert.deepEqual({ ...body, profile }, { ...context, profile });
        await route.fulfill({
          json: fixture.response,
          headers: {
            "Cache-Control": "no-store",
            "Access-Control-Allow-Origin": "http://127.0.0.1:5173",
          },
        });
      });
    }
    let calls = 0;
    page.on("request", (r) => {
      if (r.method() === "POST" && r.url().endsWith("/explain")) calls++;
    });
    await page.goto("http://127.0.0.1:5173/#profile");
    stage = "fictional profile";
    await page.getByRole("button", { name: /^Academic questionnaire/ }).click();
    await page.getByRole("button", { name: "Spatial thinker" }).click();
    await page
      .locator("[name=interests]")
      .fill("writing, mathematics, biology, teaching");
    await page.locator("button[type=submit]").click();
    const ranking = page.waitForResponse(
      (r) =>
        r.request().method() === "POST" &&
        r.url().endsWith("/recommendations/learned"),
    );
    await page.locator(".explore-action").click();
    await page.getByRole("heading", { name: "Your career matches" }).waitFor();
    assert.equal(await page.locator("#recommendation-strategy").count(),0);
    await page.getByRole("button", { name: "Research comparisons" }).click();
    const ranked = await ranking;
    assert.equal(ranked.status(), 200);
    const inputs = ranked.request().postDataJSON();
    assert(!("strategy" in inputs));
    assert.equal(inputs.answers.length, 60);
    const initial = await ranked.json();
    assert.equal(initial.strategy, "joint_kg_weighted");
    assert.equal(initial.suggestions.length, 48);
    assert.equal(await page.locator("#recommendation-strategy").inputValue(), "joint_kg_weighted");
    const cards = page.locator(".learned .preview-results > li");
    const card = cards.first();
    await card.waitFor();
    assert.equal(await card.getAttribute("data-code"), "17-2011.00");
    while ((await cards.count()) < 48) {
      const count = await cards.count();
      await page.getByRole("button", { name: "Show more occupations" }).click();
      await cards.nth(count).waitFor();
    }
    const verifyOrder = async () => {
      const visible = await cards.evaluateAll((items) =>
        items.map((item) => [
          item.dataset.code,
          item.querySelector(".learned-metrics strong").textContent,
          item.querySelector(".learned-metrics span").textContent,
        ]),
      );
      assert.deepEqual(
        visible,
        initial.suggestions.map((r, i) => [
          r.occupation.occupation_id,
          "Predicted interest · #" + (i + 1),
          r.rating.toFixed(2) + " / 5",
        ]),
      );
    };
    await verifyOrder();
    await card.getByText(/Explain occupational evidence/).click();
    const button = card.getByRole("button", { name: "Explain this match" });
    assert((await button.isDisabled()) && calls === 0);
    await card.locator(".explanation-consent input").check();
    stage = offline ? "offline replay" : "live request";
    const pending = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().endsWith("/explain"),
    );
    await button.click();
    const response = await pending;
    assert.equal(
      response.request().postDataJSON().strategy,
      "joint_kg_weighted",
    );
    stage = "HTTP " + response.status();
    assert.equal(calls, 1);
    if (!response.ok()) {
      await card.getByRole("alert").waitFor();
      assert(
        await card.getByRole("button", { name: "Try again" }).isDisabled(),
      );
      await verifyOrder();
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
    await verifyOrder();
    assert.equal(calls, 1);
    console.log(
      offline
        ? "Offline weighted evidence replay, claims:"
        : "Live weighted evidence, claims:",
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
