import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {loadEvidence} from "../src/evidence.ts";
import report from "../src/evidence-v1.json" with {type:"json"};
import study from "../src/study.json" with {type:"json"};

const site = {runtime:"amplify",api:"https://darwin-agent-api.vercel.app"};
const enabled = {...site,evidence:"v1"};

test("the public build stays bundled until explicit activation",async t=>{
  const fetch=t.mock.method(globalThis,"fetch",()=>{throw Error("unexpected request")});
  for (const config of [site,{}, {...enabled,runtime:"local"}, {...enabled,api:"http://localhost"}])
    assert.equal((await loadEvidence(config)).source,"Bundled");
  assert.equal(fetch.mock.callCount(),0);
});

test("activated v1 uses a credential-free GET and rejects incompatible snapshots",async t=>{
  let response;
  t.mock.method(globalThis,"fetch",(url,init)=>{
    assert.equal(url,site.api+"/evidence/v1");
    assert.equal(init.credentials,"omit");
    assert.equal(init.headers,undefined);
    assert.equal(init.method??"GET","GET");
    if (!response) throw Error("offline");
    return response;
  });
  response=Response.json(Object.fromEntries(Object.entries(report).reverse()));
  assert.equal((await loadEvidence(enabled)).source,"API");
  for (response of [null,new Response("bad json"),Response.json(report,{status:403}),
    ...[{version:2},{mode:"live"},{official:true},{trials:[]},{sources:{}}].map(change=>Response.json({...report,...change}))]){
    assert.deepEqual(await loadEvidence(enabled),{source:"Bundled",report});
  }
});

test("the recorded scorecard reconciles with seed 11 and the archive",()=>{
  assert.deepEqual([report.version,report.mode,report.official],[1,"recorded",false]);
  const raw=readFileSync(new URL("../../evidence/paired.json.gz",import.meta.url));
  assert.equal(createHash("sha256").update(raw).digest("hex"),report.sources["paired.json.gz"].sha256);
  assert.equal(report.trials.length,18);
  assert.equal(new Set(report.trials.map(t=>t.arm+t.seed)).size,18);
  const row=report.trials.find(t=>t.arm==="darwin"&&t.seed===study.seed);
  assert.equal(row.blocked,study.blocked.length>0);
  for (const [score,rows] of [[row.development,study.dev],[row.reserved,study.hold]]) {
    assert.equal(score.total,rows.length);
    assert.equal(score.candidate,rows.filter(x=>x.passed).length);
    assert.equal(score.baseline,rows.filter(x=>x.expected===x.before).length);
    assert.equal(score.regressions,rows.filter(x=>!x.passed&&x.expected===x.before).length);
    assert.equal(score.fixes,rows.filter(x=>x.passed&&x.expected!==x.before).length);
  }
});

test("hosted controls, local demos and replay stay distinct",()=>{
  assert.deepEqual(report.future_agi.native_controls.map(c=>[c.expected,c.observed,c.verified]),[["Passed","Passed",true],["Failed","Failed",true]]);
  assert.equal(report.future_agi.local_equals_demos.length,2);
  assert.equal(report.replay.new_calls,0);
  const fixed=report.replay.arms.find(r=>r.arm==="fixed");
  for(const r of report.replay.arms)
    assert.equal(r.savings_pct,Number((100*(1-r.calls_with_history/fixed.logical_calls)).toFixed(2)));
  assert.deepEqual(report.domains.map(d=>[d.scores.fixes,d.scores.regressions]),[[2,0],[0,0],[0,2]]);
});
