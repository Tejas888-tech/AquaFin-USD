// Run with node tests/investment.cjs from the site directory. No npm install.
'use strict';
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const assert=require('node:assert/strict');
require('../investment/economics.js');
require('../investment/report.js');
const html=readFileSync(join(__dirname,'../index.html'),'utf8');
const {config:A,entries}=JSON.parse(html.split('id="resort">')[1].split('</script>')[0]);
const {inventory,compute,ledger,cases}=AquaFinEconomics;
const inv=inventory(entries);
const base={n:A.villas,solar:true,ai:true,fleet:true,villaOcc:A.occupancy,berthOcc:.8,climate:0,breakers:true};
const run=(s={})=>compute(A,inv,{...base,...s});
const approx=(a,b)=>assert.ok(Math.abs(a-b)<1e-5,a+' differs from '+b);
const winter=run();
assert.equal(inv.length,68);
assert.equal(new Set(inv.map(row=>row.id)).size,inv.length);
assert.equal(winter.rows.filter(u=>u.water).length,10);
assert.equal(winter.rows.filter(u=>u.berth).length,36);
assert.equal(inv.find(u=>u.id==='B-05').yacht,'Yacht_05');
assert.equal(inv.find(u=>u.id==='V-03').key,'FlagshipBase');
approx(winter.revenue,351101360);
approx(winter.capex,1177400000);
approx(winter.utilities,25497438.208);
approx(winter.net,170484281.408);
approx(run({villaOcc:0}).berthRevenue,winter.berthRevenue);
approx(run({berthOcc:0}).villaRevenue,winter.villaRevenue);
for(let n=8;n<=32;n++)assert.equal(run({n}).rows.length,n+36);

const flags=[false,true];
let count=0;
for(const n of [8,24,32])for(const villaOcc of [0,.78,1])for(const berthOcc of [0,.8,1])
for(const solar of flags)for(const ai of flags)for(const fleet of flags)for(const breakers of flags){
 const inputs={...base,n,villaOcc,berthOcc,solar,ai,fleet,breakers};
 const tests=cases.map((_,climate)=>run({...inputs,climate}));
 const [normal,heat,shamal]=tests;
 const other=run({...inputs,climate:2,breakers:!breakers});
 approx(heat.eventRT,1.48*normal.eventRT);
 approx(heat.eventRT,run({...inputs,climate:1,solar:!solar}).eventRT);
 assert.ok(heat.power>normal.power&&shamal.power<normal.power);
 assert.equal(heat.avoided>0,ai);
 assert.ok(shamal.risk>normal.risk);
 assert.equal(shamal.risk<other.risk,breakers);
 assert.equal(shamal.allowance<other.allowance,breakers);
 assert.equal(shamal.net>other.net,breakers);
 for(const [climate,K] of tests.entries()){
  count++;
  assert.equal(K.rows.length,n+36);
  approx(K.rows.reduce((a,u)=>a+u.gross,0)+A.towerSales,K.revenue);
  approx(K.rows.reduce((a,u)=>a+u.repair,0),K.allowance);
  approx(K.capex,K.allocation.reduce((a,b)=>a+b,0));
  approx(K.net,K.revenue-K.other-K.dewa-K.facilities+K.savings+K.credits-K.allowance);
  for(const u of K.rows){
   assert.ok(u.risk>=0&&u.risk<=100);
   approx(u.net,u.gross-u.expenses);
   approx(u.yieldPct,100*u.net/u.price);
   if(!u.occ)assert.ok(u.net<0&&u.years===null);
  }
  if(!solar||!ai||!fleet||!breakers||villaOcc!==berthOcc)continue;
  const d={K,tests,other,A,S:{...inputs,climate},lines:ledger(K),buckets:['Towers','Villas','Microgrid','Marina'],
   selected:'B-36',list:['V-08','V-03','B-14'],date:'2026-12-30'};
  const csv=AquaFinReport.csv(d),pdf=Buffer.from(AquaFinReport.pdf(d)).toString('latin1');
  assert.ok(!/NaN|undefined|Infinity/.test(csv+pdf));
  assert.equal(csv.match(/^"[VB]-\d\d",/gm).length,n+36);
  assert.equal(pdf.match(/\/Type \/Page /g).length,n>24?8:7);
  const xref=Number(pdf.match(/startxref\s+(\d+)/)[1]);
  assert.equal(pdf.slice(xref,xref+4),'xref');
  for(const id of [...d.list,d.selected])assert.ok(pdf.includes(id)&&csv.includes(id));
 }
}
console.log('Passed',count,'scenario combinations, inventory checks and PDF/CSV fixtures.');
