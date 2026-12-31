// Run with node tests/boarding.cjs. Use the actual island, hulls, furniture,
// door meshes and tour clock shipped with the offline dashboard.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
for(const name of ['walkthrough','economics','villa-tour','villa-furnishing','boarding'])
  require('../investment/'+name+'.js');

const {seconds,approach,passage,shot,through,route}=AquaFinVillas;
const {design,doors,install}=AquaFinBoarding;
const near=(a,b,epsilon=1e-6)=>assert.ok(Math.abs(a-b)<epsilon,a+' differs from '+b);
const closeArray=(a,b)=>a.forEach((x,i)=>near(x,b[i]));

function timing(boat,big=false){
  const unit=boat?{berth:true,big,label:'Trial'}:{id:'V-01',pos:[0,0,1.052],yaw:0};
  for(const aspect of [.64,1,1.78,2.35]){
    const at=t=>shot(unit,t,aspect);
    const start=at(0),end=at(seconds),sill=at(seconds+approach);
    closeArray(start.eye,end.eye);closeArray(start.focus,end.focus);
    assert.equal(sill.doors,0);
    let angle=0,last=start.angle;
    for(let i=1;i<=320;i++){
      const current=at(seconds*i/320);
      assert.ok(current.angle>last&&current.eye[2]>15);
      angle+=current.angle-last;last=current.angle;
    }
    near(angle,360);
    let prev=sill;
    for(let i=1;i<=315;i++){
      const p=at(seconds+approach+passage*i/315);
      assert.ok(p.doors>=prev.doors);
      assert.ok(p.eye.every(Number.isFinite)&&p.focus.every(Number.isFinite));
      assert.ok(Math.hypot(...p.eye.map((n,k)=>n-prev.eye[k]))<.032,'smooth movement');
      assert.ok(Math.abs(p.yaw-prev.yaw)<.018,'continuous turn');
      if(boat?p.y<6.6:p.y>-1.95)near(p.doors,1);
      prev=p;
    }
    // First walking frame must exactly match the final camera location and view.
    const {x,y,yaw,pitch}=prev;
    closeArray(prev.eye,[x,y,boat?4.35:3.197]);
    const [dx,dy,dz]=prev.focus.map((v,i)=>v-prev.eye[i]);
    near(Math.cos(Math.atan2(dx,dy)-yaw),1);
    near(Math.atan2(dz,Math.hypot(dx,dy)),pitch);
  }
  const controls={},$=name=>controls[name]??={setAttribute(){},style:{setProperty(){}}};
  let pose,entered=0;
  const trip=route($,unit,false,(u,t,a,z,h)=>(pose=shot(u,t,1.4,a,z,h)).angle,()=>entered++);
  trip.tick(8.6);trip.adjust(77,12,.89);
  const prev=pose;
  $('goInside').onclick();
  closeArray(prev.eye,pose.eye);closeArray(prev.focus,pose.focus);
  // Manual entry follows the same exact path in under three seconds.
  trip.tick((approach+passage*.21)/3.6);
  assert.ok(pose.doors>0&&pose.doors<1);
  $('pauseVilla').onclick();const paused=pose;
  trip.tick(50);closeArray(paused.eye,pose.eye);near(paused.doors,pose.doors);
  $('replayVilla').onclick();near(pose.angle,0);near(pose.doors,0);
  trip.tick(seconds+approach+passage-.3);assert.equal(entered,0);
  trip.tick(.4);assert.equal(entered,1);
  trip.close();trip.tick(30);assert.equal(entered,1);
}

function clearance(T,D){
  // Sweep the camera between successive frames, including compact and extended
  // hull overhangs and the temporary villa shell with its open front.
  const mesh=k=>Object.fromEntries(Object.entries(D.models[k]).map(([n,[v,i]])=>
    [n,new T.BufferGeometry().setAttribute('position',new T.Float32BufferAttribute(v,3)).setIndex(i)]));
  const geos={Residence:mesh('Residence'),WaterVilla:mesh('WaterVilla')};
  AquaFinUnitTours.layouts(T,D,geos,{});
  const material=new T.MeshBasicMaterial({side:T.DoubleSide});
  const batch=(key,z=0)=>Object.entries(geos[key]||mesh(key)).map(([n,g])=>{
    const m=new T.Mesh(g,material);m.name=key+'.'+n;m.position.z=z;m.updateMatrixWorld();return m;
  });
  const ray=new T.Raycaster();
  for(const key of ['Residence','WaterVilla','FlagshipBase','Yacht','Superyacht']){
    const boat=key.endsWith('acht'),big=key==='Superyacht',unit={key,berth:boat,big,yaw:0,pos:[0,0,0]};
    const solid=boat?[...batch(key),...batch('MotorSuite')]:
      [...batch(key==='FlagshipBase'?key:key+'Entry',1.052),...batch('VillaLounge',1.497),...batch('VillaCeiling',1.497)];
    for(const [aspect,zoom,tilt,offset] of [[1.45,1,0,0],[.64,1.65,14,0],[1.5,.8,-4,3.5]]){
      let cur;
      for(let i=0;i<=72;i++){
        const t=seconds+approach*.18+(approach*.82+passage)*i/72;
        const p=shot(unit,t,aspect,offset,zoom,tilt),eye=new T.Vector3(...p.eye);
        if(cur){
          ray.set(cur,eye.clone().sub(cur).normalize());ray.far=eye.distanceTo(cur)+.06;
          const hit=ray.intersectObjects(solid,false)[0];
          assert.ok(!hit,key+' obstructed by '+hit?.object.name+' at '+t);
        }
        cur=eye;
      }
    }
  }
}

async function test(){
  const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
  const script=marker=>html.split(marker)[1].split('</script>')[0];
  const D=JSON.parse(script('id="resort">'));
  require('../investment/unpack.js');require('../investment/resort-pack.js');
  D.models=await AquaFinUnpack(AquaFinPack);
  const source=script('<script id="three" type="text/plain">');
  const T=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
  timing(false);timing(true);timing(true,true);
  clearance(T,D);
  for(const boat of [false,true]){
    const track=doors(T,new T.Scene(),null,boat),m=new T.Matrix4().makeRotationZ(.72).setPosition(10,24,1);
    for(const amount of [0,.5,1]){
      track.place(m,amount,true);
      const [left,right]=track.leaves.map(l=>l.position.x);
      near(left,-right);near(right,(.5+amount)*(boat?1.033:1.26));
    }
    track.place(null);assert.ok(!track.root.visible);
  }
  const scene=new T.Scene();
  const look=Object.fromEntries(Object.keys(D.materials).map(k=>[k,new T.MeshStandardMaterial()]));
  const meshes=Object.keys(D.models.MotorSuite).map(name=>{
    const m=new T.Mesh(undefined,look[name]);m.userData.name=name;return m;
  });
  const fit=install(T,D,scene,[{key:'MotorSuite',meshes}],look,null,true);
  const units=AquaFinEconomics.inventory(D.entries).filter(u=>u.berth);
  const ships=units.map(u=>[{name:u.yacht||'Preview yacht'},u])
    .concat(D.motion.filter(m=>m.model==='Cruiser').map(m=>[m,null]));
  const styles=[];
  for(const [ship,u] of ships){
    const s=design(ship,u);styles.push(s);
    assert.ok(s.name&&s.wood&&s.sheet&&s.sofa&&s.metal);
    const big=!!ship.poses||ship.name==='Yacht_05';
    const plan=(big?D.rooms.Yacht.decks:D.rooms.Yacht.compact)[0];
    const clear=(x,y)=>!plan.blocks.some(([l,r,b,t])=>x>l&&x<r&&y>b&&y<t);
    assert.ok(clear(.659,.69),'accessible galley');
    for(let i=0;i<=250;i++){
      const p=through(true,passage*i/250);
      assert.ok(clear(p.x,p.y),'clear aisle at '+[p.x,p.y]);
    }
    ship.matrix=new T.Matrix4().makeRotationZ(s.id*.29).setPosition(81+s.id,-7,.2);
    fit.show(ship,s,0);fit.show(ship,s,1);
    assert.equal(scene.children.length,3);
    const group=scene.children.find(c=>c.name.endsWith(' · '+s.name));
    assert.ok(group?.visible&&group.matrixWorld.equals(ship.matrix));
    for(const name of ['chart','coffee','alloy','screen','glass','cove','art','suede'])
      assert.ok(group.children.some(m=>m.name.endsWith(' · '+name)),s.name+' '+name);
    for(const m of group.children){
      for(const key of ['position','normal','uv'])assert.ok(m.geometry.attributes[key].array.every(Number.isFinite));
      assert.ok(m.geometry.index.array.every(i=>i<m.geometry.attributes.position.count));
    }
    const cove=group.children.find(m=>m.name.endsWith(' · cove')).material,light=cove.emissiveIntensity;
    assert.ok(fit.toggle());assert.ok(cove.emissiveIntensity>light);assert.ok(!fit.toggle());
    fit.show(null);
    assert.ok(!scene.children.some(c=>c.visible));
    assert.ok(meshes.every(m=>m.material===look[m.userData.name]));
  }
  for(const key of ['name','sheet','accent','drape','sofa'])assert.equal(new Set(styles.map(s=>s[key])).size,39,key);
  console.log('Passed glass-door timing, 15 camera clearance sweeps, 32 moorings, 4 previews, 3 cruising yachts, 39 themes and restoration.');
}
test().catch(e=>{console.error(e.name,String(e.message).slice(0,400),String(e.stack).split('\n').filter(l=>l.includes('boarding.cjs')).slice(0,2));process.exitCode=1});
