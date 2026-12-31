/* Scenario calculations in AED. No inventory, utility or insurance service is queried.
   The 24-villa winter case reproduces the original AquaFin underwriting exactly. */
(function(root){
'use strict';
const cases=[
 {name:'Normal Winter Peak (24°C)',short:'Winter',days:0,sun:1,cellDelta:0,cooling:1,crest:0},
 {name:'Dubai Peak Summer Heatwave (48°C)',short:'Heatwave',days:30,sun:1.18,cellDelta:23,cooling:1.48,crest:0},
 {name:'Shamal Storm Surge & High-Tide Test (+1.8 m swell)',short:'Shamal',days:7,sun:.70,cellDelta:0,cooling:1.05,crest:1.8}
];
const id=(letter,i)=>letter+'-'+String(i).padStart(2,'0');
function inventory(entries){
 const slots=[],vessels=new Map();
 for(const [,name,key] of entries)if(key==='Yacht'||key==='Superyacht')vessels.set(+name.slice(-2),name);
 for(const [,name,key,pos,yaw] of entries){
  const berth=key==='Berth',i=+name.slice(-2);
  if(!berth&&!/^Villa_\d+$/.test(name))continue;
  const water=key==='WaterVilla',signature=key==='FlagshipBase',outer=berth&&pos[1]<0;
  // Transparent price bands by typology, end positions and orientation.
  const premium=berth?(Math.abs(pos[0])>70?300000:0):Math.round(Math.abs(yaw)/30)*250000;
  const price=berth?(i===5?5400000:3700000+premium+(outer?200000:0)):
    signature?33500000:(water?27750000:26000000)+premium;
  const exposure=berth?(outer?1:.76):water?.91:(Math.abs(yaw)>85?.69:.58);
  const type=berth?(i===5?'Superyacht berth':'Yacht berth'):signature?'Signature villa':water?'Overwater villa':'Beachfront villa';
  slots.push({id:id(berth?'B':'V',i),i,type,key,name,pos,yaw,berth,water,price,exposure,
    yacht:berth?vessels.get(i):undefined,center:berth?[pos[0],pos[1]-(i===5?18:14),2.5]:[pos[0],pos[1],4.6]});
 }
 return slots.sort((a,b)=>Number(a.berth)-Number(b.berth)||a.i-b.i);
}
function compute(A,inventory,s) {
 const {n,solar,ai,fleet,climate,breakers,villaOcc,berthOcc}=s;
 const weather=cases[climate],heat=climate===1,storm=climate===2;
 const days=weather.days,weight=days/A.days,solarFactor=weather.sun*(1-.004*weather.cellDelta);
 const protection=storm&&breakers?.42:1;
 const units=inventory.filter(u=>u.berth||u.i<=n);
 const berthCount=units.length-n,berthRate=A.marinaSales/(berthCount*A.days*.8);
 const allocation=[A.towerCost,n*(A.villaCost+(solar?A.canopyCost:0)),
   A.plantCost+(solar?A.solarCost:0)+(ai?A.aiCost:0),A.marinaCost+(fleet?A.fleetCost:0)];
 const capex=allocation.reduce((a,b)=>a+b,0);
 const coverage=solar?A.solarCoverage:A.baseCoverage;
 const peak=(A.farmKw+A.towerKw+n*A.canopyKw)*coverage/A.solarCoverage;
 const score=A.guestBase+(fleet?A.guestGain:0);
 const esg=55+(solar?20:0)+(ai?12:0)+(fleet?7:0);
 const credits=solar?A.carbon:0,uplift=capex*((solar?A.solarUplift:0)+(ai?A.aiUplift:0));
 const efficiency=ai?A.wasteShare*A.aiSaving:0;
 const riskFor=e=>Math.round(Math.min(100,8+12*e+(heat?(ai?12:23):storm?78*e*protection:0)));
 // Apply changes only to the affected days. PV offsets an amount of energy,
 // not a constant fraction of a larger summer cooling bill.
 function energy(base) {
  const b=base*(1-A.recovery)*A.coolingShare;
  const dewa=base*(1+A.coolingShare*(weather.cooling-1)*weight);
  const recovered=dewa*A.recovery,cooling=b*(1+(weather.cooling-1)*weight);
  const pv=solar?b*A.solarSaving*(1+(solarFactor-1)*weight):0;
  const smart=(dewa-recovered-pv)*efficiency;
  const utilities=recovered+pv+smart,load=(cooling-pv)*(1-efficiency);
  const eventCost=b*(weather.cooling-(solar?A.solarSaving*solarFactor:0));
  // PV offsets purchased electricity. It cannot lower the physical heat load.
  const eventRT=b*weather.cooling/A.coolingCostPerKwh/(A.days*24)*A.cop/3.517*1.15;
  return {dewa,recovered,cooling,pv,smart,utilities,load,kwh:load/A.coolingCostPerKwh,
    eventRT:eventRT*(1-efficiency),manualRT:eventRT,avoided:eventCost*efficiency*(days||1)/A.days};
 }
 const utilityBase=(amount,occ,normal)=>amount*(.6+.4*occ/normal);
 const villaBill=utilityBase(A.villaBill,villaOcc,A.occupancy);
 const berthBill=utilityBase(A.marinaBill,berthOcc,.8)/berthCount;
 const totals=energy(A.towerBill+A.plantBill+villaBill*n+berthBill*berthCount);
 const villaEnergy=energy(villaBill),berthEnergy=energy(berthBill);
 let villaRevenue=0,berthRevenue=0,allowance=0,exposure=0,lostRevenue=0;
 const rows=units.map(u=>{
  const occ=u.berth?berthOcc:villaOcc,rate=u.berth?berthRate:A.adr;
  const closed=storm?days*u.exposure*protection:0;
  const gross=rate*occ*(A.days-closed),lost=rate*occ*closed;
  const repair=storm?.003*u.exposure*protection*(u.berth?A.marinaCost/berthCount:A.villaCost):0;
  if(u.berth)berthRevenue+=gross;else villaRevenue+=gross;
  lostRevenue+=lost;allowance+=repair;exposure+=u.exposure;
  const bill=u.berth?berthEnergy:villaEnergy;
  const opex=gross*A.otherCostShare+(u.berth?A.fixedFacilities*.08/berthCount:A.villaFacilities)*(1-(fleet?A.fleetSaving:0))
     +bill.dewa-bill.utilities+repair;
  // Buyer view is an alternative to project ownership. Never add it to resort revenue.
  const operator=Math.max(0,gross-opex)*(u.berth?.15:.47),expenses=opex+operator;
  const net=gross-expenses;
  return {...u,occ,rate,gross,expenses,operator,net,repair,closed,solarSaving:bill.pv,
   yieldPct:100*net/u.price,years:net>0?u.price/net:null,risk:riskFor(u.exposure)};
 });
 const risk=riskFor(exposure/units.length);
 const facilities=A.fixedFacilities+n*A.villaFacilities,logistics=fleet?facilities*A.fleetSaving:0;
 const revenue=A.towerSales+villaRevenue+berthRevenue,other=revenue*A.otherCostShare;
 const savings=totals.utilities+logistics;
 const net=revenue-other-totals.dewa-facilities+savings+credits-allowance;
 return {...totals,capex,facilities,logistics,revenue,credits,savings,other,net,years:net>0?capex/net:Infinity,
  uplift,coverage,score,allocation,esg,peak,risk,allowance,lostRevenue,villaRevenue,berthRevenue,berthRate,
  weather,solarFactor,power:peak*.783*solarFactor,rows,breakers:storm&&breakers};
}
function ledger(K){
 return [
 ['Total development CapEx',K.capex],['Annual hospitality revenue',K.revenue],
 ['Annual DEWA baseline',K.dewa],['Base recovery savings',K.recovered],['Solar cooling savings',K.pv],['AI utility savings',K.smart],
 ['Annual DEWA savings',K.utilities],['Annual facility baseline',K.facilities],['Fleet savings',K.logistics],
 ['Annual DEWA & OpEx savings',K.savings],['Other operating costs',K.other],
 ['Event repair allowance',K.allowance],
 ['Annual carbon credits',K.credits],['Annual net operating cash flow',K.net],
 ['Green financing valuation uplift',K.uplift],['Net payback period',K.years,'years']
 ];
}
root.AquaFinEconomics={compute,inventory,cases,ledger};
})(globalThis);
