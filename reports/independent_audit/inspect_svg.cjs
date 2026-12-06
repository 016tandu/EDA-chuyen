const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {puppeteerModule} = require('../../scripts/check_test_transactions_ui.cjs');
(async()=>{
  const browser=await puppeteerModule().launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
  const root=path.resolve('reports/thesis_evidence_verified');
  const out=path.resolve('reports/independent_audit/visual');
  fs.mkdirSync(out,{recursive:true});
  const files=fs.readdirSync(root).filter(x=>x.endsWith('.svg')).map(x=>path.join(root,x));
  files.push(path.join(root,'rerendered','7b.svg'));
  const results=[];
  try {
    for(const file of files){
      const page=await browser.newPage();
      await page.setViewport({width:1000,height:900,deviceScaleFactor:1});
      await page.goto(pathToFileURL(file).href);
      await page.evaluate(()=>{const svg=document.documentElement;const v=svg.viewBox.baseVal;svg.style.width='605px';svg.style.height=(605*v.height/v.width)+'px';});
      const svg=await page.$('svg');
      const name=path.basename(path.dirname(file))+'_'+path.basename(file,'.svg')+'_svg.png';
      await svg.screenshot({path:path.join(out,name)});
      results.push({file,screenshot:name,box:await svg.boundingBox()});
      await page.close();
    }
    fs.writeFileSync(path.resolve('reports/independent_audit/SVG_RENDER_RESULTS.json'),JSON.stringify(results,null,2));
    console.log(JSON.stringify(results));
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
