/* Measured in the same local metre coordinates as the walkthroughs.
   A section is a live downward view of the selected unit's actual rooms.
   pin is the feature being shown. eye is a nearby clear place to stand. */
(function(root){
'use strict';
const pin=(name,x,y,eye,mode,spot)=>({name,x,y,eye,mode,spot});
const label={ground:'Ground floor',upper:'Upper floor',ocean:'Ocean lounge',spa:'Aquarium spa',
 lower:'Lower deck',main:'Main deck',bridge:'Flybridge'};
function layout(key,big){
 let room='Yacht',mode,box,height,pins;
 switch(key){
 case 'ground':
  room='Retreat';mode=5;box=[-3.8,5.49,-1.84,5.86];height=1.94;
  pins=[pin('Lounge',-1.7,-.1,[1.48,1.08,-2.125,-.209]),
    pin('Kitchen',-1.18,1.72,[-.60,-1.035,-.316,-.126],5,'kitchen'),
    pin('Master suite',-.74,4.07,[1.57,2.89,-1.018,-.24]),
    pin('Lift',4.31,1.33,[3.09,1.33,Math.PI/2,-.08])];break;
 case 'upper':
  room='Guest';mode=7;box=[-3.94,5.46,-3.52,5.86];height=1.87;
  pins=[pin('Twin bedroom',-1.88,.54),pin('Marble bath',-.12,4.53,null,8),
    pin('Terrace',-1.39,-2.34,[.91,-1.86,-2.64,-.1]),
    pin('Lift',4.34,-2.15,[3.11,-2.15,Math.PI/2,-.08])];break;
 case 'ocean':
  room='Ocean';mode=6;box=[-12.2,.45,-4.89,7.05];height=1.93;
  pins=[pin('Ocean lounge',-5.16,1.92),pin('Dining area',-9.48,3.43,[-7.52,2.62,-1.4,-.25]),
   pin('Sea view',-4.9,-2.32,[-3.1,-1.63,-2.87,-.09])];break;
 case 'spa':
  room='Spa';mode=9;box=[-5.2,3.27,-5.4,4.2];height=2.13;
  pins=[pin('Soaking tub',.49,-.52),pin('Aquarium',-2.45,-3.54,[-2.95,1.35,Math.PI,-.04])];break;
 case 'lower':
  mode=12;box=[-3.18,3.18,-9.18,8.16];height=1.81;
  pins=[pin('Owner’s suite',0,-6.94),pin('En suite',-1.76,-2.24,[-1.32,-1.46,-2.92,-.23]),
    pin('Twin cabin',.1,5.1,[.02,2.22,-.12,-.235])];break;
 case 'main':
  mode=11;box=big?[-4.6,4.6,-13.46,20.45]:[-3.48,3.48,-13.46,11.22];height=1.79;
  pins=[pin('Bow',0,-8.55,[.15,-9.58,Math.PI,-.125]),
    pin('Helm',-.85,-4.65,[.25,-3.14,-2.827,-.259]),
    pin('Galley',-1.86,-.13,[.659,.69,-2.015,-.262],11,'galley'),
    pin('Saloon',.45,3.72,[.33,4.76,-2.82,-.198]),
    pin('Aft deck',.58,8.24,[-.79,9.38,2.93,-.156])];
  if(big)pins.push(pin('Pool',0,14.67,[-2.55,14.53,1.54,-.45]));break;
 case 'bridge':
  mode=13;box=[-3.51,3.51,-5.56,big?10.83:7.77];height=1.68;
  pins=[pin('Upper helm',0,-2.41,[.025,-1.25,Math.PI,-.16]),pin('Sky lounge',-1.5,1.66),
    pin('Sky bar',1.55,1.79,[.264,1.63,1.56,-.224])];
  if(big)pins.push(pin('Spa bar',0,7.75,[-.872,4.228,.5,-.213]));break;
 default:throw Error('Unknown cutaway '+key);
 }
 return {key,room,mode,box,height,pins,boat:room==='Yacht',shared:room==='Ocean'||room==='Spa',title:label[key]};
}
function fit(plan,w,h,top,bottom){
 const [l,r,b,t]=plan.box;
 const usable=Math.max(44,h-top-bottom),wide=plan.boat&&w>=usable;
 const vertical=plan.boat&&!wide;
 const width=wide?t-b:r-l, height=wide?r-l:t-b;
 const pixels=Math.min(Math.max(44,w-36)/width,Math.max(44,usable-18)/height)*.968;
 const angle=wide?Math.PI/2:vertical?Math.PI:0,c=Math.cos(angle),s=Math.sin(angle);
 const center=[(l+r)*.5,(t+b)*.5],sx=w*.5,sy=top+usable*.5;
 const project=(x,y)=>[sx+pixels*((x-center[0])*c+(y-center[1])*s),
                         sy+pixels*((x-center[0])*s-(y-center[1])*c)];
 return {pixels,angle,center,project,sx,sy};
}
function view(camera,plan,anchor,yaw,w,h,f){
 // Align the near plane with a real architectural section. The very narrow
 // lens makes the furniture and walls read much like a floor drawing.
 const distance=Math.max(32,h*3.8/f.pixels);
 const z=anchor.z+distance,angle=yaw+f.angle;
 const dx=f.center[0],dy=f.center[1],shift=(f.sy-h/2)/f.pixels;
 camera.position.set(anchor.x+Math.cos(yaw)*dx-Math.sin(yaw)*dy-Math.sin(angle)*shift,
                     anchor.y+Math.sin(yaw)*dx+Math.cos(yaw)*dy+Math.cos(angle)*shift,z);
 camera.rotation.set(0,0,angle);
 camera.fov=Math.atan(h/(2*distance*f.pixels))*360/Math.PI;
 camera.near=distance-plan.height;
 camera.updateProjectionMatrix();camera.updateMatrixWorld();
}
function controls(body,switchTo,enter){
 body.replaceChildren(document.getElementById('cutTemplate').content.cloneNode(true));
 const $=key=>body.querySelector('.'+key);
 const tabset=$('cutLevels'),key=$('cutKey'),marks=$('cutPins');
 let positions=[],feature=null;
 function button(text,fn){
  const b=document.createElement('button');b.type='button';b.textContent=text;b.onclick=fn;return b;
 }
 function show(p){
  feature=p;body.hidden=false;body.classList.toggle('hull',p.boat);
  const tabs=[];
  for(const id of p.boat?['lower','main','bridge']:['ground','upper','ocean','spa']){
   if(id==='ocean'){
    const heading=document.createElement('small');heading.textContent='Resort';tabs.push(heading);
   }
   const tab=button(label[id],()=>switchTo(id));
   tab.setAttribute('aria-pressed',String(id===p.key));
   if(id==='ocean'||id==='spa')tab.title='Shared hotel amenity';
   tabs.push(tab);
  }
  tabset.replaceChildren(...tabs);
  const keys=[];
  positions=p.pins.map((pin,i)=>{
   const number=String(i+1),go=()=>enter(pin);
   const mark=button(number,go);
   mark.setAttribute('aria-label','Enter '+pin.name);
   mark.title='Walk inside · '+pin.name;
   const btn=button(pin.name,go),num=document.createElement('b');
   num.textContent=number;btn.prepend(num);keys.push(btn);
   for(const x of [btn,mark]){
    x.onpointerenter=x.onfocus=()=>{mark.classList.add('hot');btn.classList.add('hot')};
    x.onpointerleave=x.onblur=()=>{mark.classList.remove('hot');btn.classList.remove('hot')};
   }
   return mark;
  });
  key.replaceChildren(...keys);marks.replaceChildren(...positions);
  $('cutTitle').textContent=(p.boat?'Yacht':p.shared?'Shared resort':'Villa')+' · '+p.title;
  body.setAttribute('aria-label',$('cutTitle').textContent);
 }
 function arrange(w,h){
  const header=$('cutHeader');
  const f=fit(feature,w,h,header.offsetTop+header.offsetHeight+4,h-key.offsetTop+5);
  feature.pins.forEach(({x,y},i)=>{
   const [px,py]=f.project(x,y);
   positions[i].style.left=px+'px';positions[i].style.top=py+'px';
  });
  return f;
 }
 $('cutBack').onclick=()=>enter(null);
 return {show,arrange,close(){body.hidden=true;key.replaceChildren();marks.replaceChildren();tabset.replaceChildren()}};
}
root.AquaFinPlans={layout,fit,view,controls};
})(globalThis);
