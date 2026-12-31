/* Additive masterplan overlays. No geometry or materials are edited on the ship,
   the interiors, the island or the separately rendered Dubai cruise. */
'use strict';
window.AquaFinSalesScene=function({T,scene,groups,inventory,D,read,gpu,project}){
 const group=new T.Group(),gold=new T.Group(),sun=new T.Group(),walls=new T.Group();
 group.name='AquaFin · scenario overlays';group.add(gold,sun,walls);scene.add(group);
 const V=(...a)=>new T.Vector3(...a),toRad=Math.PI/180;
 const wash=new T.MeshBasicMaterial({color:0xffd583,transparent:true,opacity:.13,depthWrite:false,side:T.DoubleSide,
   polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2,toneMapped:false});
 const edge=new T.MeshBasicMaterial({color:0xffdc91,transparent:true,opacity:.98,depthTest:true,depthWrite:false,toneMapped:false});
 const berthSlots=inventory.filter(u=>u.berth),nameMap=new Map();
 for(const u of inventory){nameMap.set(u.name,u.id);if(u.yacht)nameMap.set(u.yacht,u.id)}
 function resolve(e){
  if(!e)return;
  if(e.room==='Retreat'||e.room==='Guest')return 'V-03';
  if(e.name?.startsWith('Pier_House_Deck_')||e.name?.startsWith('Private_Jetty_'))return 'V-'+e.name.slice(-2);
  return nameMap.get(e.name);
 }
 // The pontoon mesh is only two metres deep. Pick the full water footprint too,
 // including the empty slips. Ray/plane distance prevents reaching through land.
 const plane=new T.Plane(V(0,0,1),0),point=V();
 function hit(ray,first,ship){
  const e=first?.object.userData.active?.[first.instanceId];
  if(e?.room==='Yacht')return nameMap.get(ship?.name);
  const direct=resolve(e);
  if(direct)return direct;
  if(!ray.intersectPlane(plane,point)||first&&ray.origin.distanceTo(point)>first.distance+1.3)return;
  return berthSlots.find(({pos:[x,y],i})=>Math.abs(x-point.x)<6.23&&point.y<=y+1&&point.y>=y-(i===5?38:29))?.id;
 }
 let unit=null,outline=[];
 function focus(u){
  for(const part of gold.children)if(part.material===edge)part.geometry.dispose();
  gold.clear();outline=[];unit=u;
  if(!u)return;
  const [x,y]=u.pos,angle=u.berth?0:u.yaw*toRad;
  const a=u.berth?6.3:u.i===3?9.65:7.2,front=u.berth?(u.i===5?39:29):9,back=u.berth?1.25:8.6;
  outline=[[-a,-front],[a,-front],[a,back],[-a,back],[-a,-front]].map(([i,j])=>
   [x+i*Math.cos(angle)-j*Math.sin(angle),y+i*Math.sin(angle)+j*Math.cos(angle),u.berth?1.1:1.48]);
  if(!gpu)return;
  const path=new T.CurvePath();
  for(let i=0;i<4;i++)path.add(new T.LineCurve3(V(...outline[i]),V(...outline[i+1])));
  const ring=new T.Mesh(new T.TubeGeometry(path,96,u.berth?.085:.063,6,true),edge);
  ring.renderOrder=122;gold.add(ring);
  for(const g of groups){
   if(!['Residence','WaterVilla','TeakDeck','FlagshipBase','UpperStorey','VillaCeiling','VillaLounge','Berth','Yacht','Superyacht'].includes(g.key))continue;
   const entry=g.entries.find(e=>resolve(e)===u.id);
   if(!entry)continue;
   for(const m of g.meshes){
    const highlight=new T.Mesh(m.geometry,wash);
    highlight.matrixAutoUpdate=false;highlight.matrix.copy(entry.matrix);highlight.renderOrder=115;
    gold.add(highlight);
   }
  }
 }
 function view(u,ratio,fov){
  const angle=u.berth?-.64:u.yaw*toRad+.4,origin=V(...u.center);
  const dist=(u.berth?(u.i===5?40:30):24)/Math.tan(fov*Math.PI/360)*Math.max(1,.87/ratio);
  return [origin.clone().addScaledVector(V(Math.sin(angle),-Math.cos(angle),u.berth?1.45:.89).normalize(),dist),origin];
 }
 // Follow the same ellipses and 65 m end caps as strand() in the USD generator.
 const tip=Math.acos(-96/224),tideLines=[],collectors=[];
 function segments(n,coords){tideLines.push(Array.from({length:n+1},(_,i)=>coords(i/n)))}
 segments(212,u=>[310*Math.sin((2*u-1)*tip),-64+299*Math.cos((2*u-1)*tip),1.96]);
 for(const s of [-1,1]){
  segments(48,u=>[s*(235*Math.sin(tip)+75*Math.sin(tip+u*Math.PI)),
    -160+75*Math.cos(tip+u*Math.PI),1.96]);
  // Curve outside the overwater villas, keeping the jetties, cruise loop
  // and central 40 m navigation channel clear.
  segments(23,u=>[s*(160*Math.sin(tip)*(1-u)**2+224*(1-u)*u+101*u*u),
    (-160-75*Math.cos(tip))*(1-u)**2-254*(1-u)*u-73*u*u,1.85]);
  segments(30,u=>[s*(20+81*u),-73-13*Math.sin(Math.PI*u),1.85]);
 }
 for(const [zone,name,key,pos,yaw,rule] of D.entries){
  if(!['SolarRack','SkyDeck','Residence','WaterVilla','FlagshipBase'].includes(key))continue;
  const [dx,dy,dz,sx,sy]=({SolarRack:[0,0,2.23,18,5.7],SkyDeck:[-2,2,3.13,13,6],
   Residence:[-1.71,2.68,9.42,6.2,7.56],WaterVilla:[-1.51,2.56,9.11,5.6,7.2],FlagshipBase:[-.97,5.48,7.86,4.42,7.11]})[key];
  const r=yaw*toRad;
  collectors.push({pt:[pos[0]+dx*Math.cos(r)-dy*Math.sin(r),pos[1]+dx*Math.sin(r)+dy*Math.cos(r),pos[2]+dz],r,sx,sy,rule});
 }
 const time={value:0},shape=new T.Matrix4();
 let panels,active=0,grid,flat;
 const storm={value:0},shield={value:1};
 if(gpu){
  const count=tideLines.reduce((n,l)=>n+l.length-1,0);
  const barrier=new T.InstancedMesh(new T.BoxGeometry(1,1,1),new T.MeshStandardMaterial({
   color:0x166a60,metalness:.24,roughness:.41,emissive:0x054f42}),count);
  const pulse=new T.InstancedMesh(new T.BoxGeometry(1,1,1),new T.ShaderMaterial({
   uniforms:{time},depthWrite:false,transparent:true,vertexShader:`
    varying float band;
    void main(){band=sin(instanceMatrix[3].x*.042)+instanceMatrix[3].y*.058;
      gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}`,
   fragmentShader:`uniform float time;varying float band;
    void main(){float f=.5+.5*sin(band-time*2.4);gl_FragColor=vec4(.1+.59*f,1.,.69+.23*f,.65+.35*f);}`
  }),count);
  let j=0;
  for(const line of tideLines)for(let i=1;i<line.length;i++){
   const [x,y,z]=line[i-1],[a,b]=line[i],scale=Math.hypot(a-x,b-y);
   shape.makeRotationZ(Math.atan2(b-y,a-x)).scale(V(scale*.95,2.1,z+.42)).setPosition((x+a)*.5,(y+b)*.5,z*.5-.21);
   barrier.setMatrixAt(j,shape);
   shape.makeRotationZ(Math.atan2(b-y,a-x)).scale(V(scale*.95,2.38,.45)).setPosition((x+a)*.5,(y+b)*.5,z+.21);
   pulse.setMatrixAt(j++,shape);
  }
  pulse.renderOrder=96;walls.add(barrier,pulse);
  panels=new T.InstancedMesh(new T.PlaneGeometry(1,1),new T.ShaderMaterial({
   uniforms:{time},depthWrite:false,transparent:true,side:T.DoubleSide,vertexShader:`
    varying vec2 st;
    void main(){
     st=(uv-.5)*2.6+.5;
     gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position*2.6,1.);
    }`,
   fragmentShader:`uniform float time;varying vec2 st;
    void main(){float d=abs(fract(st.x*.52+st.y*.23-time*.46)-.5);
     float edge=min(min(st.x,st.y),min(1.-st.x,1.-st.y));float shine=1.-smoothstep(.01,.22,d);
     float halo=(1.-smoothstep(.44,1.29,length(st-.5)))*(.32+.13*sin(time*3.));
     float cell=step(0.,edge)*max(1.-smoothstep(.015,.06,edge),.33+.6*shine);
     gl_FragColor=vec4(1.,.72+shine*.21,.22+.39*shine,max(halo,cell));}`
  }),collectors.length);
  panels.frustumCulled=false;panels.renderOrder=94;sun.add(panels);
 }
 function frame({time:t,exterior,water}){
  const {S}=read();
  time.value=t;group.visible=!!exterior;
  sun.visible=S.climate===1&&S.solar;
  walls.visible=S.climate===2&&S.breakers;
  storm.value=Number(exterior&&S.climate===2);shield.value=+S.breakers;
  if(!gpu)return;
  if(storm.value&&!grid){
   flat=water.geometry;
   // Dense near the coast, coarser toward the horizon. The winter mesh stays untouched.
   grid=new T.PlaneGeometry(2,2,320,320);
   const pos=grid.attributes.position,spread=v=>v*540+Math.sign(v)*2560*Math.pow(Math.abs(v),14);
   for(let i=0;i<pos.count;i++)pos.setXY(i,spread(pos.getX(i)),spread(pos.getY(i)));
   grid.computeBoundingSphere();
  }
  if(grid)water.geometry=storm.value?grid:flat;
  if(unit)wash.opacity=.12+.026*Math.sin(t*2);
  if(sun.visible&&active!==S.n){
   active=S.n;let n=0;
   for(const {pt,r,sx,sy,rule} of collectors)if(rule<=S.n)panels.setMatrixAt(n++,shape.makeRotationZ(r).scale(V(sx,sy,1)).setPosition(...pt));
   panels.count=n;panels.instanceMatrix.needsUpdate=true;
  }
 }
 function paintCPU(ctx){
  if(!group.visible)return;
  function line(points,color,width){
   ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();let first=true;
   for(const xyz of points){const p=project(xyz);if(Math.abs(p.z)>1){first=true;continue}
    if(first)ctx.moveTo(p.x,p.y);else ctx.lineTo(p.x,p.y);first=false}
   ctx.stroke();
  }
  ctx.save();
  if(walls.visible)for(const l of tideLines)line(l,'#24ffbc',3+Math.sin(time.value*2));
  if(sun.visible)for(const {pt:[x,y,z],rule} of collectors)if(rule<=read().S.n)line([[x-3,y,z],[x+3,y,z]],'#ffe19a',4);
  if(unit)line(outline,'#ffe2a2',3);
  ctx.restore();
 }
 return {focus,view,hit,group,frame,storm,shield,paintCPU,get unit(){return unit}};
};
