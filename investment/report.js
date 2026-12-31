/* Local PDF/CSV export from one immutable scenario snapshot. Vector pages with
   standard PDF fonts keep text searchable and work from file:// without a service. */
(function(root){
'use strict';
const money=n=>Math.round(n).toLocaleString('en-US'),pct=v=>Math.round(v*100)+'%',
 M=n=>(n/1e6).toFixed(2)+'M',fixed=n=>Number.isFinite(n)?n.toFixed(2):'N/A',flag=v=>v?'On':'Off';
const allIds=d=>[...new Set([...d.list,d.selected].filter(Boolean))];
function terms(d){
 const {A}=d;
 return [
  ['Basis','Illustrative Dubai Harbour concept in AED. Prices, occupancy, tariffs, weather and protection are assumptions. Confirm tenure, title, climate studies, insurer terms and costs before making a decision. No insurance rating or visa decision is provided.'],
  ['Rent and occupancy','Villas use AED '+money(A.adr)+' per night. Berth rent is AED '+fixed(d.K.berthRate)+' per day, based on AED 26M at 80% occupancy. Both use occupied days after closures. Berth income excludes vessel charter. Hotel sales stay at AED 129M.'],
  ['Utility costs','60% of the per-unit bill stays fixed. The remaining 40% follows occupancy relative to 78% for villas and 80% for berths. Winter recovery offsets 30% of the gross bill. Cooling is 70% of baseline use. AED '+fixed(A.coolingCostPerKwh)+'/kWh is a planning rate. Actual DEWA bills use monthly slabs and surcharges.'],
  ['Cooling and solar','The solar upgrade offsets 34% of baseline cooling and adds AED 1.2M in credits. AI removes 24% of a 45% waste share after solar. Scenario power uses 78.3% of nominal capacity times the solar factor. Thermal demand before PV uses COP 4.65 and a 1.15 load factor.'],
  ['Heatwave','30 days at 48 C raise affected cooling demand by 48%. An 18% irradiance gain is derated by 0.4% per degree for a 23 C cell temperature rise. Solar output factor is 1.07144. The rest of the year remains at baseline.'],
  ['Shamal','Seven days of disruption, cooling +5%, solar output -30%. Offshore crest is 0.9 m mean anomaly plus 0.9 m wave amplitude. Closure days equal 7 times exposure. Repair allowance is 0.3% of base villa or berth construction cost times exposure. These are simulated costs.'],
  ['Exposure and protection','Exposure is 0.58 or 0.69 for beach villas by orientation, 0.91 over water and 0.76 or 1.00 for inner or outer berths. Active breakers multiply storm exposure by 0.42. Their installation cost is excluded. A coastal survey and hydraulic model are required for design.'],
  ['Insurance and asset risk','Higher means greater risk. Score = 8 + 12 times base exposure, plus 12 for heat with AI or 23 without it, or 78 times residual exposure in a storm. Rounded and capped at 100. Portfolio uses mean exposure. Low below 30, high from 55.'],
  ['Operating costs','Other costs are 38% of revenue. Fleet saves 30% of facilities. Unit facilities are AED 420,000 per villa and 8% of AED 26M split across 36 berths. Individual solar savings are already deducted from costs. The price schedule uses illustrative premiums by unit type and position.'],
  ['Owner return','After costs, the operator retains 47% of positive villa surplus or 15% for berths. Owner yield is net income divided by price. Unit payback uses price, project payback uses CapEx. Buyer returns are separate from project cash flow. No tax, financing, discounting or appreciation.'],
  ['Eligibility','Only qualifying real estate may support an investor Golden Visa application. Verify ownership and documents with Dubai Land Department. No berth eligibility is assumed. No offer, reservation or investment advice.']
 ];
}
function csv(d){
 const {S,K,tests,other,A,lines,buckets}=d;
 const ids=allIds(d);
 const rows=[
  ['AquaFin-USD','Feasibility and climate resilience',d.date],['Illustrative scenario','Value','Unit'],
  ['Climate',K.weather.name],['Affected days',K.weather.days],['High-water crest',K.weather.crest,'m'],['Smart breakers in Shamal case',flag(S.breakers)],
  ['Villas',S.n],['Beachfront',K.rows.filter(u=>!u.berth&&!u.water).length],['Overwater',K.rows.filter(u=>u.water).length],
  ['Berths',36],['Villa occupancy',pct(S.villaOcc)],['Berth occupancy',pct(S.berthOcc)],
  ['ADR',A.adr,'AED'],['Berth rate',fixed(K.berthRate),'AED/day'],['Villa revenue',fixed(K.villaRevenue),'AED'],
  ['Marina rent',fixed(K.berthRevenue),'AED'],['Hotel revenue',A.towerSales,'AED'],['Solar upgrade',flag(S.solar)],
  ['Smart cooling',flag(S.ai)],['Fleet',flag(S.fleet)],['Guest experience',K.score,'/100'],['ESG index',K.esg,'/100'],
  ['Solar coverage',K.coverage,'%'],['Installed capacity',fixed(K.peak),'kWp'],['Cooling cost assumption',A.coolingCostPerKwh,'AED/kWh'],
  ['Grid electricity for cooling',fixed(K.kwh),'kWh'],['District cooling cost',fixed(K.load),'AED'],
  ...buckets.map((key,i)=>[key+' CapEx',fixed(K.allocation[i]),'AED']),
  ...lines.map(([key,v,unit])=>[key,fixed(v),unit||'AED']),
  [],['Climate case','Event days','Solar kW','Manual RT','Cooling RT','Annual grid cooling kWh','Annual DEWA savings AED','Lost rent AED','Repairs AED','Revenue AED','Net cash flow AED','Payback years','Insurance & asset risk /100','Breakers','AI avoided cooling AED per test or winter day'],
  ...[...tests,other].map(k=>[k.weather.short,k.weather.days,...[k.power,k.manualRT,k.eventRT,k.kwh,k.utilities,k.lostRevenue,k.allowance,k.revenue,k.net,k.years].map(fixed),k.risk,k.weather.crest?flag(k.breakers):'N/A',fixed(k.avoided)]),
  [],['Selected unit',d.selected||'None'],['Compare',...d.list],
  ['Unit','Type','Price AED','Occupancy','Daily rate AED','Rent AED','Expenses AED','Operator share in expenses AED','Repair in expenses AED','Owner income AED','Net yield %','Payback years','Solar savings AED','Risk /100','Closure days','Exposure','Comparison','Inspected','Golden Visa'],
  ...K.rows.map(u=>[u.id,u.type,u.price,pct(u.occ),...[u.rate,u.gross,u.expenses,u.operator,u.repair,u.net,u.yieldPct,u.years,u.solarSaving].map(fixed),u.risk,fixed(u.closed),u.exposure,d.list.includes(u.id)?'Yes':'',u.id===d.selected?'Yes':'',u.berth?'Not assumed':'Verification required']),
  [],['Selected units by scenario','ID','Yield %','Owner income AED','Risk /100'],
  ...tests.flatMap(k=>k.rows.filter(u=>ids.includes(u.id)).map(u=>[k.weather.short,u.id,fixed(u.yieldPct),fixed(u.net),u.risk])),
  [],...terms(d)
 ];
 return '\ufeff'+rows.map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n');
}
// A4 pages in points, top-left layout coordinates, ASCII PDF content streams.
function pdf(d){
 const {S,K,tests,other,A,buckets}=d,pages=[];
 const selected=allIds(d).map(id=>K.rows.find(r=>r.id===id)).filter(Boolean);
 const navy='102b3c',jade='08694f',ink='173548',grey='445f70',mint='e4f4ee',pale='f3f7f7',white='ffffff',gold='f8d795';
 const clean=v=>String(v).replace(/°/g,' deg ').replace(/[−–—]/g,'-').replace(/[^ -~]/g,' ');
 const rgb=c=>c.match(/../g).map(x=>(parseInt(x,16)/255).toFixed(3)).join(' ');
 const width=s=>[...clean(s)].reduce((a,c)=>a+('il .,\'!|:;'.includes(c)?.264:'%@WMmw'.includes(c)?.851:'frt()1'.includes(c)?.39:'ABCDEFGHJKLMNOPQRSTUVWXYZ'.includes(c)?.68:.552),0);
 let commands;
 const draw=s=>commands.push(s);
 function box(x,y,w,h,color){draw(rgb(color)+' rg '+x+' '+(842-y-h)+' '+w+' '+h+' re f')}
 function label(x,y,v,size=10,color=ink,bold=false,max=514){
  const str=clean(v);size=Math.min(size,max/(width(str)*(bold?1.045:1)||1));
  const safe=str.replace(/[\\()]/g,'\\$&');
  draw('BT /'+(bold?'B':'R')+' '+size.toFixed(2)+' Tf '+rgb(color)+' rg '+x+' '+(842-y)+' Td ('+safe+') Tj ET');
 }
 function paragraph(x,y,txt,w=510,size=9.6,step=13){
  let line='';
  for(const word of clean(txt).split(' ')){
   if(width(line+' '+word)*size>w-9){label(x,y,line,size,grey);line='';y+=step}
   line+=(line?' ':'')+word;
  }
  if(line)label(x,y,line,size,grey);
  return y+step;
 }
 function page(section,title,subtitle){
  commands=[];pages.push(commands);
  box(0,0,595,105,navy);box(0,105,595,3,'33b795');
  label(35,29,'AquaFin-USD    /    DUBAI HARBOUR',10,gold,true);
  label(430,29,section.toUpperCase(),9,'a5ecd5',true,130);
  label(35,64,title,23,white,true);label(35,88,subtitle,10,'cfdee3');
  box(35,798,525,1,'c5dbd7');
  label(35,816,'Illustrative scenario   /   '+d.date+'   /   AED   /   Verify all inputs before investment',8.5,grey);
  label(508,816,'AF   /   '+String(pages.length).padStart(2,'0'),9,jade,true);
 }
 function row(y,cols,vals,i,h=24,sz=9.6){
  const head=i===-1,accent=i===-2;
  if(head||accent||i%2===0)box(35,y,525,h,head?navy:accent?mint:pale);
  vals.forEach((v,j)=>label(cols[j],y+h*.66,v,sz,head?white:accent?jade:ink,head||accent||!j,(cols[j+1]||560)-cols[j]-6));
 }
 const summary=S.n+' villas at '+pct(S.villaOcc)+'   /   36 berths at '+pct(S.berthOcc)+'   /   Solar '+flag(S.solar)+'   /   AI '+flag(S.ai)+'   /   Fleet '+flag(S.fleet);
 page('01   /   OVERVIEW','Feasibility & climate resilience',summary);
 label(35,139,K.weather.name,15,ink,true);
 const stats=[['DEVELOPMENT COST',M(K.capex)],['NET CASH FLOW',M(K.net)],['PAYBACK',fixed(K.years)+' yrs'],['ASSET RISK',K.risk+' / 100']];
 stats.forEach(([key,v],i)=>{const x=35+133*i;box(x,154,126,58,i===1?mint:pale);
  label(x+8,171,key,8,grey,true,110);label(x+8,196,v,16,i===1?jade:navy,true,110)});
 label(35,242,'Annual performance by climate case',14,ink,true);
 const cols=[43,227,342,457];
 row(256,cols,['PROJECT METRIC','Winter','Heatwave','Shamal'],-1);
 const compare=[['Solar output (kW)',k=>money(k.power)],['Thermal load (RT)',k=>money(k.eventRT)],['Grid cooling (GWh)',k=>fixed(k.kwh/1e6)],
  ['DEWA savings',k=>M(k.utilities)],['Lost rent',k=>M(k.lostRevenue)],['Repair allowance',k=>M(k.allowance)],['Gross revenue',k=>M(k.revenue)],
  ['Net operating cash flow',k=>M(k.net)],['Payback (years)',k=>fixed(k.years)],['Insurance & asset risk',k=>k.risk+' / 100']];
 compare.forEach(([title,fn],i)=>row(280+24*i,cols,[title,...tests.map(fn)],i===7?-2:i));
 paragraph(36,540,'Power and cooling load show an illustrative test hour. Financial values and electricity use cover a year with the event applied only on affected days. The Shamal column assumes breakers '+flag(S.breakers).toLowerCase()+'.');
 const hot=tests[1],guard=S.breakers?tests[2]:other,unprotected=S.breakers?other:tests[2];
 label(35,589,'Heatwave   /   48 C',12,jade,true);
 paragraph(36,607,'Simulated cooling demand is '+money(hot.eventRT)+' RT versus '+money(hot.manualRT)+' RT without AI. Avoided cooling expense is AED '+money(hot.avoided)+' across 30 days with current settings. Power output reflects both solar irradiance and cell temperature.');
 label(35,661,'Shamal   /   +1.8 m offshore crest',12,jade,true);
 paragraph(36,679,'With breakers, risk is '+guard.risk+'/100 versus '+unprotected.risk+'/100 without. Modelled rent preserved is AED '+money(unprotected.lostRevenue-guard.lostRevenue)+'. Avoided repair expense is AED '+money(unprotected.allowance-guard.allowance)+'. Capital costs of additional coastal defences are excluded.');
 box(35,732,525,50,mint);label(46,751,'Interpretation',10,jade,true);
 label(46,769,'Higher risk indicates greater exposure. This is a sensitivity test, not a flood forecast or insurance quotation.',9.3,ink,false,503);
 page('02   /   FINANCE','Project cash flow',summary);
 label(35,137,'Capital allocation',13,ink,true);
 buckets.forEach((name,i)=>{
  const x=35+i*133;
  label(x,158,name,9.5,grey,true);label(x,176,M(K.allocation[i]),13,navy,true);
  box(x,187,121,5,'e0ece9');box(x,187,121*K.allocation[i]/K.capex,5,jade);
 });
 label(35,224,'Annual ledger   /   '+K.weather.short,13,ink,true);
 const lc=[43,353,495];
 row(236,lc,['LINE ITEM','VALUE','UNIT'],-1,22);
 const ledger=[['Hotels',A.towerSales],['Villa rent',K.villaRevenue],['Berth rent',K.berthRevenue],...d.lines];
 ledger.forEach(([key,v,unit],i)=>row(258+i*22,lc,[key,Number.isFinite(v)?v.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}):'N/A',unit||'AED'],/hospitality|cash flow|payback/.test(key)?-2:i,22));
 label(35,702,'Reading the ledger',11,jade,true);
 paragraph(35,720,'Revenue already reflects closures. Deduct gross utilities, facilities, other costs and repairs. Add combined utility and fleet savings plus carbon credits. Do not add subtotals twice. Payback excludes the financing valuation uplift.');
 paragraph(35,759,'ESG concept score '+K.esg+'/100. Guest experience '+K.score+'/100. Installed solar capacity '+money(K.peak)+' kWp at '+K.coverage+'% coverage. Annual district cooling costs AED '+money(K.load)+'.');
 if(selected.length){
  page('03   /   BUYER','Investment comparison',K.weather.name+'   /   Owner perspective   /   Annual figures');
  label(35,136,'Selected units and active inspection',13,jade,true);
  const cc=[43,...selected.map((u,i)=>200+i*360/selected.length)];
  const labels=['Unit type','Price','Occupancy','Gross rent','Expenses incl. operator','Operator share','Repair allowance','Net owner income','Net yield','Payback (years)','Solar savings','Risk / 100','Days unavailable'];
  const values=selected.map(u=>[u.type,money(u.price),pct(u.occ),money(u.gross),money(u.expenses),money(u.operator),money(u.repair),money(u.net),fixed(u.yieldPct)+'%',fixed(u.years),money(u.solarSaving),u.risk,fixed(u.closed)]);
  row(152,cc,['UNIT',...selected.map(u=>u.id)],-1);
  labels.forEach((label,i)=>row(176+24*i,cc,[label,...values.map(v=>v[i])],i===8?-2:i));
  label(35,523,'Net yield sensitivity',13,jade,true);
  tests.forEach((k,i)=>row(537+25*i,cc,[k.weather.short,...selected.map(u=>fixed(k.rows.find(r=>r.id===u.id).yieldPct)+'%')],i===S.climate?-2:i));
  paragraph(35,645,'Expenses include operating costs, utility bills after savings, repair allowance and the operator share. The unit view assumes a managed rental agreement. A negative surplus passes through to the owner. N/A means no payback at that cash flow.');
  label(35,712,'Before requesting an offer',11,jade,true);
  paragraph(35,732,'Check the actual title, transfer rights, lease, service charges, insurance and rental history with the seller. No berth visa eligibility is assumed. A qualifying property and applicant documentation must be independently verified.');
 }
 page('04   /   METHOD','Assumptions & limitations','Planning assumptions   /   Dubai Harbour concept   /   Validate against asset-specific data');
 let y=130;
 for(const [title,body] of terms(d)){
  label(35,y,title,10.7,jade,true);
  y=paragraph(35,y+14,body,521,9.2,11.6)+11;
 }
 if(y>799)throw Error('Method page exceeded bounds');
 label(35,778,'Reference checks   /   DEWA Slab Tariff   /   Dubai Land Department Golden Visa application - Investor',8.5,grey);
 const uc=[43,89,192,255,319,383,441,498];
 for(const [schedule,items] of [['Villa inventory',K.rows.filter(u=>!u.berth)],['Marina inventory',K.rows.filter(u=>u.berth)]]){
  for(let start=0;start<items.length;start+=24){
   page('05   /   SCHEDULE',schedule+'   /   '+K.weather.short,summary);
   label(35,134,'Annual buyer estimates in AED   /   Risk out of 100   /   '+(start+1)+' to '+Math.min(start+24,items.length)+' of '+items.length,10,jade,true);
   row(149,uc,['ID','TYPE','PRICE','COSTS','NET','YIELD','SOLAR','RISK'],-1,23,9);
   items.slice(start,start+24).forEach((u,i)=>row(172+i*23,uc,[u.id,u.type,M(u.price),money(u.expenses),money(u.net),fixed(u.yieldPct)+'%',money(u.solarSaving),u.risk],allIds(d).includes(u.id)?-2:i,23,9.3));
   paragraph(36,753,'Highlighted rows identify inspected or compared units. Costs include the operator share. Solar indicates annual DEWA solar savings. See the CSV for the underlying values and the methodology page for model assumptions.');
  }
 }
 const objects=['','<< /Type /Catalog /Pages 2 0 R >>','','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>'];
 const kids=[];
 for(const cmds of pages){
  const n=objects.length,content=cmds.join('\n')+'\n';
  kids.push(n+' 0 R');
  objects.push('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /R 3 0 R /B 4 0 R >> >> /Contents '+(n+1)+' 0 R >>');
  objects.push('<< /Length '+content.length+' >>\nstream\n'+content+'endstream');
 }
 objects[2]='<< /Type /Pages /Count '+kids.length+' /Kids ['+kids.join(' ')+'] >>';
 let out='%PDF-1.4\n',xref='xref\n0 '+objects.length+'\n0000000000 65535 f \n';
 for(let n=1;n<objects.length;n++){
  xref+=String(out.length).padStart(10,'0')+' 00000 n \n';
  out+=n+' 0 obj\n'+objects[n]+'\nendobj\n';
 }
 out+=xref+'trailer\n<< /Size '+objects.length+' /Root 1 0 R >>\nstartxref\n'+out.length+'\n%%EOF\n';
 return new TextEncoder().encode(out);
}
root.AquaFinReport={csv,pdf};
})(globalThis);
