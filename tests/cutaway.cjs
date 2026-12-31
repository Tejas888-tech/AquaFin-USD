// Run with node tests/cutaway.cjs. Use the actual Three.js camera, room
// collision geometry and berth inventory embedded in the published site.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
for(const mod of ['economics','walkthrough','villa-tour','villa-furnishing','cutaway'])
 require('../investment/'+mod+'.js');
async function check(){
 const html=fs.readFileSync(path.resolve(__dirname,'..','index.html'),'utf8');
 const script=marker=>html.split(marker)[1].split('</script>')[0];
 const D=JSON.parse(script('id="resort">'));
 const T=await import('data:text/javascript;base64,'+Buffer.from(script('<script id="three" type="text/plain">')).toString('base64'));
 const units=AquaFinEconomics.inventory(D.entries);
 const frame=AquaFinUnitTours.villaFrame(T,D);
 const {view,fit,layout}=AquaFinPlans;
 const camera=new T.PerspectiveCamera(52,1,.04,1800);
 const ground=AquaFinVillaFit.groundPlan(D.rooms.Retreat);
 const z=new T.Vector3(0,0,1);
 function section(key,big,point,yaw){
  const p=layout(key,big),r=D.rooms[p.room];
  const level=p.boat?(big?r.decks:r.compact)[p.mode-11]:key==='ground'?ground:r;
  const [l,rgt,b,t]=level.bounds;
  for(const pin of p.pins){
   const [x,y]=pin.eye||(pin.mode===8?r.bath:level).start;
   assert.ok(x>=l&&x<=rgt&&y>=b&&y<=t,pin.name+' inside floor');
   assert.ok(!level.blocks.some(([x1,x2,y1,y2])=>x>x1&&x<x2&&y>y1&&y<y2),pin.name+' must face a clear aisle');
  }
  if(key==='main')assert.equal(p.pins.some(pin=>pin.name==='Pool'),big);
  for(const [w,h,top,bottom] of [[350,510,148,95],[430,740,150,78],[704,658,115,70],[1300,690,130,76],[560,345,144,58]]){
   const f=fit(p,w,h,top,bottom);
   camera.aspect=w/h;
   view(camera,p,point,yaw,w,h,f);
   const project=(x,y,a)=>new T.Vector3(x,y,a).applyAxisAngle(z,yaw).add(point).project(camera);
   for(const x of p.box.slice(0,2))for(const y of p.box.slice(2)){
    const v=project(x,y,0);
    assert.ok(Math.abs(v.x)<1&&(1-v.y)*h/2>=top&&(1-v.y)*h/2<=h-bottom,key+' in frame');
    assert.ok(v.z>-1&&v.z<1&&project(x,y,p.height+.02).z< -1,key+' roof cut');
   }
   for(const pin of p.pins){
    const v=project(pin.x,pin.y,0),[x,y]=f.project(pin.x,pin.y);
    assert.ok(Math.abs((v.x+1)*w/2-x)<1e-5&&Math.abs((1-v.y)*h/2-y)<1e-5,pin.name+' pinned to plan');
   }
  }
 }
 const villas=units.filter(x=>!x.berth),berths=units.filter(x=>x.berth);
 assert.equal(villas.length,32);assert.equal(berths.length,36);
 for(const villa of villas){
  frame.place(villa);
  for(const key of ['ground','upper']){
   const {room}=layout(key);
   section(key,false,frame.world(new T.Vector3(...D.rooms[room].xyz)),frame.angle);
  }
 }
 for(const key of ['ocean','spa']){
  const p=layout(key);assert.ok(p.shared);
  section(key,false,new T.Vector3(...D.rooms[p.room].xyz),0);
 }
 const fleet=berths.map(u=>[u.yacht==='Yacht_05',u.pos,u.yaw*Math.PI/180]);
 for(const cruise of D.motion.filter(m=>m.model==='Cruiser'))fleet.push([true,[112,-127,0],fleet.length*.73]);
 assert.equal(fleet.length,39);
 for(const [big,pos,yaw] of fleet)for(const key of ['lower','main','bridge']){
  const point=new T.Vector3(...pos);point.z+=D.rooms.Yacht.levels[layout(key,big).mode-11];
  section(key,big,point,yaw);
 }
 console.log('Passed 32 two-floor villas, 2 shared spaces and 39 three-deck yachts at five viewport sizes. All room entrances clear.');
}
check().catch(e=>{console.error(e.message.slice(0,200),String(e.stack).split('\n').filter(l=>l.includes('cutaway.cjs')).slice(0,3));process.exitCode=1});
