/* First-person visits use metres and the same Z-up axes as the island.
   The villa navigator operates in the published Signature floor plan. A rigid
   transform places its rooms, furniture, doors and lift at the selected site. */
(function(root){
'use strict';
const isVilla=room=>room==='Retreat'||room==='Guest';
function villaFrame(T,D){
 const pivot=new T.Vector3(...D.rooms.Retreat.xyz);
 const matrix=new T.Matrix4(),inverse=new T.Matrix4(),normal=new T.Vector3(0,1,0);
 // The fourth component maps world points back to the plan's north coordinate.
 const north={value:new T.Vector4(0,1,0,0)};
 let angle=0,site=null;
 function place(u){
  site=u&&!u.berth&&u.key!=='FlagshipBase'?u:null;
  angle=site?u.yaw*Math.PI/180:0;
  matrix.identity();
  if(site){
   const destination=new T.Vector3(u.pos[0],u.pos[1],pivot.z);
   matrix.makeRotationZ(angle);
   matrix.setPosition(destination.sub(pivot.clone().applyMatrix4(matrix)));
  }
  inverse.copy(matrix).invert();
  const b=inverse.elements;
  north.value.set(b[1],b[5],b[9],b[13]);
  normal.set(b[1],b[5],b[9]);
 }
 function world(p){return site?p.applyMatrix4(matrix):p}
 function plan(p){return site?p.clone().applyMatrix4(inverse):p}
 function planeAt(y,target){
  return target.set(normal,-y+north.value.w);
 }
 return {matrix,normal,north,place,plan,world,planeAt,get angle(){return angle},get site(){return site}};
}

// Use the real deck geometry for both the main pontoon and each finger pier.
// Erode only the water-facing edges so the junctions remain walkable.
function pierPlan(D){
 const decks=[];
 const bounds=key=>{
  const points=D.models[key].Teak[0],half=[0,0],top=D.models[key].Timber[0];
  let z=0;
  for(let j=0;j<points.length;j+=3)for(let d=0;d<2;d++)half[d]=Math.max(half[d],Math.abs(points[j+d]));
  for(let j=2;j<top.length;j+=3)z=Math.max(z,top[j]);
  return [...half,z];
 };
 const sizes={Pier:bounds('Pier'),Berth:bounds('Berth')};
 for(const [,name,key,[x,y,z],yaw] of D.entries){
  if(!(key in sizes))continue;
  const [w,h,t]=sizes[key],main=key==='Pier',dx=yaw?h:w,dy=yaw?w:h;
  decks.push({name,main,x,y,z:z+t,l:x-dx,r:x+dx,b:y-dy+.28,t:y+dy-.28});
 }
 const mains=decks.filter(a=>a.main);
 for(const a of decks)if(!a.main){
  const trunk=mains.reduce((b,p)=>Math.abs(p.x-a.x)<Math.abs(b.x-a.x)?p:b);
  a.sign=Math.sign(a.x-trunk.x);
  if(a.sign>0){a.l=trunk.x;a.r-=.28}else{a.r=trunk.x;a.l+=.28}
 }else{a.l+=.28;a.r-=.28}
 const at=(x,y)=>decks.find(d=>x>=d.l&&x<=d.r&&y>=d.b&&y<=d.t);
 function start(u){
  const d=decks.find(a=>a.name===u.name);
  return {x:d.x-d.sign*3.94,y:d.y,z:d.z+1.7,yaw:d.sign*2.15,pitch:-.12};
 }
 function move(p,dx,dy){
  const n=Math.max(1,Math.ceil(Math.hypot(dx,dy)/.06));
  for(let i=0;i<n;i++){
   if(at(p.x+dx/n,p.y))p.x+=dx/n;
   if(at(p.x,p.y+dy/n))p.y+=dy/n;
  }
  const deck=at(p.x,p.y);
  if(deck)p.z=deck.z+1.7;
 }
 return {at,start,move};
}

// At viewing distance each villa is a solid architectural envelope. In a
// walkthrough keep its own pool, planting, loungers, parasol and decking,
// replacing just that envelope with the furnished room instances. Only
// triangle indices are new. Vertex, normal and UV buffers remain shared.
function terrace(T,model,portal=false){
 const result={};
 for(const [name,g] of Object.entries(model)){
  const xyz=g.attributes.position,src=g.index.array,out=[];
  for(let i=0;i<src.length;i+=3){
   const a=src[i],b=src[i+1],c=src[i+2];
   const z=Math.max(xyz.getZ(a),xyz.getZ(b),xyz.getZ(c));
   const y=Math.max(xyz.getY(a),xyz.getY(b),xyz.getY(c));
   if(portal){
    // Keep roof, planting, balcony and upper storey in the same place during
    // the descent. Open only the lower front of the solid distant model.
    const bottom=Math.min(xyz.getZ(a),xyz.getZ(b),xyz.getZ(c));
    const left=Math.min(xyz.getX(a),xyz.getX(b),xyz.getX(c));
    const right=Math.max(xyz.getX(a),xyz.getX(b),xyz.getX(c));
    if(name==='Porcelain' && bottom<3.6 && (y< -1.25&&y> -2.2 || z<.52&&y>0))continue;
    if(name==='Glass'&&y< -1.7)continue;
    if(name==='Bronze'&&y< -1.7&&y> -2.3&&left>-.09&&right<.09&&z<3.59)continue;
    out.push(a,b,c);continue;
   }
   // All high-detail terrace objects sit seaward of the closed facade.
   if(name==='Coquina'||name==='Lagoon'||name==='Tile'||name==='PoolGrout'||
      name==='PearlStone'&&z<1.1||z<.53&&['DeckOak','WalnutSilk','PaleTeak'].includes(name)||
      y< -2.55&&z<3.48&&!['DarkOak','Brass','PaleTeak'].includes(name)||
      z<2.3&&['Leaves','LeafLight','LeafMid','Flower','Shade','OrchidBlush','Frond','Palm'].includes(name)){
    out.push(a,b,c);
   }
  }
  if(!out.length)continue;
  const geo=new T.BufferGeometry();
  for(const [key,attr] of Object.entries(g.attributes))geo.setAttribute(key,attr);
  geo.setIndex(out);geo.boundingSphere=g.boundingSphere;
  result[name]=geo;
 }
 return result;
}

function layouts(T,D,geometry,instances){
 const frame=villaFrame(T,D),pier=pierPlan(D),lots=new Map(),fronts=new Map();
 for(const key of ['WaterVilla','Residence']){
  const name=key+'Terrace';
  geometry[name]=terrace(T,geometry[key]);
  const entry={name,zone:1,rule:0,matrix:new T.Matrix4(),temporary:true};
  instances[name]=[entry];lots.set(key,entry);
  geometry[key+'Entry']=terrace(T,geometry[key],true);
  const front={...entry,name:key+'Entry'};
  instances[front.name]=[front];fronts.set(key,front);
 }
 const sample={name:'Preview yacht',zone:3,matrix:new T.Matrix4(),temporary:true};
 let preview=false,arrival=false;
 function configure(u,showSample=false,opening=false){
  frame.place(u);preview=showSample;arrival=opening;
  if(frame.site)lots.get(u.key).matrix.makeRotationZ(frame.angle).setPosition(...u.pos);
  if(preview)sample.matrix.makeTranslation(u.pos[0],u.pos[1]-13.57,0);
 }
 function expand(group,entries){
  const site=frame.site;
  if(group.entries[0].temporary)return site&&(arrival?fronts:lots).get(site.key)===group.entries[0]?entries:[];
  if(group.key==='Yacht'&&preview)return entries.concat(sample);
  if(!site)return entries;
  if(group.key===site.key)return entries.filter(e=>e.name!==site.name);
  if(!isVilla(group.entries[0].room))return entries;
  if(arrival&&(group.key==='UpperStorey'||group.entries[0].room==='Guest'))return entries;
  // Keep the original villa at V-03. The second set shares every mesh
  // and material and is removed when the walkthrough ends.
  return entries.concat(entries.map(e=>({...e,matrix:e.matrix.clone().premultiply(frame.matrix)})));
 }
 function capacity(key,entries){
  return isVilla(entries[0].room)?entries.length*2:entries.length+Number(key==='Yacht');
 }
 function sync(group,i,m){
  if(!frame.site||!isVilla(group.entries[0].room))return;
  const index=group.entries.length+i,copy=group.active[index]?.matrix;
  if(!copy)return; // The upper room is still part of the original shell during approach.
  copy.multiplyMatrices(frame.matrix,m);
  for(const mesh of group.meshes)mesh.setMatrixAt(index,copy);
 }
 return {frame,pier,sample,configure,expand,capacity,sync};
}
root.AquaFinUnitTours={isVilla,villaFrame,pierPlan,layouts};
})(globalThis);
