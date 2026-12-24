// SPDX-License-Identifier: LicenseRef-RRSAL-1.0
// JavaScript form serialization with a minimal DOM fixture. Not a browser UI test.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert/strict');
const {execFileSync}=require('child_process');
const root=path.resolve(__dirname,'../..');
fs.mkdirSync(path.join(root,'workplace/real-devices/validation'),{recursive:true});
const html=fs.readFileSync(path.join(root,'docs/real-devices/player-form.html'),'utf8');
const js=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const catalog=JSON.parse(fs.readFileSync(path.join(root,'tools/real_devices/cases.json'),'utf8'));
const nodes={};
const context=vm.createContext({document:{getElementById:id=>nodes[id]},Date,Error,Uint8Array,crypto:require('crypto').webcrypto});
// Only load pure collection helpers, excluding event binding and DOM render.
vm.runInContext(js.slice(0,js.indexOf("el('platform').addEventListener")),context);
const checks=[];function ok(name){checks.push({name,status:'pass'})}
function setup(p){
  for(const k of Object.keys(nodes))delete nodes[k];
  for(const k of ['label','digest','commit','mode','kind','model','os','arch','ime','tester','physical','notes'])nodes[k]={value:'',checked:false};
  nodes.commit.value='ae6e234e4eeed5f402b839a79db6f723a1c5ab55';nodes.mode.value='public';nodes.kind.value='unknown';
  for(const c of catalog.cases.filter(c=>c.platforms.includes(p))){
    nodes['status-'+c.id]={value:'not_run',closest:()=>({dataset:{observedAt:'2026-12-24T00:00:00Z'}})};
    nodes['obs-'+c.id]={value:''};nodes['evidence-'+c.id]={value:''};
  }
  vm.runInContext(`currentPlatform=${JSON.stringify(p)};runId=freshId();createdAt=new Date().toISOString();`,context);
}
const collect=()=>JSON.parse(JSON.stringify(vm.runInContext('collect()',context)));
for(const p of ['windows','macos','android']){
  setup(p);const r=collect();assert(r.manual.every(c=>c.status==='not_run'));assert.equal(r.automatic.length,0);
  const f=path.join(root,'workplace/real-devices/validation',`form-${p}-not-run.json`);fs.writeFileSync(f,JSON.stringify(r,null,2)+'\n');
  const result=JSON.parse(execFileSync(process.env.PYTHON||'python3',[path.join(root,'tools/real_devices/acceptance.py'),'validate',f],{encoding:'utf8'}));
  assert.equal(result.result,'incomplete');ok(`${p} blank export accepted by CLI as incomplete`);
}
setup('windows');nodes['status-launch'].value='pass';assert.throws(collect,/請填實際觀察/);ok('Pass without observation rejected');
nodes['obs-launch'].value='synthetic only';nodes['evidence-launch'].value='/private/save.IMG';assert.throws(collect,/中性編號/);ok('Private evidence path rejected');
setup('android');nodes['status-ime_unsupported'].value='not_applicable';nodes['obs-ime_unsupported'].value='arbitrary';assert.throws(collect,/理由必須/);ok('Incorrect N/A reason rejected');
nodes['obs-ime_unsupported'].value='spec016:no-system-ime';assert.equal(collect().manual.find(x=>x.id==='ime_unsupported').status,'not_applicable');ok('Android limitation remains N/A');
setup('macos');nodes.physical.checked=true;assert.throws(collect,/實機聲明需要/);ok('Missing physical metadata rejected');
setup('windows');nodes.digest.value='bad';assert.throws(collect,/SHA-256/);ok('Malformed hash rejected');
setup('windows');nodes.commit.value='short';assert.throws(collect,/commit/);ok('Short commit rejected');
setup('windows');nodes['obs-launch'].value='claimed result';assert.throws(collect,/未執行/);ok('Not-run observations rejected');
assert(!/\b(fetch|XMLHttpRequest|WebSocket)\s*\(/.test(js));assert(html.includes("connect-src 'none'"));ok('No network API call in shipped script; CSP disables connections');
fs.writeFileSync(path.join(root,'workplace/real-devices/validation','form-logic-tests.json'),JSON.stringify({scope:'Node VM with synthetic DOM; no browser render, no device/game',checks},null,2)+'\n');
console.log(`${checks.length} form logic checks passed`);
