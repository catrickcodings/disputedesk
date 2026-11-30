// End-to-end smoke test: drives a real browser through the main reviewer journey.
//   BASE_URL=http://localhost:3000 node e2e/smoke.mjs [screenshot-dir]
// Needs the API + web app running. Uses the locally installed Chrome (no browser download).
// NOTE: this calls the real agent (OpenAI), ~$0.002 per run.
import { chromium } from "playwright-core";

const BASE = process.env.BASE_URL ?? "http://localhost:3000";
const SHOTS = process.argv[2];
const CHROME = process.env.CHROME_PATH ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

const browser = await chromium.launch({ executablePath: CHROME, headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
const shot = async (name) => SHOTS && page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: true });
const step = (msg) => console.log(`✓ ${msg}`);

try {
  // 1. Home
  await page.goto(BASE, { waitUntil: "networkidle" });
  await page.getByRole("heading", { name: /what.s the customer saying/i }).waitFor();
  await page.getByText("API connected").waitFor();
  await shot("1-home");
  step("home renders, API connected");

  // 2. Example fills the composer; send is disabled until then
  const send = page.getByRole("button", { name: "Run triage" });
  if (!(await send.isDisabled())) throw new Error("send should be disabled with empty text");
  await page.getByRole("button", { name: "A payment I don't recognise" }).click();
  const text = await page.getByLabel("Customer complaint").inputValue();
  if (!text.includes("4111")) throw new Error("sample did not fill the composer");
  if ((await page.getByLabel("Customer", { exact: true }).inputValue()) !== "C003") throw new Error("customer not set");
  step("example fills complaint + customer");

  // 3. Triage -> redirected to the new case
  await send.click();
  await page.getByText(/Removing card numbers|Understanding/).first().waitFor({ timeout: 5_000 });
  await shot("2-working");
  await page.waitForURL(/\/cases\/\d+$/, { timeout: 90_000 });
  await page.getByText("Escalated to a specialist").waitFor();
  const body = await page.locator("main").innerText();
  if (body.includes("4111 1111")) throw new Error("raw card number visible on case page!");
  if (!body.includes("[CARD]")) throw new Error("redacted text missing");
  await shot("3-case");
  step(`triage -> ${page.url().replace(BASE, "")}, escalated, card number redacted`);

  // 4. Reject needs a reason; approve records reviewer in the audit trail
  await page.getByLabel("Your name").fill("E2E Reviewer");
  if (!(await page.getByRole("button", { name: "Reject" }).isDisabled())) throw new Error("reject without reason");
  await page.getByRole("button", { name: /Approve/ }).click();
  await page.getByText("Approved", { exact: true }).first().waitFor({ timeout: 15_000 });
  await page.getByText(/Approved · E2E Reviewer/).waitFor();
  await shot("4-approved");
  step("approve -> status Approved, audit trail records reviewer");

  // 5. Queue + filter
  await page.goto(`${BASE}/cases?status=approved`, { waitUntil: "networkidle" });
  await page.getByRole("heading", { name: "Review queue" }).waitFor();
  const rows = await page.locator("tbody tr").count();
  if (rows < 1) throw new Error("approved filter shows no rows");
  await shot("5-queue");
  step(`queue filter shows ${rows} approved case(s)`);

  // 6. Unknown case -> 404 page
  const res = await page.goto(`${BASE}/cases/999999`, { waitUntil: "networkidle" });
  await page.getByText("Nothing here").waitFor();
  step(`unknown case -> not-found page (HTTP ${res?.status()})`);

  if (errors.length) throw new Error(`browser errors:\n${errors.join("\n")}`);
  console.log("\nAll smoke checks passed.");
} catch (err) {
  await shot("failure");
  console.error(`✗ ${err.message}`);
  process.exitCode = 1;
} finally {
  await browser.close();
}
