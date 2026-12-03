// Run with: node scripts/check_test_transactions_ui.cjs [base-url]
// Requires puppeteer-core and Chrome. Set PUPPETEER_CORE_PATH or CHROME_PATH if needed.
const { execFileSync } = require('child_process');
const path = require('path');
const fs = require('fs');

function puppeteerModule() {
  const candidates = [process.env.PUPPETEER_CORE_PATH, 'puppeteer-core'];
  try {
    const globalRoot = execFileSync('npm', ['root', '-g'], { encoding: 'utf8', shell: process.platform === 'win32' }).trim();
    candidates.push(path.join(globalRoot, '@mermaid-js', 'mermaid-cli', 'node_modules', 'puppeteer-core'));
  } catch (_) { /* A locally installed puppeteer-core may still be available. */ }
  for (const candidate of candidates.filter(Boolean)) {
    try { return require(candidate); } catch (_) { /* Try the next location. */ }
  }
  throw new Error('Cannot find puppeteer-core. Set PUPPETEER_CORE_PATH to its installation directory.');
}

async function main() {
  const chrome = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
  if (!fs.existsSync(chrome)) throw new Error('Chrome not found. Set CHROME_PATH.');
  const base = process.argv[2] || 'http://127.0.0.1:8000';
  const browser = await puppeteerModule().launch({ executablePath: chrome, headless: true });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(base + '/dashboard', { waitUntil: 'domcontentloaded' });
    const link = await page.$('a[href="/test-transactions"]');
    if (!link || !await link.isIntersectingViewport()) throw new Error('Test dataset link is not visible on the dashboard.');
    await link.click();
    await page.waitForFunction(() => document.querySelectorAll('#dataset-rows tr').length > 0);
    const initial = await page.$eval('#dataset-rows tr', row => row.textContent);
    const count = await page.$eval('#dataset-count', el => el.textContent);
    await page.click('#next');
    await page.waitForFunction(previous => document.querySelector('#dataset-rows tr')?.textContent !== previous, {}, initial);
    await page.click('#dataset-rows .table-action');
    await page.waitForFunction(() => !document.querySelector('#raw-panel').hidden && document.querySelectorAll('#raw-rows tr').length > 0);
    const title = await page.$eval('#raw-title', el => el.textContent);
    await page.click('#run-selected');
    await page.waitForFunction(() => !document.querySelector('#result').hidden, { timeout: 60000 });
    if (errors.length) throw new Error('Browser errors: ' + errors.join('; '));
    console.log(JSON.stringify({ count, selected: title, decision: await page.$eval('#decision', el => el.textContent) }));
  } finally { await browser.close(); }
}
module.exports = { puppeteerModule };
if (require.main === module) main().catch(error => { console.error(error); process.exitCode = 1; });
