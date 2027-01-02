import { chromium } from "playwright";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
mkdirSync("shots",{recursive:true});
const browser=await chromium.launch();
try {
  for(const [device,width,height] of [["desktop",1440,900],["mobile",390,844]]){
    const p=await browser.newPage({viewport:{width,height},isMobile:device==="mobile"});
    const errors=[];
    const requests=[];
    p.on("request",r=>{if(/evidence\/v1|\/api\/runs|\/run$/.test(r.url()))requests.push(r.url())});
    p.on("pageerror",e=>errors.push(e.message));
    p.setDefaultTimeout(8000);
    const root="http://127.0.0.1:5298/";
    async function shot(name){
      await p.evaluate(()=>document.fonts.ready);
      await p.screenshot({path:"shots/"+device+"-"+name+".png", fullPage:true,animations:"disabled"});
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),name+" overflow");
    }
    await p.goto(root);
    await p.getByRole("link",{name:"Start Judge Mode"}).click();
    await p.getByRole("button",{name:"Pause"}).click();
    for (const [i,label] of ["6 / 18","budget","15 / 18","quantiles","Release blocked"].entries()){
      if(i)await p.getByRole("button",{name:/Next/}).click();
      await p.locator(".readout").getByText(label,{exact:i===0||i===2}).first().waitFor();
      await shot("step"+(i+1));
    }
    await p.getByText("Compare costs",{exact:false}).click();
    await p.locator(".costLine").first().waitFor();
    for(const [i,label] of ["Accuracy","Regressions","Tokens","Logical calls","Efficiency","Fixes","Ledger ms"].entries()){
      await p.getByRole("button",{name:label,exact:true}).click();
      assert.equal(await p.locator(".costLine").count(),6);
      await shot("metric"+i);
    }
    const study=p.locator(".filters select").first();
    for(const seed of ["11","23","41"]){
      await p.getByRole("combobox",{name:"Seed",exact:true}).selectOption(seed);
      await p.getByRole("combobox",{name:"Split",exact:true}).selectOption("reserved");
      assert.match(await p.locator(".evidencePair").innerText(),/3 \/ 7/);
      await p.getByRole("combobox",{name:"Split",exact:true}).selectOption("development");
    }
    await study.selectOption("2");
    assert.equal(await p.locator(".evidencePair").count(),3);
    await shot("domains");
    await study.selectOption("3");
    assert.match(await p.locator(".costLine").last().innerText(),/7\.21%/);
    await shot("budget");
    await study.selectOption("1");
    await p.getByRole("button",{name:"Tokens",exact:true}).click();
    assert.deepEqual(await p.locator(".costLine strong").allTextContents(),["9,570","9,695"]);
    await shot("repair");
    await p.locator('.costs a[href="#/lab/evidence"]').click();
    await p.getByText("Hosted Equals controls").waitFor();
    assert.equal(await p.locator(".controls article").count(),2);
    assert.match(await p.locator(".controls").textContent(),/Expected Failed · Observed Failed/);
    await p.locator(".receipts summary").first().click();
    await shot("controls");
    assert.deepEqual(requests,[]);
    for(const id of ["overview","experiments","genome","evolution","twin-test","lineage","extinction","autopsy","regressions","memory","champion","models","settings"]){
      await p.goto(root+"#/lab/"+id);
      await p.locator('aside a[aria-current][href="#/lab/'+id+'"]').waitFor({state:"attached"});
      assert.equal(await p.locator('a[href*="onrender.com"]').count(),Number(id==="settings"));
    }
    await p.emulateMedia({reducedMotion:"reduce"});
    await p.goto(root+"#/judge");
    await p.getByRole("button",{name:"Play",exact:true}).waitFor();
    assert.deepEqual(errors,[]);
    console.log(device,"passed");
    await p.close();
  }
} finally { await browser.close() }
