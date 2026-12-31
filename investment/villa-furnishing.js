/* Villa fit-out. All measurements are metres in the original Z-up floor plan.
   Only the current walk-in unit needs these material batches. */
(function(root){
'use strict';
const tau=Math.PI*2;
const variants=root.AquaFinVillas;

function clearSegment(blocks,x,y,u,v){
 for(const [l,h,b,t] of blocks){
  let lo=0,hi=1;
  for(const [p,q,a,z] of [[x,u,l,h],[y,v,b,t]]){
   if(p===q){if(p<=a||p>=z){hi=-1;break}}
   else{
    const m=(a-p)/(q-p),n=(z-p)/(q-p);
    lo=Math.max(lo,Math.min(m,n));hi=Math.min(hi,Math.max(m,n));
   }
  }
  if(hi-lo>1e-7)return false;
 }
 return true;
}

// Build the shortest unobstructed paths to the lift from the actual furniture
// bounds. A route from the coffee bar must never pass through the appliances.
function groundPlan(r){
 const b=r.blocks.map(a=>a.slice());
 b[2]=[-3.7,-2.19,-1.22,.85];
 b[3]=[-2.12,-1.04,-1.10,.84];
 b[5]=[1.66,3.15,-1.21,.21];
 b.push([-3.68,.55,1.19,2.55]);
 const [l,h,bot,top]=r.bounds,[u,v]=r.liftPath[0],nodes=[[u,v,-1,0]];
 for(const [x0,x1,y0,y1] of b)for(const x of [x0-.033,x1+.033])for(const y of [y0-.033,y1+.033]){
  if(x<l||x>h||y<bot||y>top||b.some(([a,c,d,e])=>a<x&&x<c&&d<y&&y<e))continue;
  nodes.push([x,y,-1,Infinity]);
 }
 const done=new Set();
 for(;;){
  let best=-1,cost=Infinity;
  nodes.forEach((n,i)=>{if(!done.has(i)&&n[3]<cost){best=i;cost=n[3]}});
  if(best<0)break;
  done.add(best);
  const [x,y]=nodes[best];
  nodes.forEach((n,i)=>{
   if(done.has(i))return;
   const total=cost+Math.hypot(x-n[0],y-n[1]);
   if(total<n[3]&&clearSegment(b,x,y,n[0],n[1])){n[2]=best;n[3]=total}
  });
 }
 return {...r,blocks:b,liftPath:nodes};
}

function ceilingGeometry(g,name){
 if(!['Opal','Brass','SatinGold'].includes(name))return g;
 // Align the existing living-room pendants with the new coffee-table centre.
 // The bedroom has its own sconces, so omit the second hanging lamp there.
 const copy=g.clone(),p=copy.attributes.position,index=copy.index.array,tris=[];
 for(let i=0;i<index.length;i+=3){
  const a=index[i],b=index[i+1],c=index[i+2];
  if(p.getY(a)>4&&p.getZ(a)<2.4)continue;
  tris.push(a,b,c);
 }
 copy.setIndex(tris);
 for(let i=0;i<p.count;i++){
  const y=p.getY(i),x=p.getX(i);
  if(y>0&&y<.8&&x< -1.12&&x> -1.88){
   p.setY(i,y-.54);p.setZ(i,2.45-(2.45-p.getZ(i))*.76);
  }
 }
 copy.computeBoundingSphere();return copy;
}

// Re-space the existing upholstered pieces. The original indexed mesh is
// retained for the exterior and is never modified in-place.
function loungeGeometry(g,name){
 const plants=['Leaves','Palm','Frond','Shade'];
 const tables=['Calacatta','SatinGold','Emerald','Linen','Leather','Stem','OrchidBlush','OrchidRose','Magenta','LampShell','Milk','Brass'];
 if(![...plants,...tables,'DarkOak','Velvet','Malachite','SeaSilk','Parchment','Dune','Biscuit','Weave'].includes(name))return g;
 const copy=g.clone(),p=copy.attributes.position,index=copy.index.array,tris=[];
 for(let k=0;k<index.length;k+=3){
  const a=index[k],b=index[k+1],c=index[k+2];
  const x=(p.getX(a)+p.getX(b)+p.getX(c))/3,y=(p.getY(a)+p.getY(b)+p.getY(c))/3;
  const z=(p.getZ(a)+p.getZ(b)+p.getZ(c))/3;
  if(plants.includes(name)||name==='Malachite'&&x>3.4||
    (x<-.6&&y>1.91&&['Linen','Malachite','SeaSilk','SatinGold'].includes(name))||
    (x< -2.34&&y>1.4&&z>.005&&['Calacatta','SatinGold','Brass'].includes(name)))continue;
  tris.push(a,b,c);
 }
 copy.setIndex(tris);
 for(let i=0;i<p.count;i++){
  let x=p.getX(i),y=p.getY(i),z=p.getZ(i);
  if((name==='Velvet'||name==='Biscuit'||name==='DarkOak'&&z<.16)&&x>1.9&&x<3.29&&y<-.05){
   p.setX(i,x-.249);p.setY(i,y*.81+.128);
  }else if(['Parchment','Dune','Biscuit','Weave'].includes(name)&&x<0){
   p.setY(i,(y+1.04)*.626-1.065);
  }else if(tables.includes(name)&&x> -2.2&&x<-.72&&y>-.56&&y<1.33&&z>.018){
   p.setY(i,y-.54);
  }else if(x>3&&['Milk','Stem','LampShell','OrchidBlush','OrchidRose','Magenta'].includes(name)){
   p.setZ(i,.58+(z-.58)*.58);
  }
 }
 copy.computeBoundingSphere();
 return copy;
}

// Width follows the existing opening/closing transform. The pleat density,
// gathered waist and hem change independently of the textile colour.
function drapery(T,s){
 const pos=[],uv=[],indices=[],across=100,down=26;
 for(let j=0;j<=down;j++)for(let i=0;i<=across;i++){
  const u=i/across,v=j/down,f=s.fold;
  const waist=Math.exp(-(((v-.39)/.17)**2));
  const width=1.012*(1+(f===1?-.096*waist:f===2?.039*(1-v):f===3?.068*Math.sin(v*Math.PI):0));
  const phase=tau*(u*[8,6,11,7][f]+.037*Math.sin(3*v+u*8));
  const depth=.056*(1-.17*v)*(1-(f===1?.58*waist:0));
  pos.push((u-.5)*width,depth*(Math.sin(phase)+.25*Math.cos(phase*2)),.025+2.363*v+.011*(1-v)*Math.cos(phase));
  uv.push(u,v*2.4);
  if(i&&j){const k=j*(across+1)+i;indices.push(k-across-2,k-across-1,k,k-across-2,k,k-1)}
 }
 const g=new T.BufferGeometry();
 g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
 g.setIndex(indices);g.computeVertexNormals();g.computeBoundingSphere();return g;
}

// Draw the art and woven borders as local material maps. No image requests
// are required when a buyer opens the dashboard offline.
function artwork(ctx,w,h,s,tv){
 const gradient=ctx.createLinearGradient(0,0,0,h);
 gradient.addColorStop(0,tv?'#25495c':'#'+s.accent);gradient.addColorStop(.52,tv?'#f8cda2':'#'+s.sheet);
 gradient.addColorStop(1,'#fff2ca');ctx.fillStyle=gradient;ctx.fillRect(0,0,w,h);
 const phase=.27+s.id*.123;
 ctx.fillStyle='#ffe5b2';ctx.beginPath();ctx.arc(w*(.47+.24*Math.sin(phase)),h*.379,h*.138,0,tau);ctx.fill();
 for(let i=0;i<6;i++){
  ctx.beginPath();ctx.moveTo(0,h);
  for(let x=0;x<=w;x+=2){
   const u=x/w,y=.48+i*.085+.082*Math.sin(u*6+i*1.06+phase)+.021*Math.cos(u*13+phase*3);
   ctx.lineTo(x,y*h);
  }
  ctx.lineTo(w,h);ctx.closePath();
  ctx.fillStyle=tv?['#bd8169','#915e55','#68545b','#484761','#2c4051','#172f3b'][i]:'#'+[s.wood,s.metal,s.drape,s.accent,s.wood,s.accent][i];
  ctx.fill();
 }
}
function fabric(ctx,w,h,s,base,trim){
 ctx.fillStyle='#'+base;ctx.fillRect(0,0,w,h);ctx.strokeStyle='#'+trim;
 ctx.lineWidth=2;ctx.globalAlpha=.28;
 const p=s.pattern;
 for(let i=-1;i<10;i++)for(let j=-1;j<10;j++){
  const x=i*w/8,y=j*h/8,r=w/16;
  ctx.beginPath();
  if(p===0){ctx.moveTo(x,y);ctx.lineTo(x+r,y+r);ctx.lineTo(x+2*r,y);ctx.lineTo(x+r,y-r);ctx.closePath()}
  else if(p===1){ctx.arc(x,y,r,0,tau);ctx.moveTo(x+2*r,y+r);ctx.arc(x+r,y+r,r,0,tau)}
  else if(p===2){ctx.moveTo(x,y);ctx.lineTo(x+r,y-r);ctx.lineTo(x+2*r,y);ctx.moveTo(x,y+7);ctx.lineTo(x+r,y-r+7);ctx.lineTo(x+2*r,y+7)}
  else{ctx.strokeRect(x+5,y+5,r*2-10,r*2-10);ctx.strokeRect(x+10,y+10,r*2-20,r*2-20)}
  ctx.stroke();
 }
 ctx.globalAlpha=.08;ctx.fillStyle='#100b06';
 for(let i=0;i<w;i+=3)ctx.fillRect(i,0,1,h);
 for(let j=0;j<h;j+=3)ctx.fillRect(0,j,w,1);
 ctx.globalAlpha=1;
}
function createKit(T,D,scene,look,studio,gpu,s,build=buildVilla){
 const collection=build===buildVilla?'Villa':'Yacht';
 const group=new T.Group();group.name=collection+' furnishings · '+s.name;
 const materials={},batches=new Map(),textures=[],parts=[];
 const textured=(width,height,paint)=>{
  if(!gpu||typeof document==='undefined')return null;
  const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
  paint(canvas.getContext('2d'),width,height);
  const t=new T.CanvasTexture(canvas);
  t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=4;
  textures.push(t);return t;
 };
 function finish(name,hex,rough=.44,metal=0,glow=0,source=null,tex=null){
  const color=new T.Color('#'+hex);
  if(tex)color.set(0xffffff);else if(source?.map)color.multiplyScalar(1/.456411);
  const mat=new T.MeshStandardMaterial({color,roughness:rough,metalness:metal,
   side:T.DoubleSide,envMap:studio||null,envMapIntensity:metal?.87:.21,
   emissive:color,emissiveIntensity:glow,map:tex||source?.map||null,normalMap:source?.normalMap||null});
  if(source?.normalMap)mat.normalScale.copy(source.normalScale).multiplyScalar(.45);
  materials[name]=mat;
 }
 finish('doors',s.front,.29,.035);finish('inset',s.wood,.38,0,0,look.Oak);
 finish('rib',s.wood,.56,0,0,look.DarkOak);finish('trim',s.metal,.22,.78);
 finish('alloy','b8bab8',.24,.78);finish('black','141c22',.24,.18);
 finish('screen','111921',.135,.37);finish('rubber','111519',.67);
 finish('glass','30414a',.155,.57);finish('ceramic','f7f3ea',.19,.055);
 finish('worktop',s.darkStone?'514846':'faf8f5',.18,.06,0,look.Calacatta);
 finish('splash',s.darkStone?'423c39':'f9f3eb',.24,.025,0,s.style===6?look.FeatureStone:look.Calacatta);
 finish('cove','ffd39a',.21,0,2.18);finish('blue','8bdbf5',.2,0,1.15);
 finish('linen',s.sheet,.72,0,0,look.Sheets);finish('suede',s.accent,.68,0,0,look.Velvet);
 finish('leaf','427143',.61);finish('coffee','693a22',.31);
 finish('art',s.accent,.64,0,.04,null,textured(512,512,(c,w,h)=>artwork(c,w,h,s,false)));
 finish('tv','274754',.18,.035,.43,null,textured(768,432,(c,w,h)=>artwork(c,w,h,s,true)));
 finish('woven',s.accent,.7,0,0,null,textured(512,512,(c,w,h)=>fabric(c,w,h,s,s.accent,s.sheet)));
 finish('plaid',s.sheet,.76,0,0,null,textured(512,512,(c,w,h)=>fabric(c,w,h,s,s.sheet,s.accent)));
 // Assemble in local coordinates, then batch by finish. A cabinet containing
 // dozens of flutes or a grill with 40 slots costs a single draw per finish.
 function put(material,g,x,y,z,rx=0,ry=0,rz=0,uvMode='natural'){
  if(rx)g.rotateX(rx);if(ry)g.rotateY(ry);if(rz)g.rotateZ(rz);g.translate(x,y,z);
  if(!batches.has(material))batches.set(material,{xyz:[],n:[],uv:[],f:[]});
  const out=batches.get(material),start=out.xyz.length/3;
  const {position:p,normal:n,uv}=g.attributes;
  for(let i=0;i<p.count;i++){
   const X=p.getX(i),Y=p.getY(i),Z=p.getZ(i);
   out.xyz.push(X,Y,Z);out.n.push(n.getX(i),n.getY(i),n.getZ(i));
   if(uvMode==='surface'){
    const top=Math.abs(n.getZ(i))>.6,side=Math.abs(n.getX(i))>.6;
    const wood=material==='inset'||material==='rib';
    const u=side?Y:X,v=top?Y:Z;
    out.uv.push(wood?v/1.73:u/1.71,wood?u/.89:v/1.32);
   }else out.uv.push(uv?.getX(i)||0,uv?.getY(i)||0);
  }
  if(g.index){for(const i of g.index.array)out.f.push(i+start)}
  else for(let i=0;i<p.count;i++)out.f.push(start+i);
  g.dispose();
 }
 const box=(m,x,y,z,a,b,c,angle=0)=>put(m,new T.BoxGeometry(a,b,c),x,y,z,0,0,angle,
  ['worktop','splash','inset','rib'].includes(m)?'surface':'natural');
 const plane=(m,x,y,z,w,h,rz=0)=>put(m,new T.PlaneGeometry(w,h),x,y,z,Math.PI/2,0,rz);
 const rod=(m,a,b,r=.009,r2=r,segments=14)=>{
  const v=new T.Vector3(...b).sub(new T.Vector3(...a));
  const g=new T.CylinderGeometry(r2,r,v.length(),segments);
  g.applyQuaternion(new T.Quaternion().setFromUnitVectors(new T.Vector3(0,1,0),v.normalize()));
  put(m,g,...a.map((x,i)=>(x+b[i])*.5));
 };
 const ball=(m,x,y,z,a,b=a,c=a,rot=0)=>put(m,new T.SphereGeometry(1,16,10).scale(a,b,c),x,y,z,0,0,rot);
 const ring=(m,x,y,z,r,b=.003,rx=0,rz=0)=>put(m,new T.TorusGeometry(r,b,7,36),x,y,z,rx,0,rz);
 const line=(m,points,r)=>put(m,new T.TubeGeometry(new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p))),24,r,9,false),0,0,0);
 function rounded(m,x,y,z,w,depth,h,r=.025,rz=0){
  const a=w/2,b=h/2,q=new T.Shape();
  q.moveTo(-a+r,-b);q.lineTo(a-r,-b);q.quadraticCurveTo(a,-b,a,-b+r);q.lineTo(a,b-r);q.quadraticCurveTo(a,b,a-r,b);
  q.lineTo(-a+r,b);q.quadraticCurveTo(-a,b,-a,b-r);q.lineTo(-a,-b+r);q.quadraticCurveTo(-a,-b,-a+r,-b);
  const bevel=Math.min(.004,depth*.18,r*.2);
  const g=new T.ExtrudeGeometry(q,{depth:depth-2*bevel,bevelEnabled:true,bevelSize:bevel,bevelThickness:bevel,bevelSegments:2,curveSegments:5});
  g.translate(0,0,-(depth-2*bevel)/2);
  put(m,g,x,y,z,Math.PI/2,0,rz);
 }
 const tools={T,box,plane,rod,ball,ring,line,rounded,put,finish,textured};
 build(tools,s);
 return combine();
 function combine(){
  for(const [key,data] of batches){
   if(!data.xyz.length)continue;
   const geo=new T.BufferGeometry();
   geo.setAttribute('position',new T.Float32BufferAttribute(data.xyz,3));
   geo.setAttribute('normal',new T.Float32BufferAttribute(data.n,3));
   geo.setAttribute('uv',new T.Float32BufferAttribute(data.uv,2));
   geo.setIndex(data.f);geo.computeBoundingSphere();
   const mesh=new T.Mesh(geo,materials[key]);mesh.name=collection+' · '+key;
   mesh.castShadow=!['blue','cove','tv','art','chart'].includes(key);mesh.receiveShadow=true;
   group.add(mesh);parts.push(mesh);
  }
  group.visible=false;scene.add(group);
  return {group,materials,parts,dispose(){
   scene.remove(group);for(const m of parts)m.geometry.dispose();
   for(const m of Object.values(materials))m.dispose();
   for(const t of textures)t.dispose();
  }};
 }
}

function buildVilla({T,box,plane,rod,ball,ring,line,rounded,put},s){
 // Galley wall 3.78 m. The wet and cooking zones trade places between
 // left- and right-handed layouts. Clear counter height is 910 mm.
 const X=x=>s.mirror?-3-x:x;
 const fridge=X(-3.045),oven=X(-2.395),coffee=X(-1.77),hob=X(-1.034),sink=X(-.125);
 const high=s.style===0||s.mirror;
 const front=high?'doors':'inset',low=s.style===1||s.style===7?'inset':'doors';
 box('black',-1.50,1.81,.084,3.76,.45,.16);
 box('trim',-1.50,1.572,.084,3.75,.01,.017);
 box('inset',-1.50,1.755,2.364,3.78,.56,.116);
 box('rubber',-1.50,1.766,2.3,3.77,.49,.036);
 for(const edge of [-3.382,.382]){
  box('inset',edge,1.76,1.22,.038,.614,2.36);
  box('trim',edge,1.445,1.225,.018,.01,2.34);
 }
 function panel(m,x,z,w,h,y=1.445){
  box(m,x,y,z,w,.033,h);
  if(s.style===2||s.style===6||s.style===3){
   for(const sign of [-1,1]){
    box('trim',x+sign*(w/2-.029),y-.018,z,.004,.006,h-.05);
    box('trim',x,y-.019,z+sign*(h/2-.026),w-.052,.006,.004);
   }
  }
 }
 function pull(x,z,w,y=1.408,m='trim'){
  rod(m,[x-w*.5,y,z],[x+w*.5,y,z],.007);
  for(const sign of [-1,1])rod(m,[x+sign*w*.42,y,z],[x+sign*w*.42,y+.032,z],.006);
 }
 function digits(x,y,z,text,unit=.008){
  let xx=x-(text.length-1)*unit*.86;
  for(const ch of text){
   if(ch===':'){
    for(let k of [-.44,.44])box('blue',xx,y,z+k*unit,.002,.002,.002);
   }else{
    const mask=[119,36,93,109,46,107,123,37,127,111][Number(ch)]||0;
    for(const [i,[dx,dz]] of [[0,1],[-.52,.5],[.52,.5],[0,0],[-.52,-.5],[.52,-.5],[0,-1]].entries())
     if(mask&(1<<i))box('blue',xx+dx*unit,y,z+dz*unit,(dx?.132:.92)*unit,.0015,(dx?.9:.135)*unit);
   }
   xx+=1.72*unit;
  }
 }
 // Fridge/freezer with two tall doors, inset water dispenser and vented plinth.
 box('black',fridge,1.778,1.208,.639,.586,2.18);
 const cladding=s.style%3===0?'alloy':front;
 for(const k of [-1,1]){
  panel(cladding,fridge+k*.158,1.314,.311,1.286);
  const x=fridge+k*.048;
  rod('trim',[x,1.386,.819],[x,1.386,1.763],.009);
  for(const z of [.833,1.749])rod('trim',[x,1.386,z],[x,1.439,z],.008);
 }
 panel(cladding,fridge,.392,.626,.53);pull(fridge,.594,.44);
 panel(front,fridge,2.134,.628,.336);
 rounded('black',fridge-.176,1.415,1.219,.161,.023,.32,.013);
 box('alloy',fridge-.176,1.396,1.104,.154,.066,.011);
 digits(fridge-.176,1.398,1.333,'04');digits(fridge+.173,1.422,1.737,'18');
 // Stacked appliances with separate door gaskets, racks, timer and steel trim.
 box('rubber',oven,1.77,1.21,.635,.572,2.20);
 panel(front,oven,.357,.624,.451);panel(front,oven,1.978,.624,.645);
 for(const [z,h,micro] of [[.897,.59,false],[1.429,.438,true]]){
  rounded('alloy',oven,1.449,z,.614,.041,h,.009);
  rounded('black',oven,1.418,z,.602,.024,h-.016,.012);
  const cy=z-.057;
  rounded('glass',oven,1.398,cy,.504,.014,h-.193,.018);
  rounded('screen',oven,1.389,cy,.469,.005,h-.222,.016);
  for(let j=-1;j<=1;j++)box('glass',oven,1.385,cy+j*.055,.445,.002,.004);
  if(!micro)for(let k=0;k<10;k++)box('rubber',oven+(k-4.5)*.043,1.382,cy-.071,.002,.003,.123);
  pull(oven,z+h/2-.123,.531,1.353,'alloy');
  for(const k of [-1,1]){
   const x=oven+.223*k;
   rod('alloy',[x,1.412,z+h/2-.059],[x,1.38,z+h/2-.059],.027,.025,24);
   box('black',x,1.377,z+h/2-.045,.002,.003,.015);
  }
  digits(oven,1.401,z+h/2-.053,micro?'00:30':'180',.009);
  for(let k=0;k<3;k++)box('alloy',oven,1.404,z-h/2+.015+k*.006,.558,.002,.002);
 }
 const bench=X(-.862),width=2.43;
 box('inset',bench,1.751,.51,width,.531,.768);
 box('worktop',bench,1.743,.89,width+.023,.643,.045);
 box('trim',bench,1.439,.859,width,.011,.009);
 box('splash',bench,1.994,1.608,width,.054,1.471);
 for(let j=0;j<4;j++){
  const x=X(-1.774+j*.607);
  if(j>=2){
   panel(low,x,.484,.6,.714);
   if(s.style===5||s.style===6)for(let k=-12;k<=12;k++)box('rib',x+k*.022,1.421,.48,.011,.012,.681);
   pull(x,.792,.38);
  }else{
   for(const [z,h] of [[.285,.304],[.545,.192],[.755,.197]]){
    panel(low,x,z,.6,h);
    if(s.style&2)pull(x,z+.036,.33);
    else box('trim',x,1.424,z+h*.5-.025,.577,.013,.006);
   }
  }
 }
 // Concealed upper storage with a lit coffee niche and plate display.
 for(const [x,w] of [[coffee,.60],[sink,.914]]){
  const open=x===coffee||s.style%3===2;
  const lower=open?1.917:1.64;
  box('inset',x,1.844,(2.31+lower)/2,w,.358,2.31-lower);
  const n=w>.8?2:1;
  for(let k=0;k<n;k++){
   const a=x+(k-(n-1)/2)*w/n;
   panel(front,a,(2.31+lower)/2,w/n-.009,2.30-lower,1.656);
   if(s.style===1||s.style===4)for(let c=-8;c<=8;c++)box('rib',a+c*.024,1.634,(2.31+lower)/2,.013,.018,2.284-lower);
  }
  if(open){
   box('inset',x,2.003,1.781,w,.032,.30);
   box('inset',x,1.874,1.617,w,.30,.032);box('trim',x,1.724,1.616,w,.014,.017);
   for(let i=-1;i<=1;i++){
    const a=x+i*w*.27;
    rod(i===0?'ceramic':'glass',[a,1.841,1.637],[a,1.841,1.801-i*.023],.055,.054,22);
    rod('trim',[a,1.841,1.80-i*.023],[a,1.841,1.817-i*.023],.057);
   }
  }
  box('cove',x,1.729,1.599,w,.033,.008);
  if(open)box('cove',x,1.733,1.912,w,.021,.009);
 }
 // Induction zones, controls, handle, lidded saucepan and extractor chimney.
 rounded('black',hob,1.734,.919,.695,.01,.012,.004);
 box('screen',hob,1.74,.921,.71,.501,.015);
 for(const side of [-1,1])for(const row of [-1,1]){
  const x=hob+side*.165,y=1.758+row*.115,r=row===side?.101:.083;
  ring('alloy',x,y,.931,r,.0019);ring('glass',x,y,.932,r*.9,.0014);
  box('alloy',x,y,.931,.014,.002,.002);box('alloy',x,y,.931,.002,.014,.002);
 }
 for(let k=-5;k<=5;k++)box(k===0?'blue':'alloy',hob+k*.023,1.531,.931,.012,.003,.002);
 const pan=hob-.165;
 rod('alloy',[pan,1.874,.93],[pan,1.874,1.059],.093,.106,32);
 ring('trim',pan,1.874,1.061,.104,.004);
 ball('glass',pan,1.874,1.062,.103,.103,.022);
 rod('rubber',[pan,1.874,1.083],[pan,1.874,1.107],.018);
 rod('black',[pan-.077,1.854,1.026],[pan-.258,1.73,1.075],.013,.016);
 const hood=s.style===0||s.style===2?'alloy':s.style===4?'trim':'black';
 box(hood,hob,1.873,2.092,.383,.336,.624);
 box(hood,hob,1.812,1.807,.771,.462,.108);
 box('screen',hob,1.572,1.796,.766,.013,.054);
 box('trim',hob,1.554,1.762,.788,.022,.009);
 for(let k=-2;k<=2;k++)ball('blue',hob+.021*k,1.561,1.797,.003);
 for(let k=0;k<17;k++)box('rubber',hob,1.661+k*.017,1.749,.489,.006,.006);
 for(const d of [-1,1])rod('cove',[hob+d*.316,1.667,1.741],[hob+d*.316,1.667,1.754],.036);
 // Basin, rim, strainer and high-arc mixer.
 rounded('alloy',sink,1.74,.922,.507,.013,.014,.005);
 box('alloy',sink,1.751,.918,.574,.397,.009);
 box('glass',sink,1.751,.924,.532,.362,.005);
 box('rubber',sink,1.752,.928,.478,.314,.004);
 rod('alloy',[sink,1.754,.929],[sink,1.754,.932],.041);
 for(let i=-2;i<=2;i++)box('rubber',sink+.01*i,1.754,.934,.004,.05,.002);
 rod('trim',[sink,1.916,.91],[sink,1.916,1.065],.025);
 line('trim',[[sink,1.916,1.027],[sink,1.916,1.287],[sink,1.859,1.361],[sink,1.731,1.318],[sink,1.721,1.228]],.014);
 rod('alloy',[sink,1.721,1.231],[sink,1.721,1.195],.018);
 rod('trim',[sink+.032,1.916,1.017],[sink+.085,1.916,1.017],.01);
 rod('trim',[sink+.085,1.916,1.017],[sink+.085,1.898,1.103],.007);
 // Espresso bar with glazed bean hopper, steam wand, cup and slotted tray.
 const C=coffee;
 rounded('alloy',C,1.805,1.113,.397,.308,.388,.044);
 rounded('black',C,1.645,1.11,.346,.026,.35,.023);
 rounded('screen',C,1.61,1.245,.377,.078,.127,.019);
 rounded('glass',C,1.567,1.246,.157,.01,.074,.008);
 digits(C,1.561,1.249,'92',.012);
 for(let d of [-1,1])rod('trim',[C+.135*d,1.576,1.248],[C+.135*d,1.549,1.248],.026,.025,22);
 rod('glass',[C,1.809,1.299],[C,1.809,1.441],.073,.118,32);
 rod('black',[C,1.809,1.432],[C,1.809,1.449],.122);
 box('black',C,1.606,.944,.362,.27,.04);
 for(let j=-8;j<=8;j++)box('alloy',C+.019*j,1.607,.967,.009,.251,.004);
 rod('alloy',[C,1.555,1.18],[C,1.555,1.138],.052,.04,24);
 rod('rubber',[C+.037,1.56,1.156],[C+.177,1.487,1.153],.01,.015);
 for(let k of [-1,1])rod('alloy',[C+k*.014,1.555,1.14],[C+k*.014,1.555,1.107],.007);
 line('alloy',[[C-.137,1.617,1.188],[C-.165,1.551,1.126],[C-.182,1.531,1.036]],.005);
 rod('ceramic',[C,1.56,.968],[C,1.56,1.049],.035,.048,28);
 rod('coffee',[C,1.56,1.049],[C,1.56,1.05],.043);
 ring('ceramic',C+.049,1.56,1.014,.022,.006,Math.PI/2);
 // Accessories and warm toe lighting.
 box('cove',-1.5,1.532,.106,3.711,.035,.008);
 const board=X(.245);
 rounded('inset',board,1.948,1.087,.154,.026,.331,.022);
 ring('trim',board,1.931,1.211,.012,.002,Math.PI/2);
 const pot=X(.23);
 rod('ceramic',[pot,1.64,.912],[pot,1.64,1.049],.06,.078,22);
 for(let i=0;i<12;i++){
  const a=i*2.4,x=pot+Math.cos(a)*.065,y=1.64+Math.sin(a)*.075,z=1.074+.07*(1+Math.cos(i*2.73));
  rod('leaf',[pot,1.64,1.02],[x,y,z],.0025);
  ball('leaf',x,y,z,.046,.022,.012,a);
 }
 // Media wall opposite the lounge sofa. The recessed AC has a fan grille,
 // motorised vanes, thermostat and slim indicator strip.
 const sy=-.18,tvZ=1.482;
 rounded('rib',3.431,sy,1.45,1.887,.026,1.27,.039,-Math.PI/2);
 rounded('black',3.375,sy,tvZ,1.69,.074,.974,.026,-Math.PI/2);
 plane('tv',3.33,sy,tvZ,1.654,.93,-Math.PI/2);
 box('alloy',3.342,sy,.993,.026,1.67,.009);
 box('blue',3.324,sy-.732,.99,.007,.009,.008);
 rounded('rubber',3.378,sy,.855,1.223,.098,.088,.029,-Math.PI/2);
 for(let j=-2;j<=2;j++)box('alloy',3.322,sy+j*.016,.852,.003,.006,.015);
 for(const y of [sy-.872,sy+.872])box('cove',3.407,y,1.49,.009,.007,1.08);
 rounded('ceramic',3.397,sy,2.228,1.141,.233,.301,.046,-Math.PI/2);
 rounded('black',3.269,sy,2.146,1.036,.017,.062,.017,-Math.PI/2);
 for(let j=-1;j<=1;j++)box('alloy',3.25,sy,2.142+j*.017,.042,.976,.004);
 for(let j=-12;j<=12;j++)box('rubber',3.243,sy+j*.039,2.143,.016,.003,.039);
 box('glass',3.273,sy-.39,2.252,.011,.148,.063);
 box('blue',3.263,sy-.39,2.25,.004,.073,.006);
 for(let i=0;i<8;i++)box('alloy',3.32+i*.024,sy,2.381,.007,.895,.007);
 // Gallery panel, alternating uprights, arches, sconces and bed textiles.
 const bx=-.784;
 box('trim',bx,5.132,1.878,.948,.032,.934);
 plane('art',bx,5.111,1.878,.907,.888);
 for(const d of [-1,1]){
  const x=bx+d*1.473;
  if(s.style&1){
   for(let i=-3;i<=3;i++)box(i===0?'trim':'rib',x+i*.049,5.052,1.745,.023,.021,1.31);
   rod('trim',[x,4.942,1.758],[x,4.942,2.446],.007);
   ball('cove',x,4.942,1.676,.073,.073,.111);
   rod('trim',[x,4.942,1.762],[x,4.942,1.817],.036);
  }else{
   const shape=s.style===4||s.style===2;
   rounded('suede',x,5.039,1.817,.412,.029,1.076,shape?.182:.02);
   box('trim',x,4.992,1.827,.036,.06,.681);
   if(shape)ball('cove',x,4.938,1.774,.087);
   else rod('cove',[x,4.951,1.62],[x,4.951,2.035],.034);
  }
 }
 // A separate low wall screen is aligned with the foot of the bed.
 rounded('black',bx-.27,2.393,1.486,1.437,.057,.83,.021,Math.PI);
 plane('tv',bx-.27,2.428,1.486,1.4,.787,Math.PI);
 for(let i=0;i<2;i++){
  const x=bx+(i-.5)*.687;
  rounded('woven',x,4.386, .856,.533,.135,.358,.104,(i-.5)*.156);
 }
 // Tailored drapery pelmets, with either fluted caps, cross rails or a
 // double track. The pleated full-height panels slide independently.
 for(const [z,y] of [[2.37,-1.19],[5.60,3.48-1.096]]){
  if(s.fold===0||s.fold===3){
   box(s.fold===3?'inset':'linen',0,y,z,6.896,.166,.107);
   box('trim',0,y+.088,z-.048,6.9,.01,.012);
   if(s.fold===3)for(let j=-47;j<=47;j++)box('rib',j*.072,y+.092,z,.01,.017,.093);
  }else{
   for(const k of [-1,1])rod('trim',[-3.425,y+.046*k,z],[3.425,y+.046*k,z],.014);
   for(const k of [-1,1])for(let i=0;i<9;i++){
    const x=k*(3.28-i*.091);
    ring('trim',x,y+.046,z-.025,.031,.004,Math.PI/2,Math.PI/2);
   }
  }
 }
 // Custom art above the two beds in the upper room. Sculptural wall bands
 // and console finishes vary independently from the lower bedroom.
 for(const y of [3.113,5.204]){
  const n=(s.style&2)?2:1,dx=-3.368;
  for(let i=0;i<n;i++){
   const width=n===2?.424:.9,cy=y+(i-.5*(n-1))*.464;
   rounded('trim',dx,cy,4.796,width+.03,.021,.762,.009,Math.PI/2);
   plane('art',dx+.015,cy,4.796,width,.729,Math.PI/2);
  }
 }

}

function install(T,D,scene,groups,look,studio,gpu,frame){
 const lounge=new Map(),bindings=[];
 let kit=null,current=null,enabled=false;
 const base=new T.Vector3(...D.rooms.Retreat.xyz);
 for(const group of groups){
  if(!['VillaLounge','VillaCeiling','MasterSuite','TwinBedroom','SmartCurtain'].includes(group.key))continue;
  for(const mesh of group.meshes){
   const name=mesh.userData.name;
   if(group.key==='VillaLounge')lounge.set(mesh,loungeGeometry(mesh.geometry,name));
   if(group.key==='VillaCeiling')lounge.set(mesh,ceilingGeometry(mesh.geometry,name));
   bindings.push({mesh,key:group.key,name,geo:mesh.geometry,mat:look[name]});
  }
 }
 // Only trim the part of a palm frond penetrating the guest suite. No tree
 // instance is hidden, moved or edited in the surrounding view.
 const palms=[],clones=new Map();
 const sides=[[1,0,0,3.60],[-1,0,0,3.60],[0,1,0,8.90],[0,-1,0,.98],[0,0,1,5.82],[0,0,-1,-2.935]];
 const planes=sides.map(()=>new T.Plane());
 if(gpu)for(const group of groups){
  if(!['PalmA','PalmB','PalmC'].includes(group.key))continue;
  for(const mesh of group.meshes){
   const mat=look[mesh.userData.name];
   if(!clones.has(mat)){
    const m=mat.clone();
    m.onBeforeCompile=mat.onBeforeCompile;m.customProgramCacheKey=mat.customProgramCacheKey;
    m.clipIntersection=true;m.clipShadows=true;m.clippingPlanes=planes;
    clones.set(mat,m);
   }
   palms.push({mesh,mat,trimmed:clones.get(mat)});
  }
 }
 const made=[];
 function restore(){
  for(const {mesh,geo,mat} of bindings){mesh.material=mat;mesh.geometry=geo;mesh.boundingSphere=null}
  if(kit)kit.group.visible=false;
  for(const {mesh,mat} of palms)mesh.material=mat;
  enabled=false;
 }
 function prepare(s){
  if(s===current)return;
  for(const resource of made)resource.dispose();
  made.length=0;kit?.dispose();
  kit=createKit(T,D,scene,look,studio,gpu,s);current=s;
  const curtain=drapery(T,s);made.push(curtain);
  const paint={
   Sheets:s.sheet,Towel:s.sofa,Dune:s.accent,Biscuit:s.sheet,Wine:s.accent,
   SeaSilk:s.accent,Velvet:s.accent,Parchment:s.sofa,Weave:s.drape,
   Curtain:s.drape,Raffia:s.wood,Suede:s.sheet,WalnutSilk:s.wood,
   SatinGold:s.metal,Brass:s.metal,Oak:s.wood,DarkOak:s.wood
  };
  const tinted=new Map();
  for(const b of bindings){
   b.changedGeo=b.key==='SmartCurtain'?curtain:lounge.get(b.mesh)||b.geo;
   const m=b.mat,k=b.name;
   if(!paint[k]){b.changedMat=m;continue}
   if(!tinted.has(k)){
    const local=m.clone();
    local.onBeforeCompile=m.onBeforeCompile;local.customProgramCacheKey=m.customProgramCacheKey;
    local.color.set('#'+paint[k]).multiplyScalar(m.map?1/.456411:1);
    if(k==='Sheets'&&s.pattern!==1&&kit.materials.plaid.map){
     local.map=kit.materials.plaid.map;local.color.setHex(0xffffff);
    }
    if((k==='Biscuit'||k==='Wine')&&kit.materials.woven.map){
     local.map=kit.materials.woven.map;local.color.setHex(0xffffff);
    }
    tinted.set(k,local);made.push(local);
   }
   b.changedMat=tinted.get(k);
  }
 }
 function bind(){
  if(!enabled)return;
  if(palms.length){
   const center=frame.world(base.clone());
   sides.forEach(([x,y,z,w],i)=>{
    const normal=new T.Vector3(x,y,z).applyAxisAngle(new T.Vector3(0,0,1),frame.angle);
    planes[i].set(normal,-w-normal.dot(center));
   });
   for(const {mesh,trimmed} of palms)mesh.material=trimmed;
  }
  for(const b of bindings){
   b.mesh.material=b.changedMat;
   b.mesh.geometry=b.changedGeo;
   b.mesh.boundingSphere=null;
  }
 }
 function show(id){
  if(!id){if(enabled)restore();return}
  const s=variants.spec(id);
  if(!enabled||s!==current){
   prepare(s);enabled=true;bind();
   frame.world(kit.group.position.copy(base));kit.group.rotation.z=frame.angle;
   kit.group.updateMatrixWorld(true);
  }
  kit.group.visible=true;
 }
 function drawSoftware(drawMesh){
  if(!enabled)return;
  for(const mesh of kit.parts)drawMesh(mesh.geometry,mesh.material,kit.group.matrixWorld);
 }
 return {show,bind,drawSoftware};
}
root.AquaFinVillaFit={groundPlan,clearSegment,install,createKit};
})(globalThis);
