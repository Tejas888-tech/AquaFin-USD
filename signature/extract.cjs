// Run with Node from the AquaFin project. Reuse the actual browser assets,
// camera choreography and distance-based pacing without screen capture.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'),read=n=>fs.readFileSync(path.join(root,n),'utf8');
const part=(s,a,b)=>{const i=s.indexOf(a),j=s.indexOf(b,i);assert(i>=0&&j>i,a);return s.slice(i,j)};
(async()=>{
 const html=read('index.html'),tour=read('voyage/tour.js');
 const moduleText=part(html,'id="three"','</script>').replace(/^[^>]*>/,'');
 const T=await import('data:text/javascript;base64,'+Buffer.from(moduleText).toString('base64'));
 const scene=new T.Scene(),scope={},shared={};
 scene.fog=new T.FogExp2(0xe8ebef,.0002);
 // Reference the original high-detail USD models, and export a single copy
 // of each primitive produced by the browser's seeded city generator.
 const coast=read('voyage/coast.js').replace('function scatter(key,pts,glassy=false){',
  'function scatter(key,pts,glassy=false){shared[key]=pts;return;');
 new Function('window','shared',coast)(scope,shared);
 const {stops,route,length}=scope.AquaFinCoast(T,scene,{}, {}, {uniforms:{}},false);
 assert(shared.Palace && shared.SailHotel && shared.Cayan && shared.Royal);
 scene.updateMatrixWorld(true);
 const world=new T.Matrix4().set(-1,0,0,0, 0,0,1,0, 0,1,0,0, 0,0,0,1);
 const shapes=[],ids=new Map(),instances=[],p=new T.Vector3(),q=new T.Quaternion(),s=new T.Vector3();
 const vec=v=>v.toArray(),quat=q=>[q.w,q.x,q.y,q.z];
 function emit(g,m,hex,glass){
  if(!ids.has(g.uuid)){
   const pos=Array.from(g.attributes.position.array);
   ids.set(g.uuid,shapes.length);
   shapes.push([pos,g.index?Array.from(g.index.array):Array.from({length:pos.length/3},(_,i)=>i),
     g.attributes.normal?Array.from(g.attributes.normal.array):[]]);
  }
  m.clone().premultiply(world).decompose(p,q,s);
  instances.push([ids.get(g.uuid),hex,glass,vec(p),quat(q),vec(s)]);
 }
 const border=new T.BoxGeometry(),unit=new T.Matrix4(),c=new T.Color();
 scene.traverse(o=>{
  if(!o.isMesh)return;
  for(let i=0;i<(o.isInstancedMesh?o.count:1);i++){
   const m=o.matrixWorld.clone();
   if(o.isInstancedMesh){o.getMatrixAt(i,unit);m.multiply(unit)}
   if(o.instanceColor)o.getColorAt(i,c);else c.copy(o.material.color);
   const glass=!!o.material.isShaderMaterial;
   emit(o.geometry,m,c.getHexString(),glass);
   // Convert the browser facade shader to physical floor edges and fins.
   if(glass && o.geometry.type==='BoxGeometry' && s.y>14 && Math.min(s.x,s.z)>5){
    const w=s.x,h=s.y,d=s.z;
    const bay=(x,y,z,a,b,k,t)=>emit(border,m.clone().multiply(
      new T.Matrix4().makeScale(1/w,1/h,1/d)).multiply(new T.Matrix4().makeTranslation(x,y,z))
      .scale(new T.Vector3(a,b,k)),t,false);
    const floors=Math.round(h/3.85);
    for(let j=1;j<floors;j++)bay(0,h*(j/floors-.5),0,w+.24,j%5?.21:.48,d+.24,j%5?'93a9b6':'c2c9ca');
    for(let j=1;j<w/4;j++)bay(w*(j/Math.ceil(w/4)-.5),0,0,.17,h,d+.1,'8294a0');
    for(let j=1;j<d/4;j++)bay(0,0,d*(j/Math.ceil(d/4)-.5),w+.1,h,.16,'8294a0');
   }
  }
 });
 const code=part(tour,' const clamp=',' const reduced=')+
   part(tour,' const places=',' const groupNames=')+
   part(tour,' const shots=',' function labelRide()')+
   part(tour,' function legAt',' // A camera walk')+`
   const cam=new T.PerspectiveCamera(62,16/9,.38,6100),boat=new T.Group(),rig=new T.Group();
   boat.add(rig);rig.add(cam);
   const qCalm=new T.Quaternion(),upAxis=V(0,1,0);
   let distance=0;
   return {places,step(time,dt){
    const u=distance/length,p=route.getPointAt(u),f=route.getTangentAt(u),angle=Math.atan2(-f.x,-f.z);
    const a=.397*p.x+.226*p.z-time*2.07,b=-.091*p.x+.28*p.z-time*1.73;
    const strength=.72+.56*Math.sin(pi*chapterTime(legAt(distance),distance))**2;
    const roll=strength*(.012*Math.sin(time*1.35)+.011*Math.cos(b));
    const pitch=strength*(.006*Math.cos(a)+.012*Math.sin(time*.933));
    boat.position.set(p.x,strength*(.052*Math.sin(a)+.087*Math.sin(b)),p.z);
    boat.rotation.set(pitch,angle,roll,'YXZ');
    rideCamera(p,angle);boat.updateMatrixWorld(true);
    const v=18*ridePace()*Math.min(1,.49+distance/170,.32+(length-distance)/134);
    const done=distance>=length,leg=legAt(distance);
    distance=Math.min(length,distance+v*dt);
    return {boat,cam,leg,done,v,u};
   }}`;
 const runner=new Function('T','$','reduced','pi','V','stops','route','length',code)(
    T,()=>null,false,Math.PI,(...a)=>new T.Vector3(...a),stops,route,length);
 const frames=[],chapters=[];
 const pose=m=>{m.decompose(p,q,s);return [vec(p),quat(q.normalize())]};
 for(let i=0;i<9000;i++){
  const {boat,cam,leg,done,v,u}=runner.step(i/15,1/15);
  if(!chapters[leg])chapters[leg]=[stops[leg].name,i*2];
  const ship=world.clone().multiply(boat.matrixWorld).multiply(world);
  frames.push([i*2,...pose(ship),...pose(world.clone().multiply(cam.matrixWorld)),cam.fov,v,u]);
  if(done)break;
 }
 assert.equal(chapters.length,11);assert.equal(frames.at(-1).at(-1),1);
 const tmp=path.join(root,'.isaac51');fs.mkdirSync(tmp,{recursive:true});
 const data=JSON.stringify({shapes,instances,shared,frames,chapters,places:runner.places});
 assert(!data.includes('null'));
 fs.writeFileSync(path.join(tmp,'coast-ride.json'),data);
 console.log(shapes.length,'shapes',instances.length,'instances',frames.length,'poses',chapters);
})().catch(e=>{console.error(e.message.slice(0,270),e.stack.slice(0,200));process.exitCode=1});
