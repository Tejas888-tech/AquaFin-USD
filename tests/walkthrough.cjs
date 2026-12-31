// Run with node tests/walkthrough.cjs. Uses the exact Three.js and resort data
// shipped to the browser, including each unit's heading and the real deck edges.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
require('../investment/economics.js');
require('../investment/walkthrough.js');

async function test() {
  const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
  const script = marker => html.split(marker)[1].split('</script>')[0];
  const D = JSON.parse(script('id="resort">'));
  require('../investment/unpack.js');require('../investment/resort-pack.js');
  D.models=await AquaFinUnpack(AquaFinPack);
  const source = script('<script id="three" type="text/plain">');
  const T = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));
  const inventory = AquaFinEconomics.inventory(D.entries);
  const villas = inventory.filter(u => !u.berth);
  const berths = inventory.filter(u => u.berth);
  assert.equal(villas.length, 32);
  assert.equal(berths.length, 36);
  const geometry = {}, instances = {};
  for (const key of ['Residence','WaterVilla']) {
    geometry[key] = {};
    for (const [name,[xyz,indices]] of Object.entries(D.models[key])) {
      geometry[key][name] = new T.BufferGeometry()
        .setAttribute('position', new T.Float32BufferAttribute(xyz,3)).setIndex(indices);
    }
  }
  const layout = AquaFinUnitTours.layouts(T, D, geometry, instances);
  const { frame, pier } = layout;
  const entries = key => D.entries.filter(e => e[2] === key).map(([,name]) => ({name}));
  const expand = (key, items = entries(key)) => layout.expand({key,entries:items},items);
  const close = (a,b,msg) => assert.ok(Math.abs(a-b) < 1e-6, msg + ' ('+a+' vs '+b+')');
  const eq = (p,q,msg) => close(p.distanceTo(q),0,msg);
  const point = (room,xy,z=1.7) => new T.Vector3(...D.rooms[room].xyz)
    .add(new T.Vector3(xy[0],xy[1],z));
  const origin = point('Retreat',[0,0],0);
  const rooms = new Map();
  for (const [room,name,key,xyz] of D.interiors) {
    if (!AquaFinUnitTours.isVilla(room)) continue;
    if (!rooms.has(key)) rooms.set(key,[]);
    rooms.get(key).push({room,name,matrix:new T.Matrix4().setPosition(point(room,xyz,xyz[2]))});
  }
  for (const u of villas) {
    layout.configure(u);
    const id = u.id;
    const base = new T.Vector3(u.pos[0],u.pos[1],origin.z);
    eq(frame.world(origin.clone()),base,id+' ground alignment');
    const landing = key => frame.world(point(key,D.rooms[key].liftPath[0],0));
    eq(landing('Retreat').add(new T.Vector3(0,0,2.928)),landing('Guest'),id+' lift');
    for (const [room,xy] of [['Retreat',D.rooms.Retreat.start],['Guest',D.rooms.Guest.start],
                             ['Guest',D.rooms.Guest.bath.start],['Retreat',[1.57,2.89]]]) {
      const p = point(room,xy);
      const q = frame.world(p.clone());
      const expected = p.clone().sub(origin).applyAxisAngle(new T.Vector3(0,0,1),u.yaw*Math.PI/180).add(base);
      eq(q,expected,id+' '+room+' camera');
      eq(frame.plan(q),p,id+' collision space');
      close(frame.planeAt(p.y,new T.Plane()).distanceToPoint(q),0,id+' reflection plane');
    }
    const copy = id !== 'V-03';
    assert.equal(expand(u.key).some(e => e.name === u.name), !copy, id+' closed shell');
    for (const k of ['Residence','WaterVilla']) {
      const terrace = k+'Terrace';
      const shown = expand(terrace,instances[terrace]);
      assert.equal(shown.length,Number(k===u.key),id+' terrace');
      if (shown.length) {
        eq(new T.Vector3().setFromMatrixPosition(shown[0].matrix),new T.Vector3(...u.pos),id+' deck');
        assert.equal(geometry[terrace].Lagoon.index.count,geometry[k].Lagoon.index.count);
        assert.equal(geometry[terrace].DeckOak.attributes.position,geometry[k].DeckOak.attributes.position);
      }
    }
    for (const [key,items] of rooms) {
      const active = expand(key,items);
      assert.equal(active.length,items.length*(copy?2:1),id+' '+key);
      assert.ok(active.length <= layout.capacity(key,items));
      if (!copy) continue;
      const writes = [];
      const group = {entries:items, active, meshes:[{setMatrixAt(i,m){writes.push([i,m.clone()])}}]};
      for (let i=0; i<items.length; i++) {
        const m = items[i].matrix.clone();
        m.elements[14] += .64;
        layout.sync(group,i,m);
        const [index,pose] = writes[i];
        assert.equal(index,items.length+i);
        eq(new T.Vector3().setFromMatrixPosition(pose),frame.world(new T.Vector3().setFromMatrixPosition(m)),id+' animated '+key);
        assert.notEqual(items[i].matrix.elements[14],m.elements[14]);
      }
    }
  }
  const piers = D.entries.filter(e=>e[2]==='Pier').map(e=>e[3]);
  const boats = entries('Yacht');
  const empty = [];
  for (const u of berths) {
    layout.configure(u);
    assert.equal(frame.site,null);
    const p = pier.start(u);
    const finger = pier.at(p.x,p.y);
    assert.equal(finger?.name,u.name);
    close(p.z,finger.z+1.7,u.id+' pier eye height');
    const trunk = piers.reduce((a,b)=>Math.abs(p.x-a[0])<Math.abs(p.x-b[0])?a:b);
    const x = p.x, y = p.y;
    pier.move(p,0,-10);
    assert.ok(p.y <= y && p.y >= finger.b,u.id+' blocks water');
    pier.move(p,trunk[0]-p.x,y-p.y);
    close(p.x,trunk[0],u.id+' connected to main pier');
    pier.move(p,0,trunk[1]-p.y);
    close(p.y,trunk[1],u.id+' walk the main pier');
    pier.move(p,0,y-p.y);
    pier.move(p,x-p.x,0);
    close(p.x,x,u.id+' return to slip');
    assert.equal(pier.at(p.x,p.y).name,u.name);
    if (u.yacht) {
      const boat = D.entries.find(e=>e[1]===u.yacht);
      assert.equal(boat[2],u.id==='B-05'?'Superyacht':'Yacht');
      assert.ok(Math.abs(boat[3][0]-u.pos[0])<.1 && boat[3][1]<u.pos[1]);
    } else {
      empty.push(u.id);
      assert.equal(expand('Yacht',boats).length,boats.length);
      layout.configure(u,true);
      const active = expand('Yacht',boats);
      assert.equal(active.length,layout.capacity('Yacht',boats));
      assert.equal(active.at(-1),layout.sample);
      close(layout.sample.matrix.elements[12],u.pos[0],u.id+' preview');
    }
  }
  assert.deepEqual(empty,['B-09','B-18','B-27','B-36']);
  layout.configure(null);
  assert.equal(expand('Yacht',boats).length,boats.length);
  assert.equal(expand('ResidenceTerrace',instances.ResidenceTerrace).length,0);
  eq(frame.world(origin.clone()),origin,'original villa restored');
  console.log('Passed 32 villa placements, lifts and room transforms, 36 pier walks, 32 moorings and 4 temporary previews.');
}
test().catch(e => {console.error(e.name, String(e.message).slice(0,350));process.exitCode=1});
