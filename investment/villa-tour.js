/* Villa itineraries. Angles are measured from the pool side in plot space,
   then rotated by the actual site's heading. Yacht paths follow the hull. */
(function(root){
'use strict';
// Each villa has its own fabric, upholstery, joinery and stone specification.
// Name | linen | accent | drapery | cabinetry | sofa | wood | trim | scheme.
const finishes=[
 ['Pearl Bay','bad6db','1b6371','dfd9c9','f7f2e9','ece7d9','b28a68','d4ad71',0],
 ['Date Palm','bbc9ae','425e47','a3b398','778a70','f4ebdc','875b40','c09b5e',5],
 ['Signature','f6efe2','19726d','cebaa1','e4d7c5','fff4e2','916344','d3a15e',2],
 ['Ink & Ivory','94aeca','223d5c','a5b7cf','284460','f3eee6','8b6955','dcb67b',3],
 ['Saffron','e8bc84','a95528','e3cba5','c4a07c','f2d9b9','72402c','ce995d',4],
 ['Lagoon','82c8c4','116f77','c2dbd8','508080','e2f0ea','b48561','cfb079',1],
 ['Rose Quartz','e9bbbe','974650','ddbdba','b97872','f9e8df','805847','cd946e',6],
 ['Midnight Pearl','7594b3','1c3557','728aa0','283644','e4dcd0','624839','ceb99b',7],
 ['Desert Rose','db9d85','943f30','d5a489','ede1cd','f3d5bc','b6734f','cb8d5a',2],
 ['Jade Garden','87b6a3','1c5044','87a995','295748','eee5d0','594331','c7a771',4],
 ['Sea Mist','c3d3ce','508886','dce6e1','b2c7c2','e9e8df','a78268','d1c2af',6],
 ['Amber Dune','e9ce9a','99622d','dec798','d8be96','fbf0dc','956343','d6a957',1],
 ['Amethyst','bfa6bf','674063','ae96ac','604758','e9dcde','745143','cd9e86',7],
 ['Azure Coast','72b2d1','175579','bfd6e1','366681','f6f2ef','b48967','c0b9aa',0],
 ['Cinnamon','c79271','763d2a','ceac8e','ae6d50','e9d6bb','683c2d','bd895b',3],
 ['Salt & Slate','9ca9b4','3a4653','b4b7ba','596676','efede6','7d6960','aababf',5],
 ['Olive Grove','b9bd8a','686c34','b8b490','b0ac83','ece6cf','886143','ba9451',1],
 ['Coral Sands','efa387','bf4d39','f5d2bf','eee6de','f5dace','9b7254','de9c6f',6],
 ['Opal Tide','a0caca','20636d','83b4b9','c3ddde','e2eae6','825b42','bdb0a3',3],
 ['Royal Indigo','989acd','383d74','9096bd','384274','e8e3db','695044','c7a670',2],
 ['Champagne','ebd3ad','a67945','e4d0b1','faf3df','ebdbbf','bb956d','d0a363',5],
 ['Cedar House','c79a80','783e34','a3755f','82563e','f6e7d5','693c2e','c59665',0],
 ['White Orchid','dbc5d9','884977','dbccdb','f1e7ee','eee5e3','956b5d','cdad97',7],
 ['Celadon','adc9ae','3e685c','b1c9b9','e5ebe1','eceddc','ab8967','ceb990',4],
 ['Copper Bay','d9a284','8c4729','ad856c','553d37','ead8c6','936049','ce855a',7],
 ['Ocean Glass','78c1cf','186579','bad5da','88b4b8','edf0e9','9a7a5d','b1c2c7',2],
 ['Burgundy','bf838d','712539','a46772','743849','f3e0d6','5e4039','c69765',5],
 ['Driftwood','b4b3a6','5d675c','c8c1ac','c5beaf','e5decb','927258','bda789',3],
 ['Sunset Silk','eab08c','b65842','e5b49e','cb947b','f9e5cf','a16c52','da9c6e',6],
 ['Lapis','7894c4','21417a','869cc5','304982','e4e4df','835f45','c6a260',4],
 ['Sandalwood','d5b18b','855736','c8a07e','e3cfaf','eddfcf','98684b','c29260',0],
 ['Emerald Cove','77ab99','135949','6a998b','204c44','f4ecd8','6c483a','c69a55',1]
].map(([name,sheet,accent,drape,front,sofa,wood,metal,style],i)=>({
 name,sheet,accent,drape,front,sofa,wood,metal,style,id:i+1,
 fold:(style+i)%4, pattern:(style+Math.floor(i/4))%4,
 mirror:!!(style&1), darkStone:style===5||style===7
}));
function spec(id){return finishes[Number(id.slice(2))-1]}
const circle=Math.PI*2,seconds=17,approach=4.65,passage=5.25;
const sat=x=>Math.max(0,Math.min(1,x));
const ease=x=>{x=sat(x);return x*x*(3-2*x)};
const arcAt=t=>t-Math.sin(circle*t)*.59/circle;
const blend=(from,to,t)=>from+(to-from)*t;

// Follow a clear walking line. The slider reaches its stop before the eye
// crosses the sill. The yacht's offset aisle avoids the stern dining table.
function through(boat,elapsed){
 const t=sat(elapsed/passage),doors=ease((t-.07)/.295);
 const travel=ease((t-.10)/.90);
 if(boat){
  const y=9.41-.49*ease(t/.43)-4.16*travel;
  const x=-.79+.92*ease((8.02-y)/1.71)+.20*ease((6.35-y)/1.55);
  const yaw=Math.PI-.205-.134*Math.sin(t*Math.PI*1.3)+.516*ease((t-.41)/.56);
  return {x,y,yaw,pitch:-.094-.104*ease(t),doors};
 }
 // Keep the sofa in view as we turn. Looking along the back wall here
 // would point directly at the tall end panel of the kitchen.
 const y=-3.45+.235*ease(t/.43)+4.295*travel;
 const x=1.48*ease((y+1.75)/2.83);
 const yaw=-.18*ease(t/.45)-1.945*ease((t-.395)/.605);
 return {x,y,yaw,pitch:-.112-.097*ease(t),doors};
}
function shot(u,time,aspect,offset=0,zoom=1,tilt=0){
 const boat=!!u.berth,big=boat&&u.big;
 const arc=arcAt(sat(time/seconds)),p=sat((time-seconds)/approach);
 const enter=ease(p),heading=offset-(boat?.74:.56);
 // A shortened tour bends from the current angle to the same aft or terrace
 // approach. Remain overhead until clear of roof overhangs and other hulls.
 const a=circle*arc+heading-ease(p/.66)*Math.atan2(Math.sin(heading),Math.cos(heading));
 const back=(1-Math.cos(a))*.5;
 const fov=Math.max(boat?52:59,Math.min(91,(boat?56:59)/Math.pow(aspect,.74)));
 const fit=Math.max(1,.84/Math.min(1,aspect*Math.tan(fov*Math.PI/360)/.545));
 const indoor=Math.max(53,Math.min(99,79/Math.pow(aspect,.64)));
 const scale=u.key==='FlagshipBase'?1.12:u.water?1.075:1.09;
 const from=through(boat,Math.max(0,time-seconds-approach));
 const k=1-enter;
 let eye,focus;
 if(boat){
  // All points are hull-relative, including the moving offshore fleet.
  const cy=big?3.55:-1.03,cz=big?5.28:3.92;
  const r=(big?38:29)*fit*zoom*(1-.064*Math.cos(2*a));
  const h=((big?25:19)+4*Math.sin(a)**2+tilt)*fit*zoom;
  eye=[blend(r*Math.sin(a),from.x,enter),blend(cy+r*Math.cos(a),from.y,enter),4.35+(cz+h-4.35)*Math.pow(k,1.52)];
  focus=[enter*(eye[0]+3.32*Math.sin(from.yaw)),blend(cy,eye[1]+3.32*Math.cos(from.yaw),enter),blend(cz,4.35+3.32*Math.tan(from.pitch),enter)];
 }else{
  const d=(21+2.8*Math.sin(2*a+.3)+3*back)*scale*fit*zoom;
  const high=(14+13*back+4.2*Math.sin(a)**2+tilt)*scale*fit*zoom;
  const yaw=u.yaw*Math.PI/180,c=Math.cos(yaw),s=Math.sin(yaw);
  const world=(x,y,z)=>[u.pos[0]+x*c-y*s,u.pos[1]+x*s+y*c,z];
  const x=blend(d*Math.sin(a),from.x,enter),y=blend(.4-d*Math.cos(a),from.y,enter);
  eye=world(x,y,3.197+(4.5+high-3.197)*Math.pow(k,1.34));
  focus=world(enter*(from.x+3.85*Math.sin(from.yaw)),blend(.4,from.y+3.85*Math.cos(from.yaw),enter),blend(3.3,3.197+3.85*Math.tan(from.pitch),enter));
 }
 return {eye,focus,angle:arc*360,fov:blend(fov,indoor,enter),prepared:p>=.49,inside:time>seconds+approach+passage*.80,...from};
}

function route($,unit,reduced,render,enter){
 const nav=$('villaOrbit'),pause=$('pauseVilla'),ring=$('villaDegrees'),go=$('goInside');
 const boat=!!unit.berth,finish=seconds+approach+passage;
 let step=1,time=0,offset=0,zoom=1,tilt=0,paused=reduced,last=-1,closed=false;
 nav.setAttribute('aria-label',boat?'Yacht exterior tour':'Villa exterior tour');
 $('replayVilla').title=boat?'Replay from the stern':'Replay from the pool side';
 $('villaStyle').textContent=boat?unit.label:spec(unit.id).name;
 function state(){
  pause.textContent=paused?'Resume':'Pause';
  pause.setAttribute('aria-pressed',String(paused));
 }
 function draw(){
  if(closed)return;
  const angle=Math.floor(render(unit,time,offset,zoom,tilt));
  if(angle!==last){
   ring.style.setProperty('--angle',angle+'deg');
   ring.textContent=angle+'°';last=angle;
  }
  const t=time-seconds-approach;
  const phase=time<seconds?'360° exterior':t<0?(boat?'Approaching stern':'Pool terrace'):
    t<passage*.42?'Opening glass doors':boat?'Entering saloon':'Entering lounge';
  const label=time<seconds?(boat?'Board yacht':'Walk inside'):paused?'Continue':boat?'Boarding…':'Entering…';
  if($('villaPhase').textContent!==phase)$('villaPhase').textContent=phase;
  if(go.textContent!==label)go.textContent=label;
  const busy=time>=seconds&&!paused;
  if(go.disabled!==busy)go.disabled=busy;
 }
 function arrive(){if(closed)return;time=finish;draw();paused=true;enter()}
 function restart(){step=1;time=offset=tilt=0;zoom=1;paused=false;state();draw()}
 pause.onclick=()=>{paused=!paused;state();draw()};
 $('replayVilla').onclick=restart;
 go.onclick=()=>{
  if(reduced){arrive();return}
  // Preserve the exact current view, even after dragging, instead of
  // jumping to the first frame of a fixed descent.
  if(time<seconds){offset+=circle*(arcAt(time/seconds)-1);time=seconds;step=3.6}
  paused=false;state();draw();
 };
 nav.hidden=false;state();draw();
 return {
  draw,
  tick(dt){
   if(paused||closed){if(!closed&&boat&&unit.moving)draw();return}
   time+=dt*step;if(time>=finish)arrive();else draw();
  },
  adjust(dx,dy,factor=1){
   if(time>=seconds)return;
   paused=true;state();offset-=dx*.006;tilt=Math.max(-4,Math.min(14,tilt+dy*.07));
   zoom=Math.max(.8,Math.min(1.65,zoom*factor));draw();
  },
  close(){closed=true;nav.hidden=true;go.disabled=false;pause.onclick=$('replayVilla').onclick=go.onclick=null}
 };
}
root.AquaFinVillas={spec,shot,through,route,seconds,approach,passage};
})(globalThis);
