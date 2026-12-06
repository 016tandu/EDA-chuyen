const assert = require("node:assert/strict");
const {randomUUID} = require("node:crypto");
const {puppeteerModule} = require("./check_test_transactions_ui.cjs");

async function main() {
  const base = process.argv[2] || "http://127.0.0.1:8000";
  const browser = await puppeteerModule().launch({
    executablePath:process.env.CHROME_PATH || "C:/Program Files/Google/Chrome/Application/chrome.exe",
    headless:true
  });
  try {
    const page = await browser.newPage(), errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.emulateMediaFeatures([{name:"prefers-color-scheme",value:"dark"}]);
    await page.evaluateOnNewDocument(()=>localStorage.setItem("analytics-theme","dark"));
    await page.goto(base+"/dashboard#theo-lo");
    await page.$eval('[name="count"]', n => { n.value = "48"; });
    await page.click("#run-batch");
    await page.waitForFunction(()=>document.querySelector("#batch-status").textContent.includes("48/48") &&
      document.querySelector("#batch-status").textContent.includes("Hoàn tất"),{timeout:120000});
    await page.click("#batch-overview");
    await page.waitForSelector("#trend svg");
    assert.ok(await page.$('#portal-navigation a[href="/analytics"][aria-current="page"]'));
    assert.equal(await page.evaluate(()=>document.documentElement.dataset.theme),"light");
    assert.equal(await page.$("#theme"),null);
    assert.equal(await page.$eval("#metrics a strong",el=>el.textContent),"48");
    const overview = page.url();
    const otp = '#metrics a[href*="decision=STEP_UP_2FA"]';
    assert.equal(await page.$eval(otp+" small",el=>el.textContent),"16 giao dịch");
    await page.click(otp);
    await page.waitForFunction(()=>document.querySelectorAll("#rows tr").length === 16);
    const csv = await page.$eval("#csv",async a=>(await fetch(a.href)).text());
    assert.equal(csv.trim().split("\n").length,17);
    await page.click("#rows tr a");
    await page.waitForSelector("#detail-tree svg",{visible:true});
    assert.equal(await page.evaluate(()=>document.documentElement.dataset.theme),"light");
    assert.ok(await page.$eval("#summary-decision",el=>el.textContent.includes("OTP")));
    await page.select("#tree-choice","1");
    await page.waitForFunction(()=>document.querySelector("#detail-tree figcaption")?.textContent.startsWith("Cây quyết định 2 /"));
    const detail = page.url();
    await page.click(".back-link");
    await page.waitForFunction(()=>document.querySelectorAll("#rows tr").length === 16);
    assert.equal(new URL(page.url()).searchParams.get("decision"),"STEP_UP_2FA");
    await page.goto(overview);
    await page.setViewport({width:390,height:844});
    await page.waitForSelector("#trend svg");
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.equal(await page.$eval("#navigation-toggle",el=>el.getAttribute("aria-expanded")),"false");
    await page.click("#navigation-toggle");
    assert.equal(await page.$eval("#navigation-toggle",el=>el.getAttribute("aria-expanded")),"true");
    await page.keyboard.press("Escape");
    assert.equal(await page.$eval("#navigation-toggle",el=>el.getAttribute("aria-expanded")),"false");
    const liveBatch = randomUUID();
    await page.goto(base+"/analytics/transactions?batch_id="+liveBatch);
    await page.waitForSelector("#empty",{visible:true});
    await page.click("#pause-updates");
    assert.equal(await page.$eval("#pause-updates",e=>e.getAttribute("aria-pressed")),"true");
    let refreshCalls = 0;
    page.on("request",request=>{ if (request.url().includes("/api/v1/analytics/transactions?")) refreshCalls++; });
    const producer = await browser.newPage();
    await producer.goto(base+"/dashboard");
    const code = await producer.evaluate(async batch_id => (await fetch("/api/v1/simulation/triage",{
      method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({source_id:3482910,batch_id})
    })).status,liveBatch);
    assert.equal(code,200);
    await new Promise(resolve=>setTimeout(resolve,5500));
    assert.equal(refreshCalls,0);
    assert.equal(await page.$$eval("#rows tr",rows=>rows.length),0);
    await page.bringToFront();
    await page.click("#pause-updates");
    await page.waitForSelector("#rows tr a",{timeout:12000});
    await producer.close();
    await page.setRequestInterception(true);
    let fail = true;
    page.on("request",request=>{
      if (fail && request.url().includes("/api/v1/analytics/")) return request.abort();
      return request.continue();
    });
    await page.click("#refresh-now");
    await page.waitForSelector("#refresh-error",{visible:true});
    assert.equal(await page.$$eval("#rows tr",rows=>rows.length),1);
    fail = false;
    await page.click("#retry");
    await page.waitForSelector("#refresh-error",{hidden:true});
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({overview,detail,transactions:48,otp:16,csvRows:16}));
  } finally { await browser.close(); }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
