// Exercise the browser's real 3D model and navigation logic with Node.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
require('../investment/economics.js');
require('../investment/walkthrough.js');
require('../investment/villa-tour.js');
require('../investment/villa-furnishing.js');

const {spec,shot,route,seconds,approach,passage,through} = AquaFinVillas;
const {clearSegment,groundPlan,install} = AquaFinVillaFit;
const close = (a,b,msg) => assert.ok(Math.abs(a-b) < 1e-5, msg+' ('+a+' vs '+b+')');

function flight(u,aspect,T,D) {
  const cam=new T.PerspectiveCamera();
  cam.up.set(0,0,1);
  const lagoon=D.models[u.key].Lagoon[0],points=[];
  for(let j=0;j<lagoon.length;j+=3)points.push(
    new T.Vector3().fromArray(lagoon,j).applyAxisAngle(cam.up,u.yaw*Math.PI/180).add(new T.Vector3(...u.pos)));
  assert.ok(points.length>0);
  const at = t => shot(u,t,aspect), p = at(0), q = at(seconds);
  for(let i=0;i<3;i++) close(p.eye[i],q.eye[i],u.id+' orbit closure');
  const heading = frame => Math.atan2(frame.eye[0]-u.pos[0],u.pos[1]-frame.eye[1]);
  let prev = heading(p), sum=0;
  for(let j=1;j<=240;j++){
    const frame=at(seconds*j/240);
    const next=heading(frame), step=Math.atan2(Math.sin(next-prev),Math.cos(next-prev));
    assert.ok(step>0 && step<.08 && frame.eye[2]>15 && frame.eye[2]<52,u.id+' elevated continuous arc');
    assert.ok(frame.focus.concat(frame.eye,frame.fov).every(Number.isFinite));
    if(j%4===0) {
      cam.fov=frame.fov;cam.aspect=aspect;
      cam.position.set(...frame.eye);cam.lookAt(...frame.focus);
      cam.updateProjectionMatrix();cam.updateMatrixWorld();
      for(const pt of points){
        const {x,y,z}=pt.clone().project(cam);
        assert.ok(Math.abs(x)<.95 && y>-.74 && y<.78 && Math.abs(z)<1,u.id+' pool in frame');
      }
    }
    sum+=step;prev=next;
  }
  close(sum,Math.PI*2,u.id+' 360 degrees around the actual plot');
  for(let j=1;j<=120;j++){
    const next=heading(at(seconds+approach*j/120));
    const step=Math.atan2(Math.sin(next-prev),Math.cos(next-prev));
    assert.ok(Math.abs(step)<.02,u.id+' no reverse spin on approach');
    prev=next;
  }
  const end=at(seconds+approach), a=u.yaw*Math.PI/180;
  [u.pos[0]+3.45*Math.sin(a),u.pos[1]-3.45*Math.cos(a),3.197].forEach((n,i)=>
    close(end.eye[i],n,u.id+' entry from pool terrace'));
  const nodes={};
  const $=k=>nodes[k]??={style:{setProperty(){}},setAttribute(){}};
  let entries=0, elapsed=0;
  const tour=route($,u,false,(unit,t,offset,zoom,tilt)=>{
    elapsed=t; return shot(unit,t,aspect,offset,zoom,tilt).angle;
  },()=>entries++);
  tour.tick(1);$('pauseVilla').onclick();tour.tick(2);
  close(elapsed,1,'paused');
  $('pauseVilla').onclick();tour.tick(1);close(elapsed,2,'resumed');
  tour.adjust(14,8,1.15);tour.tick(5);close(elapsed,2,'manual orbit');
  $('replayVilla').onclick();close(elapsed,0,'replay');
  tour.tick(seconds);assert.equal(entries,0);
  assert.equal($('villaDegrees').textContent,'360°');
  tour.tick(approach);tour.tick(.5);assert.equal(entries,0);
  assert.equal($('villaPhase').textContent,'Opening glass doors');
  tour.tick(passage-.5+.01);assert.equal(entries,1);
  tour.close();assert.equal($('villaOrbit').hidden,true);assert.equal($('goInside').onclick,null);
  const reduced=route($,u,true,()=>0,()=>entries++);
  reduced.tick(50);assert.equal(entries,1);
  $('goInside').onclick();assert.equal(entries,2);
  reduced.close();
}

function plan(room){
  const original=JSON.stringify(room);
  const {blocks,liftPath,bounds}=groundPlan(room);
  assert.equal(JSON.stringify(room),original,'preserve original room');
  const open=(x,y)=>!blocks.some(([a,b,c,d])=>a<x&&x<b&&c<y&&y<d);
  function canBoard(x,y){
    return liftPath.some(([u,v,,dist])=>Number.isFinite(dist)&&clearSegment(blocks,x,y,u,v));
  }
  const entrance=Array.from({length:91},(_,i)=>through(false,passage*i/90))
    .filter(p=>p.y>=-2.4).map(p=>[p.x,p.y]);
  const points=[...entrance,[1.14,1.7],[1.14,2.67],[1.57,2.89]];
  for(const [i,xy] of points.entries()){
    assert.ok(open(...xy)&&canBoard(...xy),'transfer to lift from '+xy);
    if(i>0)assert.ok(clearSegment(blocks,...points[i-1],...xy),'clear entrance '+xy);
  }
  for(const xy of [[-.60,-1.035],[.61,.37]])assert.ok(open(...xy)&&canBoard(...xy));
  for(const [x,y,next,d] of liftPath){
    assert.ok(open(x,y)&&Number.isFinite(d));
    if(next<0)continue;
    const [u,v,,cost]=liftPath[next];
    assert.ok(cost<d&&clearSegment(blocks,x,y,u,v),'unobstructed path to lift');
  }
  let count=0;
  for(let x=bounds[0]+.01;x<3.48;x+=.073)
    for(let y=bounds[2]+.01;y<bounds[3];y+=.073){
      if(!open(x,y))continue;
      assert.ok(canBoard(x,y),'lift reachable at '+[x,y]);
      count++;
    }
  return count;
}

async function test(){
  const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
  const script=marker=>html.split(marker)[1].split('</script>')[0];
  const D=JSON.parse(script('id="resort">'));
  require('../investment/unpack.js');require('../investment/resort-pack.js');
  D.models=await AquaFinUnpack(AquaFinPack);
  const source=script('<script id="three" type="text/plain">');
  const T=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
  const villas=AquaFinEconomics.inventory(D.entries).filter(u=>!u.berth);
  assert.equal(villas.length,32);
  for(const key of ['name','sheet','drape','accent','wood','front','sofa','metal']){
    assert.equal(new Set(villas.map(u=>spec(u.id)[key])).size,32,'unique '+key);
  }
  const count=plan(D.rooms.Retreat);
  const scene=new T.Scene(),frame=AquaFinUnitTours.villaFrame(T,D);
  const look=Object.fromEntries(Object.keys(D.materials).map(k=>[k,new T.MeshStandardMaterial()]));
  const before=new Map();
  const groups=['VillaLounge','VillaCeiling','MasterSuite','SmartCurtain','TwinBedroom','PalmA'].map(key=>({
    key, meshes:Object.entries(D.models[key]).map(([name,[xyz,indices]])=>{
      const g=new T.BufferGeometry().setAttribute('position',new T.Float32BufferAttribute(xyz,3)).setIndex(indices);
      const mesh=new T.Mesh(g,look[name]);mesh.userData={name,key};
      before.set(mesh,[g,look[name]]);
      return mesh;
    })
  }));
  const fit=install(T,D,scene,groups,look,null,true,frame);
  const shapes=new Set();
  for(const u of villas){
    for(const aspect of [.66,1,1.78,2.33])flight(u,aspect,T,D);
    frame.place(u);fit.show(u.id);
    assert.equal(scene.children.length,1,'one active kit only');
    const group=scene.children[0];
    assert.ok(group.visible && group.name.endsWith(spec(u.id).name));
    close(group.position.x,u.pos[0],'east coordinate');
    close(group.position.y,u.pos[1],'north coordinate');
    close(group.rotation.z,frame.angle,'heading');
    assert.ok(group.children.length<=26,'batched by material');
    for(const key of ['inset','doors','worktop','glass','trim','tv','alloy','cove','blue','art']){
      assert.ok(group.children.some(m=>m.name.endsWith(' '+key)),u.id+' with '+key);
    }
    shapes.add(group.children.map(m=>m.geometry.index.count).join(','));
    for(const {geometry:g} of group.children){
      for(const k of ['position','normal','uv'])assert.ok(g.attributes[k].array.every(Number.isFinite),u.id+' '+k);
      assert.ok(g.index.array.every(i=>i<g.attributes.position.count),u.id+' panel indices');
    }
    const palms=groups.at(-1).meshes[0].material;
    assert.ok(palms.clippingPlanes.every(p=>p.distanceToPoint(frame.world(new T.Vector3(...D.rooms.Guest.xyz).add(new T.Vector3(0,0,1))))<0));
    assert.ok(palms.clippingPlanes.some(p=>p.distanceToPoint(frame.world(new T.Vector3(...D.rooms.Guest.xyz).add(new T.Vector3(12,0,1))))>0));
    fit.show(null);
    assert.ok(!group.visible);
    for(const [mesh,[g,m]] of before)assert.ok(mesh.geometry===g && mesh.material===m,'original exterior bindings');
  }
  assert.ok(shapes.size>=8);
  console.log('Passed 32 distinct villas, 128 aerial camera paths, '+count+' lift approaches, furnishing geometry and exterior restoration.');
}
test().catch(e=>{console.error(e.name,String(e.message).slice(0,400),String(e.stack).split('\n').filter(l=>l.includes('villas.cjs')).slice(0,2));process.exitCode=1});
