const assert = require("node:assert/strict");
const { puppeteerModule } = require("./check_test_transactions_ui.cjs");

async function main() {
  const base = process.argv[2] || "http://127.0.0.1:8000";
  const browser = await puppeteerModule().launch({
    executablePath: process.env.CHROME_PATH || "C:/Program Files/Google/Chrome/Application/chrome.exe",
    headless: true
  });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(base + "/dashboard");
    const csv = await page.evaluate(async () => (await fetch("/assets/payment/sandbox-transactions.csv")).text());
    assert.ok(csv.includes("expected_decision") && csv.includes("V339"));
    await page.type('#checkout [name="transaction_amt"]',"50");
    await page.type('#checkout [name="card_number"]',"4242424242424242");
    await page.type('#checkout [name="email"]',"demo@gmail.com");
    await page.type('#checkout [name="address"]',"Demo");
    await page.click("#card-details summary");
    await page.select('[name="billing_country"]',"VN");
    await page.type('[name="postal_code"]',"1234");
    assert.equal(await page.$eval('#checkout', node => node.checkValidity()),false);
    await page.type('[name="postal_code"]',"5");
    await page.click("#card-details summary");
    await page.click("#submit");
    await page.waitForSelector("#model-analysis .decision-charts svg");
    await page.waitForSelector("#dashboard-tree svg.tree-path",{visible:true});
    await page.waitForSelector("#replay:not([hidden]):not([disabled])");
    await page.click("#replay");
    await page.waitForFunction(() => document.querySelector("#result-id").textContent.includes("bộ nhớ đệm"));
    await page.select("#seed-choice","3482916");
    await page.click("#seed-data");
    assert.equal(await page.$eval('[name="transaction_amt"]', input => input.value),"39");
    await page.click("#card-details summary");
    await page.type('[name="iban"]',"GB82WEST12345698765431");
    await page.click("#submit");
    await page.waitForFunction(() => document.querySelector('[name="iban"]').validity.customError);
    await page.$eval('[name="iban"]',input => { input.value="GB82WEST12345698765432"; input.dispatchEvent(new Event("input",{bubbles:true})); });
    await page.click("#submit");
    await page.waitForFunction(() => document.querySelector("#decision").textContent.includes("Duyệt giao dịch"));
    // Switching the visible choice must switch the payload without another Load click.
    for (const [source,amount,decision,score] of [
      [3482910,445,"STEP_UP_2FA",.2600323758146545],
      [3484630,47.217,"BLOCK",.9879501704079816],
      [3482916,39,"APPROVE",.0028575244348722152]
    ]) {
      await page.select("#seed-choice",String(source));
      assert.equal(await page.$eval("#score",node => node.textContent),"—");
      const response = page.waitForResponse(r => r.url().endsWith("/simulation/stream"));
      await page.click("#submit");
      const stream = await response;
      const payload = JSON.parse(stream.request().postData());
      assert.equal(payload.source_id,source);
      assert.equal(payload.transaction_amt,amount);
      const data = JSON.parse((await stream.text()).trim().split("\n").at(-1)).result;
      assert.equal(data.explanation_inputs.source_id,source);
      assert.equal(data.cache_hit,false);
      assert.equal(data.decision,decision);
      assert.ok(Math.abs(data.fraud_probability-score)<1e-10);
      await page.waitForFunction(id => document.querySelector("#result-id").textContent.includes(id),{},String(data.transaction_id));
      const uiScore = await page.$eval("#score",node => node.textContent);
      assert.equal(uiScore,(score*100).toLocaleString("vi-VN",{maximumFractionDigits:2})+"%");
      await page.click("#view-tree");
      const trace = data.model_analysis.tree_trace;
      assert.equal(await page.$$eval("#dashboard-tree svg.tree-path path.tree-edge",nodes => nodes.length),
        2 * Object.keys(trace.topology.branches).length);
      assert.equal(await page.$$eval("#dashboard-tree svg.tree-path g.tree-node",nodes => nodes.length),
        Object.keys(trace.topology.nodes).length);
      assert.equal(await page.$$eval("#dashboard-tree .selected-node",nodes=>nodes.length),trace.steps.length+1);
      console.log(source,uiScore,decision,"leaf",data.model_analysis.tree_trace.leaf_index);
    }
    await page.click('.views a[href="#theo-lo"]');
    await page.$eval('[name="count"]', input => { input.value = "4"; });
    await page.select('[name="scenario"]', "ip");
    await page.click("#run-batch");
    await page.waitForFunction(() => document.querySelector("#batch-status").textContent.includes("Hoàn tất"),{timeout:120000});
    const rows = await page.$$eval("#batch-rows tr", items => items.map(row => row.innerText));
    assert.equal(rows.length, 4);
    assert.equal(rows.filter(row => row.includes("Chặn bởi luật")).length, 2);
    assert.ok(await page.$("#batch-analysis svg"));
    for (const width of [390, 1280]) {
      await page.setViewport({width, height:800});
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    await page.click("#batch-rows tr:nth-child(2) a");
    await page.waitForSelector("svg.tree-path",{visible:true});
    assert.match(page.url(),/\/transactions\/\d+#decision-graph$/);
    assert.equal(await page.evaluate(()=>window.d3.version),"7.9.0");
    await page.$eval("#detail-tree",node => node.replaceChildren());
    await page.click("#decision-graph [data-show-graph]");
    await page.waitForSelector("#detail-tree svg.tree-path",{visible:true});
    assert.ok(await page.$eval("svg.tree-path", node => node.textContent.includes("Lá ")));
    assert.equal(await page.$$eval("#values tr", rows => rows.length),440);
    const detailUrl = page.url();
    const recoveryPage = await browser.newPage();
    await recoveryPage.setCacheEnabled(false);
    await recoveryPage.setRequestInterception(true);
    let libraryRequests = 0;
    recoveryPage.on("request", request => {
      if (request.url().endsWith("/vendor/d3-7.9.0.min.js") && ++libraryRequests === 1) {
        return request.abort();
      }
      return request.continue();
    });
    await recoveryPage.goto(detailUrl);
    await recoveryPage.waitForSelector("#detail-tree svg.tree-path",{visible:true});
    assert.equal(libraryRequests,2);
    await recoveryPage.close();
    await page.goto(base + "/dashboard#theo-lo");
    await page.select('[name="scenario"]',"sandbox");
    await page.$eval('[name="count"]', input => { input.value = "48"; });
    await page.click("#run-batch");
    await page.waitForFunction(() => document.querySelector("#batch-status").textContent.includes("Hoàn tất"),{timeout:120000});
    const cases = await page.$$eval("#batch-rows td span", nodes => nodes.map(node=>node.textContent));
    assert.equal(new Set(cases).size,48);
    const decisions = await page.$$eval("#batch-rows td:nth-child(3)", cells => cells.map(cell => cell.textContent));
    for (const label of ["Duyệt","Yêu cầu OTP","Chặn bởi mô hình"]) {
      assert.equal(decisions.filter(decision => decision === label).length,16,label);
    }
    assert.deepEqual(errors, []);
    console.log("48 sandbox rows, 16 per action. Graph redraw, D3 load recovery and responsive widths passed.",detailUrl);
  } finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
