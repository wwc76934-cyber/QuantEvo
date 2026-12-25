// Drives the running app with Edge for visual checks. Usage: node shots.mjs <url> <outDir> <steps.json>
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";

const require = createRequire(new URL("../web/package.json", import.meta.url));
const { chromium } = require("playwright");
const [url, out, stepsFile] = process.argv.slice(2);
const steps = JSON.parse(readFileSync(stepsFile, "utf8").replace(/^\uFEFF/, ""));
const browser = await chromium.launch({ channel: "msedge" });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, locale: "zh-CN" });
const problems = [];
page.on("pageerror", (e) => problems.push(`pageerror ${e.message}`));
page.on("console", (m) => { if (m.type() === "error") problems.push(`console ${m.text().slice(0, 200)}`); });
page.on("response", (r) => { if (r.status() >= 400) problems.push(`http ${r.status()} ${new URL(r.url()).pathname}`); });
await page.goto(url);
await page.waitForTimeout(3500);
for (const step of steps) {
  try {
    if (step.size) await page.setViewportSize({ width: step.size[0], height: step.size[1] });
    if (step.click) await page.locator(step.click).first().click({ timeout: 8000 });
    if (step.fill) await page.locator(step.fill[0]).first().fill(step.fill[1], { timeout: 8000 });
    if (step.press) await page.keyboard.press(step.press);
    if (step.eval) console.log("eval", JSON.stringify(await page.evaluate(step.eval)));
    if (step.wait) await page.waitForTimeout(step.wait);
    if (step.shot) {
      await page.screenshot({ path: `${out}/${step.shot}.png` });
      const overflow = await page.evaluate("document.documentElement.scrollWidth - window.innerWidth");
      console.log(`shot ${step.shot} overflowX=${overflow}`);
    }
  } catch (error) {
    console.log(`step failed ${JSON.stringify(step).slice(0, 120)}: ${error.message.split("\n")[0]}`);
  }
}
for (const p of [...new Set(problems)].slice(0, 30)) console.log(p);
await browser.close();
