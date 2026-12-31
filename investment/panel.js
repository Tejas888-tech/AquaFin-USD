/* The investor controls share the masterplan scene and its existing scenario state. */
'use strict';
window.AquaFinInvestor = function({$,icon,inventory,A,read,update,openUnit,clearUnit,walkUnit,exitTour,showReport,savePdf,saveCsv,stopWalking}){
const {cases,compute}=AquaFinEconomics;
const place=(parent,html)=>$(parent).insertAdjacentHTML('beforeend',html);
const pct=v=>(100*v).toFixed(0)+'%',num=v=>Math.round(v).toLocaleString('en-US');
const amount=v=>'AED '+num(v),million=v=>'AED '+(v/1e6).toFixed(2)+'M';
const price=v=>'AED '+(v/1e6).toFixed(2).replace(/0$/,'')+'M';
const pay=v=>Number.isFinite(v)?v.toFixed(2)+' yrs':'No payback';
const level=v=>v<30?'Low':v<55?'Moderate':'High';
const closeBtn=(id,label)=>'<button class="close" id="'+id+'" aria-label="'+label+'">'+icon('close')+'</button>';
const visa='https://dubailand.gov.ae/en/eservices/request-for-golden-visa-investor/';
const tariff='https://www.dewa.gov.ae/en/consumer/billing/slab-tariff';
const visaText=u=>u.berth?'No visa assumed':'Golden Visa · Check eligibility';
const name=u=>(u.berth?(u.i===5?'Superyacht berth ':'Berth '):'Villa ')+u.id;
let selected=null,visiting=null,list=[],dirKey='',snapshot=null;
place('viewport',`
 <div id="unitTools" class="float" role="group" aria-label="Investor tools">
  <label>${icon('tag')}<span id="unitTitle">Villas &amp; berths</span>${icon('down')}
   <select id="unitPicker" aria-label="Inspect a villa or berth" title="Tour each villa from outside, then walk in. Board a yacht or walk the pier."></select>
  </label>
  <button id="tourCard" title="Return to this unit’s investment card" hidden>Unit card</button>
  <button id="compareOpen" aria-label="Compare investments" title="Compare up to three investments">${icon('layers')} Compare <b id="pickCount">0</b></button>
 </div>
 <section id="unitCard" aria-label="Investor & Buyer Unit Card" hidden>
  ${closeBtn('closeUnit','Close unit card')}
  <div class="af-eyebrow">Investor &amp; buyer unit card</div>
  <div id="unitBody" aria-live="polite"></div>
  <div class="af-card-actions">
   <button id="pickUnit"></button>
   <button id="visitUnit"></button>
   <button id="unitEnquire">Enquire ${icon('right')}</button>
  </div>
 </section>
`);
place('controls',`
 <section id="climatePanel" aria-labelledby="climateTitle">
  <div class="af-climate-head">
   <h3 id="climateTitle">Climate &amp; coastal resilience</h3>
   <button id="riskScore" aria-label="Insurance & Asset Risk Score" title="Insurance & Asset Risk Score · View assumptions and scenario comparison"></button>
  </div>
  <div id="climateSwitch" role="group" aria-label="Climate & Coastal Resilience">
   ${['Winter <b>24°C</b>','Heatwave <b>48°C</b>','Shamal <b>+1.8 m</b>'].map((v,i)=>'<button data-case="'+i+'" aria-label="'+cases[i].name+'" title="'+cases[i].name+'">'+icon(['snow','sun','pulse'][i])+v+'</button>').join('')}
  </div>
  <div id="weatherReadout" aria-live="polite"><span id="weatherNumbers"></span>
   <label id="defence" hidden>Breakers <input id="breakers" type="checkbox" role="switch" checked aria-label="Smart seawall wave breakers"></label>
  </div>
  <div id="afOccupancy">
   ${['Villa','Berth'].map((t,i)=>'<label><span>'+t+' occupancy</span><output aria-hidden="true" id="occ'+i+'" for="use'+i+'"></output><input aria-label="'+t+' occupancy" type="range" id="use'+i+'" min="0" max="100" step="1" value="'+(i?80:78)+'"></label>').join('')}
  </div>
 </section>
`);
document.body.insertAdjacentHTML('beforeend','<dialog id="investDialog" aria-labelledby="investTitle">'+closeBtn('investClose','Close investment dialog')+'<div id="investBody"></div></dialog>');
const popup=$('investDialog');
$('investClose').onclick=()=>popup.close();
function panel(title,html,kind){
 stopWalking();
 popup.dataset.view=kind;
 $('investBody').innerHTML='<div class="af-eyebrow">AquaFin-USD &nbsp; / &nbsp; Dubai Harbour</div><h2 id="investTitle">'+title+'</h2>'+html;
 if(!popup.open)popup.showModal();popup.scrollTop=0;
}
const get=id=>read().K.rows.find(r=>r.id===id);
function options(blank){
 const rows=read().K.rows;
 return '<option value="">'+blank+'</option>'+['Beachfront','Overwater','Marina'].map((type,i)=>{
  const members=rows.filter(r=>i===2?r.berth:!r.berth&&r.water===!!i);
  return '<optgroup label="'+type+' · '+members.length+'">'+members.map(r=>'<option value="'+r.id+'">'+r.id+' · '+r.type+(r.berth&&!r.yacht?' · Empty':'')+'</option>').join('')+'</optgroup>';
 }).join('');
}
function renderCard(){
 const u=get(selected),has=list.includes(selected);
 $('unitCard').hidden=!u;
 $('viewport').classList.toggle('hasUnit',!!u);
 const active=get(visiting);
 $('unitTitle').textContent=active?(active.berth?'Berth ':'Villa ')+active.id:u?name(u):'Villas & berths';
 // A card opened from the map can still start a tour by picking the same ID.
 $('unitPicker').value=active?.id||'';
 if($('unitPicker').options.length)$('unitPicker').options[0].text=active?'Return to island':'Select a villa or berth';
 $('pickCount').textContent=list.length;
 if(!u)return;
 $('unitBody').innerHTML=`
  <div class="af-title-row"><h3>${name(u)}</h3><span>${u.type}${u.berth&&!u.yacht?' · Empty slip':''}</span></div>
  <div class="af-figures">
   <div><span>Purchase price</span><strong>${price(u.price)}</strong></div>
   <div><span>${u.berth?'Berth rental':'Rental'} yield · projected</span><strong>${u.yieldPct.toFixed(1)}% net</strong></div>
   <div><span>Annual DEWA solar savings</span><b>${amount(u.solarSaving)}</b></div>
   <div><span>Annual owner income</span><b>${amount(u.net)}</b></div>
  </div>
  <div class="af-note"><button id="visaCheck">${visaText(u)}</button><span>Risk ${u.risk}/100 · Modelled</span></div>`;
 $('visaCheck').onclick=()=>details(u);
 $('pickUnit').innerHTML=icon(has?'check':'plus')+(has?'Added':'Compare');
 $('pickUnit').title=has?'Remove from comparison':'Add to comparison';
 $('pickUnit').setAttribute('aria-pressed',String(has));
 $('visitUnit').textContent=u.yacht?'Board yacht':u.berth?'Walk pier':'Tour villa';
 $('visitUnit').onclick=()=>walkUnit(u.id);
}
function select(id){
 selected=id;renderCard();
 if(id)$('unitCard').scrollTop=0;
}
function tour(id){
 visiting=id;
 const on=!!visiting;
 $('viewport').classList.toggle('touring',on);
 $('compareOpen').hidden=on;$('tourCard').hidden=!on;
 if(on)$('walkBar').insertBefore($('unitTools'),$('exitRoom'));
 else $('viewport').insertBefore($('unitTools'),$('unitCard'));
 renderCard();
}
$('tourCard').onclick=()=>{if(visiting)openUnit(visiting)};
function reset(){
 if(visiting)exitTour();
 $('use0').value=Math.round(A.occupancy*100);$('use1').value=80;$('breakers').checked=true;
 climate=0;list=[];clearUnit();
}
let climate=0;
function scenario(){
 return {climate,breakers:$('breakers').checked,villaOcc:+$('use0').value/100,berthOcc:+$('use1').value/100};
}
function refresh(){
 const {S,K}=read();
 if(S.n!==dirKey){dirKey=S.n;$('unitPicker').innerHTML=options('Select a villa or berth')}
 list=list.filter(id=>get(id));
 if(visiting&&!get(visiting))exitTour();
 if(selected&&!get(selected))clearUnit();
 for(const [i,occ] of [S.villaOcc,S.berthOcc].entries()){
  $('occ'+i).textContent=pct(occ);$('use'+i).style.setProperty('--pct',pct(occ));
  $('use'+i).setAttribute('aria-valuetext',pct(occ));
 }
 for(const b of $('climateSwitch').children)b.setAttribute('aria-pressed',String(+b.dataset.case===climate));
 $('defence').hidden=climate!==2;
 const risk=$('riskScore');risk.innerHTML='Risk '+K.risk+'/100 '+icon('help');risk.dataset.level=level(K.risk);
 risk.setAttribute('aria-label','Insurance & Asset Risk Score '+K.risk+' out of 100. Review climate assumptions');
 $('weatherNumbers').textContent=climate===2?
   (S.breakers?'Protected':'Exposed')+' · '+million(K.lostRevenue)+' revenue at risk':
   num(K.power)+' kW solar · '+num(K.eventRT)+' RT · '+(S.ai?'AI saves '+amount(K.avoided):'Manual cooling')+(S.ai?(climate?' / 30 days':' / day'):'');
 $('weatherNumbers').title='Simulated solar output, cooling load and avoided cooling costs. Select the risk score for assumptions.';
 renderCard();
}
for(const b of $('climateSwitch').children)b.onclick=()=>{climate=+b.dataset.case;update('hub')};
$('breakers').onchange=()=>update('hub');
for(const i of [0,1])$('use'+i).oninput=()=>update('rooms');
$('unitPicker').onchange=e=>{
 const id=e.target.value;
 if(id)walkUnit(id);
 else if(visiting)exitTour();
 else clearUnit();
};
$('closeUnit').onclick=clearUnit;
$('pickUnit').onclick=()=>{
 if(list.includes(selected))list=list.filter(v=>v!==selected);
 else if(list.length===3){compare(true);return}
 else list.push(selected);
 renderCard();
 if(list.length>=2&&list.includes(selected))compare();
};
const reportButtons='<button class="af-primary" data-export="pdf">'+icon('download')+'Download PDF</button><button class="af-secondary" data-export="csv">Export CSV</button>';
const table=rows=>'<table class="af-grid"><tbody>'+rows.map(([label,...values])=>'<tr><th scope="row">'+label+'</th>'+values.map(t=>'<td>'+t+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
function details(u) {
 panel(name(u)+' · '+u.type,`
  <p>${read().K.weather.name} · ${pct(u.occ)} occupancy</p>
  ${table([['Price',amount(u.price)],['Daily rental',amount(u.rate)],['Annual gross rent',amount(u.gross)],['Operating costs and reserve',amount(u.expenses-u.operator)],['Operator share',amount(u.operator)],['Annual owner income',amount(u.net)],['Projected net yield',u.yieldPct.toFixed(2)+'%'],['Simple payback',pay(u.years)],['Insurance & asset risk',u.risk+' / 100']])}
  <p>${u.berth?'Berth rent excludes yacht charter revenue. Confirm tenure, transfer rights and fees with the marina. No Golden Visa eligibility is assumed.':'UAE Golden Visa eligibility requires a qualifying investment and documentary checks. The illustrated price alone cannot establish eligibility.'} <a href="${visa}" target="_blank" rel="noopener">Dubai Land Department</a></p>
  <div class="af-actions"><button class="af-primary" id="offer">Prepare enquiry</button><button class="af-secondary" id="compareHere">Compare investments</button></div>`,'details');
 $('offer').onclick=enquire;$('compareHere').onclick=()=>compare(false,true);
}
function enquire(){
 const u=get(selected),{K}=read();
 panel('Request a purchase offer',`
  <p>Share this draft with your sales contact to request a verified quote. This model has no live inventory or checkout.</p>
  <textarea id="offerText" aria-label="Purchase enquiry draft" rows="7">I am interested in ${name(u)} (${u.type}) at Dubai Harbour. Please confirm availability, ownership or lease terms, purchase fees, annual charges and verified rental history. The AquaFin model shows an indicative price of ${amount(u.price)} and ${u.yieldPct.toFixed(2)}% projected net yield at ${pct(u.occ)} occupancy under the ${K.weather.short} scenario. Please send a written quotation and details of coastal protection.</textarea>
  <div class="af-actions"><button class="af-primary" id="copyOffer">Copy enquiry</button><a id="emailOffer" class="af-secondary">Open email draft</a></div>
  <small id="draftNote" role="status">No message has been sent. No reservation or payment is made.</small>`,'offer');
 const field=$('offerText');
 field.oninput=()=>{$('emailOffer').href='mailto:?subject='+encodeURIComponent('Enquiry · '+name(u))+'&body='+encodeURIComponent(field.value)};
 field.oninput();
 $('copyOffer').onclick=async()=>{
  try{await navigator.clipboard.writeText(field.value);$('draftNote').textContent='Draft copied. Choose your sales contact to share it.'}
  catch{field.select();$('draftNote').textContent='Draft selected. Use Copy on your device.'}
 };
}
// Describe the current trade-off rather than ranking units by price alone.
function comparisonSummary(items){
 if(items.length<2)return '';
 const top=Math.max(...items.map(u=>+u.yieldPct.toFixed(2)));
 const risk=Math.min(...items.map(u=>u.risk));
 const leaders=items.filter(u=>+u.yieldPct.toFixed(2)===top).map(u=>u.id);
 const sheltered=items.filter(u=>u.risk===risk).map(u=>u.id);
 return '<p class="af-summary"><b>'+leaders.join(' / ')+'</b> · Highest projected net yield '+top.toFixed(2)+
  '%<br><b>'+sheltered.join(' / ')+'</b> · Lowest modelled risk '+risk+'/100</p>';
}
function compare(full=false,includeUnit=false){
 const {K}=read();
 const slots=list.slice();
 if(includeUnit&&selected&&!slots.includes(selected)){
  if(slots.length<3)slots.push(selected);
  else full=true;
 }
 list=slots;renderCard();
 panel('Compare investments',`
  <p>${full?'Three units are selected. Replace one below to add '+selected+'.':'Select two or three units. All use the same climate and occupancy settings.'}</p>
  <div class="af-slots">${[0,1,2].map(i=>'<label>Unit '+(i+1)+'<select aria-label="Comparison unit '+(i+1)+'">'+options('Add a unit')+'</select></label>').join('')}</div>
  <div id="comparison" aria-live="polite"></div>
  <div class="af-actions"><button id="reviewReport" class="af-primary">${icon('download')} Export report</button><button id="clearList" class="af-secondary">Clear list</button></div>`,'compare');
 const controls=[...$('investBody').querySelectorAll('select')];
 function fill(){
  const items=slots.filter(Boolean).map(get);
  list=items.map(u=>u.id);
  controls.forEach((c,i)=>{
   c.value=slots[i]||'';
   for(const o of c.options)o.disabled=!!o.value&&o.value!==c.value&&list.includes(o.value);
  });
  const fields=[
   ['Unit',u=>'<button class="af-unit-link" data-open="'+u.id+'">'+u.id+' '+icon('right')+'</button>'],
   ['Type',u=>u.type],['Purchase price',u=>price(u.price)],['Occupancy',u=>pct(u.occ)],
   ['Rent / year',u=>amount(u.gross)],['Expenses / year',u=>amount(u.expenses)],
   ['Solar savings',u=>amount(u.solarSaving)],['Owner income',u=>amount(u.net)],
   ['Net yield',u=>'<strong>'+u.yieldPct.toFixed(2)+'%</strong>'],['Payback',u=>pay(u.years)],
   ['Climate risk',u=>level(u.risk)+' · '+u.risk+'/100'],['Lost days',u=>u.closed.toFixed(1)]
  ];
  const data=items.length?table(fields.map(([label,format])=>[label,...items.map(format)])):'<p class="af-empty">Choose a villa or a berth above, or select one on the island.</p>';
  $('comparison').innerHTML=comparisonSummary(items)+'<div class="af-scroll">'+data+'</div><small>'+K.weather.name+' · Annual figures in AED. Net income includes operating expenses, operator share and modelled event costs. Select an ID to locate it on the island.</small>';
  for(const b of $('comparison').querySelectorAll('button'))b.onclick=()=>{popup.close();openUnit(b.dataset.open)};
  renderCard();
 }
 controls.forEach((c,i)=>c.onchange=()=>{slots[i]=c.value;fill()});
 $('clearList').onclick=()=>{slots.length=0;fill()};
 $('reviewReport').onclick=showReport;
 fill();
}
$('compareOpen').onclick=()=>compare();
$('unitEnquire').onclick=enquire;
function reportData(){
 const {S,K,lines,buckets}=read();
 const tests=cases.map((_,i)=>i===S.climate?K:compute(A,inventory,{...S,climate:i}));
 const other=compute(A,inventory,{...S,climate:2,breakers:!S.breakers});
 return {S,K,tests,other,lines:lines(),buckets,A,list:[...list],selected:selected||visiting,
  date:new Date().toISOString().slice(0,10)};
}
const riskExplanation='The insurance & asset risk score is an illustrative exposure index. Higher values mean more exposure. It is not an insurer rating, engineering certification or flood forecast.';
function scenarios(exporting){
 const data=reportData(),{S,K,tests,other}=data;
 snapshot=data;
 const compareRows=[['Test',k=>'<strong>'+k.weather.short+'</strong>'],['Solar · kW',k=>num(k.power)],['Cooling · RT',k=>num(k.eventRT)],['DEWA savings',k=>million(k.utilities)],['Revenue',k=>million(k.revenue)],['Cash flow',k=>million(k.net)],['Payback',k=>pay(k.years)],['Asset risk',k=>k.risk+'/100']];
 const subset=[...new Set([...list,data.selected].filter(Boolean))];
 const def=S.breakers?tests[2]:other,noDef=S.breakers?other:tests[2];
 panel(exporting?'Feasibility & climate resilience':'Climate & coastal resilience',`
  <p><strong>${K.weather.name}</strong><br>${S.n} villas at ${pct(S.villaOcc)} occupancy · 36 berths at ${pct(S.berthOcc)} occupancy</p>
  ${exporting?'<div class="af-actions">'+reportButtons+'</div><small>Includes the current scenario, three stress tests, '+(subset.length?'selected units ('+subset.join(', ')+'), ':'')+'assumptions and all '+K.rows.length+' active units.</small>':''}
  <div class="af-scroll">${table(compareRows.map(([label,format])=>[label,...tests.map(format)]))}</div>
  <small>Illustrative annual values. Solar and thermal readings represent a scenario hour. RT means refrigeration tons.</small>
  <h3>Summer heatwave · 30 days</h3>
  <p>Cooling demand rises by 48%. Brighter sun (+18%) and a 23°C rise in cell temperature (−0.4% per degree) give ${((tests[1].solarFactor-1)*100).toFixed(1)}% more solar output. ${S.ai?'AI reduces the simulated peak from '+num(tests[1].manualRT)+' to '+num(tests[1].eventRT)+' RT, saving '+amount(tests[1].avoided)+' in cooling costs.':'AI is off. Enable smart rooms to test the reduction in peak cooling.'} The model uses AED ${A.coolingCostPerKwh.toFixed(2)}/kWh. Actual <a target="_blank" rel="noopener" href="${tariff}">DEWA rates</a> depend on monthly usage and surcharges.</p>
  <h3>Shamal · 7 days of disruption</h3>
  <p>A +1.8 m crest combines an assumed 0.9 m tide and surge with 0.9 m wave amplitude offshore. Breakers reduce assumed exposure by 58%. Risk changes from ${noDef.risk} to ${def.risk}/100 and estimated lost rent falls from ${amount(noDef.lostRevenue)} to ${amount(def.lostRevenue)}.</p>
  <small>${riskExplanation} Report formulas and assumptions are included in the PDF.</small>
  ${exporting?'':'<div class="af-actions">'+reportButtons+'</div>'}`,'report');
}
$('riskScore').onclick=()=>scenarios(false);
popup.addEventListener('click',e=>{
 const b=e.target.closest('[data-export]');if(!b)return;
 if(b.dataset.export==='pdf')savePdf(snapshot);else saveCsv(snapshot);
});
return {scenario,reset,select,tour,refresh,report:()=>scenarios(true),get selected(){return selected},get unit(){return get(selected)}};
};
