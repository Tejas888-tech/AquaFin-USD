/* AquaFin marina arrivals, in the same Z-up metre coordinates as the deck
   plans. Only the active vessel receives the high-detail furnishings. */
(function(root){
'use strict';
const tau=Math.PI*2;
const names=[
 'Sea Pearl','Sirocco','Citrine','Azure Dream','Signature','Laguna',
 'Saffron Sky','Midnight','Caspian','Jade Current','Alabaster','Amber Isle',
 'Violet Bay','Blue Horizon','Spice Tide','Silver Moon','Palm Court','Coral Reef',
 'Opal Star','Indigo Sun','Bellini','Solstice','Orchid Bay','Celadon Sea',
 'Copper Sun','Blue Lagoon','Port Royale','Silver Mist','Arabian Dawn','Lapis Sea',
 'Sandalwood','Emerald Sky','Capri','Juniper','Rosewater','Nautilus',
 'Sea Spirit','Borealis','Morning Star'
];
// Seven additional textiles keep the last four berths and the three
// cruising yachts distinct from the first 32 palettes.
const special=[
 ['81abb6','254a64','c6e2e3','c4d3d6','f9f0dd','985d3a','d3c7ad'],
 ['96baa4','1c5641','779e8a','3b514a','e6e3d2','704a31','c08854'],
 ['dda1b1','853853','d9acae','b77e83','ffe8e1','7c4342','e4ad8f'],
 ['7ca1cf','245183','b6cad7','1f4661','e4ece9','845e49','adbec7'],
 ['9dd7cc','0f5456','bcd5ca','4e7274','e1e8e5','9c6148','c9ad69'],
 ['968aba','483b69','baadd6','615773','eddfeb','67455d','e1b08d'],
 ['eec37e','834925','d4b185','755f52','f7e8c5','64392c','dbb96e']
].map(([sheet,accent,drape,front,sofa,wood,metal])=>({sheet,accent,drape,front,sofa,wood,metal}));
const cache=new Map();
function design(ship,unit){
 const n=ship.poses?36+Number(ship.name.slice(-2)):
  ship.name==='Preview yacht'?Number(unit.id.slice(-2)):Number(ship.name.slice(-2));
 if(cache.has(n))return cache.get(n);
 const index=(n-1)%32;
 const palette=i=>root.AquaFinVillas.spec('V-'+String((i%32)+1).padStart(2,'0'));
 const base=palette(index);
 // Coordinate fabrics with the cabinetry without reusing the villa scheme.
 const wood=palette(index*5+3+(n>32?7:0)),linen=palette(index*3+6);
 const style={...base,id:n,name:names[n-1],wood:wood.wood,metal:wood.metal,
  sofa:linen.sofa,pattern:(n+Math.floor(n/6))%4,style:(n-1)%6,
  accent:n===5?'193953':base.accent,front:n===5?'21415b':base.front,
  sheet:n===5?'acbece':base.sheet,drape:n===5?'cec1ad':base.drape,...special[n-33]};
 cache.set(n,style);return style;
}

// Door furniture and a thin, coated glass finish. The villa already has
// moving glass leaves and an outer brass frame in the architectural model.
// The yacht has an open 2.06 m companionway between the fixed aft windows.
function doors(T,scene,studio,boat){
 const root=new T.Group(),leaves=[];
 const width=boat?1.033:1.26,height=boat?2.291:2.425;
 const warm=new T.MeshStandardMaterial({color:boat?0xddd3bf:0xc79963,metalness:.82,roughness:.23,envMap:studio,envMapIntensity:.92});
 const seal=new T.MeshStandardMaterial({color:0x223037,metalness:.24,roughness:.4});
 const satin=new T.MeshStandardMaterial({color:0xffdc96,roughness:.25,emissive:0xffc77a,emissiveIntensity:.62});
 const tint=new T.MeshStandardMaterial({color:0x7faeb8,roughness:.105,metalness:.24,transparent:true,
  opacity:boat?.29:.183,side:T.DoubleSide,envMap:studio,envMapIntensity:1.04,depthWrite:false});
 const frost=new T.MeshBasicMaterial({color:0xf6f6eb,transparent:true,opacity:.43,depthWrite:false});
 const add=(parent,g,m,x,y,z)=>{
  const obj=new T.Mesh(g,m);obj.position.set(x,y,z);parent.add(obj);
  obj.renderOrder=m===frost?7:m===tint?6:0;
  return obj;
 };
 const panel=(p,m,x,y,z,w,d,h)=>add(p,new T.BoxGeometry(w,d,h),m,x,y,z);
 const front=boat?1:-1;
 for(const side of [-1,1]){
  const leaf=new T.Group();leaves.push(leaf);root.add(leaf);
  const at=-side*(width/2-.019);
  const pane=add(leaf,new T.PlaneGeometry(width-.032,height-.042),tint,0,0,height/2);
  pane.rotation.x=Math.PI/2;
  for(const edge of [-1,1]){
   panel(leaf,seal,edge*(width/2-.014),0,height/2,.022,.029,height);
   panel(leaf,warm,edge*(width/2-.025),front*.021,height/2,.02,.018,height);
   panel(leaf,warm,0,0,edge<0?.018:height-.018,width,.052,.036);
  }
  for(const h of [.934,.949,1.476])panel(leaf,frost,0,front*.005,h,width-.076,.002,h===.949?.011:.004);
  const x=at+side*.107;
  for(const z of [.846,1.342])panel(leaf,warm,x,front*.052,z,.028,.093,.025);
  const pull=add(leaf,new T.CylinderGeometry(.014,.014,.586,16),warm,x,front*.096,1.094);
  pull.rotation.x=Math.PI/2;
  panel(leaf,satin,x,front*.109,1.094,.004,.004,.438);
 }
 panel(root,seal,0,0,height+.012,width*4,.072,.027);
 panel(root,satin,0,front*.042,height+.014,width*2,.008,.01);
 panel(root,warm,0,0,.006,width*2,.087,.012);
 // These short sidelights close the gap between the façade of the larger
 // stock villas and the furnished lounge. They are never used at V-03.
 const wings=new T.Group();root.add(wings);
 if(!boat)for(const side of [-1,1]){
  panel(wings,seal,side*3.531,-.206,1.254,.101,.646,2.508);
  panel(wings,warm,side*3.503,-.523,1.247,.058,.059,2.494);
  panel(wings,tint,side*4.284,-.521,1.252,1.462,.032,2.48);
 }
 root.name=boat?'Aft sliding doors':'Terrace sliding doors';
 root.visible=false;scene.add(root);
 function place(matrix,amount,wall=false){
  if(!matrix){root.visible=false;return}
  root.visible=true;wings.visible=wall;
  root.matrixAutoUpdate=false;
  const offset=boat?[0,6.104,2.652]:[0,-1.478,.009];
  root.matrix.copy(matrix).multiply(translation.makeTranslation(...offset));
  root.matrixWorldNeedsUpdate=true;
  leaves.forEach((p,j)=>p.position.x=(j?1:-1)*width*(.5+amount));
  root.updateMatrixWorld(true);
 }
 const translation=new T.Matrix4();
 return {root,leaves,place};
}

// A framed graphic on the saloon display and a matching print in each suite.
function horizon(c,w,h,s){
 const gradient=c.createLinearGradient(0,0,0,h);
 for(const [p,col] of [[0,'#183e60'],[.44,'#d9ada1'],[.59,'#ffcf99'],[.6,'#7cbac0'],[1,'#164057']])
  gradient.addColorStop(p,col);
 c.fillStyle=gradient;c.fillRect(0,0,w,h);
 c.fillStyle='#fff4da';c.beginPath();c.arc(w*(.25+.08*s.style),h*.45,h*.09,0,tau);c.fill();
 for(let j=0;j<2;j++)for(let i=0;i<47;i++){
  const x=i*w/46,t=.5+.5*Math.sin(i*12.5+j*4+s.id*.02),height=h*(.02+.17*t*t);
  c.fillStyle=j?'#19394b':'#925f62';c.fillRect(x,h*.60-height,w/53,height);
  for(let k=0;k<height-3;k+=6){
   c.fillStyle=k%12?'#43616d':'#f7c891';c.fillRect(x+3,h*.598-k,w/81,1.3);
  }
 }
 for(let j=0;j<9;j++){
  c.fillStyle=j%2?'#243e4e':'#193042';const b=(9-j)*w*.003;
  c.fillRect(w*.67-b,h*.58-(j+1)*h*.045,b*2,h*.062);
 }
 c.fillRect(w*.67,h*.087,2,h*.119);
 for(let i=0;i<360;i++){
  c.fillStyle=i%3?'#ffdfaa61':'#82d6dd66';
  c.fillRect(w*(.5+.5*Math.sin(i*32.16)),h*(.613+.375*((i*83)%361)/361),3+i%19,1+i%2);
 }
}
function outfit({box,rounded,plane,rod,ball,ring,finish,textured,line},s){
 const pi=Math.PI;
 finish('chart','3b626b',.2,.03,.023,null,textured(768,432,(c,w,h)=>horizon(c,w,h,s)));
 const side=pi/2, m=s.style%2?'trim':'alloy';
 // Marquetry, speakers and a flush display on the existing slatted bulkhead.
 rounded('black',-1.802,1.592,4.032,1.247,.037,.738,.034,pi);
 plane('chart',-1.802,1.614,4.032,1.195,.676,pi);
 rounded('rubber',-1.802,1.615,3.584,1.081,.076,.099,.034,pi);
 for(const x of [-2.218,-1.386]){
  rod(m,[x,1.651,3.584],[x,1.661,3.584],.035);
  rod('black',[x,1.662,3.584],[x,1.666,3.584],.028);
 }
 box('blue',-1.809,1.658,3.584,.067,.007,.004);
 // Flush illuminated inlays flank the ceiling ribs. Each fit-out varies
 // the shape and spacing of the light, textile and trim details.
 for(const dir of [-1,1]){
  const n=[2,3,1,4,3,2][s.style];
  for(let i=0;i<n;i++){
   const y=1.90+(i+.5)*3.31/n, x=dir*(.81+.153*(s.style%3));
   box('rib',x,y,4.873,.089,3.18/n,.032);
   box('cove',x,y,4.854,.022,3.07/n,.009);
  }
  for(const y of [2.07,5.052]){
   const x=dir*2.364;
   box('trim',x,y,3.714,.032,.043,1.048);
   if(s.style%2)ball('cove',x-dir*.034,y,4.23,.061,.06,.089);
   else rod('cove',[x-dir*.018,y,4.023],[x-dir*.018,y,4.384],.027);
  }
  for(const y of [1.718,5.704,-2.709]){
   box(m,dir*2.343,y,4.821,.18,.459,.064);
   box('cove',dir*2.26,y,4.797,.009,.428,.012);
   box(m,dir*2.235,y,3.621,.037,.363,.054);
  }
 }
 // Coffee unit, water tank, illuminated grinder, steam wand and porcelain cup.
 const x=-2.02,y=.804;
 rounded(m,x,y,3.868,.378,.327,.424,.036,side);
 rounded('black',x+.158,y,3.88,.348,.055,.389,.033,side);
 rounded('screen',x+.205,y,3.989,.369,.114,.132,.024,side);
 rounded('glass',x+.264,y,3.992,.128,.007,.058,.008,side);
 box('blue',x+.27,y,3.995,.003,.044,.01);
 for(const sign of [-1,1]){
  const b=y+sign*.125;
  rod(m,[x+.26,b,3.988],[x+.282,b,3.988],.023);
  rod('rubber',[x+.282,b,3.988],[x+.285,b,3.988],.013);
 }
 rod('glass',[x-.04,y,4.08],[x-.04,y,4.229],.072,.109,24);
 rod('black',[x-.04,y,4.227],[x-.04,y,4.244],.114,.114,24);
 rod(m,[x+.224,y,3.921],[x+.224,y,3.877],.04);
 rod('black',[x+.22,y+.028,3.899],[x+.289,y+.146,3.895],.012,.016);
 line('alloy',[[x+.17,y-.113,3.906],[x+.224,y-.141,3.88],[x+.236,y-.143,3.781]],.006);
 box('rubber',x+.197,y,3.676,.237,.361,.043);
 for(let i=-7;i<=7;i++)box(m,x+.196,y+i*.021,3.70,.22,.008,.006);
 rod('ceramic',[x+.238,y,3.70],[x+.238,y,3.78],.034,.051,24);
 ring('ceramic',x+.239,y+.049,3.746,.024,.006,side,side);
 rod('coffee',[x+.238,y,3.78],[x+.238,y,3.783],.046);
 // Cooking station with extractor filters, induction rings, controls, oven
 // and a glazed drinks refrigerator fitted flush below the stone counter.
 for(const Y of [-1.39,-1.85]){
  for(const r of [.122,.173])ring(m,-2.082,Y,3.684,r,.002);
  box('blue',-1.80,Y,3.681,.012,.063,.003);
 }
 const oven=-1.754;
 rounded('black',-1.541,oven,3.104,1.056,.043,.634,.039,side);
 rounded('glass',-1.515,oven,3.063,.931,.018,.412,.032,side);
 for(let j=0;j<12;j++)box('rubber',-1.503,oven+(j-5.5)*.074,3.056,.006,.01,.312);
 for(const d of [-1,1]){
  rod(m,[-1.519,oven+d*.379,3.361],[-1.491,oven+d*.379,3.361],.039);
  rod(m,[-1.514,oven+d*.405,3.25],[-1.437,oven+d*.405,3.25],.011);
 }
 rod(m,[-1.432,oven-.446,3.25],[-1.432,oven+.446,3.25],.015);
 box('blue',-1.51,oven,3.361,.026,.105,.021);
 const hood=s.style%3===2?'inset':m;
 rounded(hood,-2.27,-1.64,4.642,1.268,.468,.116,.033,side);
 box('inset',-2.36,-1.64,4.803,.256,.609,.226);
 for(let j=0;j<16;j++)box('rubber',-2.37+.019*j,-1.64,4.58,.009,.899,.007);
 for(const d of [-1,1])box('cove',-2.239,-1.64+.52*d,4.58,.32,.022,.009);
 box('screen',-2.033,-1.64,4.644,.014,1.237,.053);
 for(let j=-2;j<=2;j++)ball('blue',-2.022,-1.64+.029*j,4.644,.005);
 rounded(m,-1.552,.31,3.119,1.167,.055,.736,.033,side);
 rounded('glass',-1.522,.31,3.117,1.079,.019,.649,.02,side);
 for(let j=0;j<3;j++){
  const z=2.899+j*.19;
  for(let k=0;k<7;k++){
   const b=-.103+.137*k;
   rod('black',[-1.517,b,z],[-1.494,b,z],.059,.055,20);
   rod((k+j)%3?'coffee':'trim',[-1.494,b,z],[-1.483,b,z],.033,.03);
  }
  box(m,-1.486,.31,z-.069,.042,.979,.013);
 }
 box('blue',-1.489,.31,3.4,.014,.961,.006);
 for(const d of [-1,1]){
  box('trim',.030,-.942+d*1.0,3.11,.038,.026,.708);
  if(d===1)for(let i=0;i<8;i++)box('doors',.021,-1.902+i*.264,3.074,.043,.147,.546);
 }
 // A recessed gallery and a different padded headboard arrangement in each
 // owner's cabin. These remain behind the bed and outside the walking aisle.
 const n=[5,7,3,6,8,4][s.style];
 for(let j=0;j<n;j++){
  const u=(j-(n-1)/2)*1.94/n;
  rounded(s.style===2&&j===1?'woven':'suede',u,-8.087,1.243,1.90/n,.087,.851,.065,pi);
 }
 for(const d of [-1,1]){
  box('trim',d*1.015,-8.13,1.581,.026,.026,1.548);
  box('cove',d*1.046,-8.131,1.581,.009,.037,1.548);
  for(let i=0;i<4;i++)box('rib',d*(1.659+.048*i),-8.138,1.57,.024,.023,1.535);
 }
 const split=s.style%3+1;
 for(let j=0;j<split;j++){
  const x=(j-.5*(split-1))*1.611/split,w=1.554/split;
  rounded('trim',x,-8.162,2.015,w,.042,.568,.018,pi);
  plane('art',x,-8.136,2.015,w-.038,.519,pi);
 }
 // Twin reading niches and a footlight under the master berth.
 for(const d of [-1,1]){
  box('inset',d*1.334,6.997,2.181,1.426,.093,.077);
  box('cove',d*1.334,6.947,2.169,1.34,.015,.019);
 }
 box('cove',0,-6.045,.365,1.87,.018,.013);
 // Bronze-lined tray with serving glasses and citrus on the upper deck.
 rod('inset',[-.78,1.644,5.993],[-.78,1.644,6.023],.283,.291,32);
 ring(m,-.78,1.644,6.03,.277,.008);
 for(let j=0;j<3;j++){
  const a=-.78+.146*Math.cos(j*tau/3),b=1.644+.146*Math.sin(j*tau/3);
  rod('glass',[a,b,6.023],[a,b,6.166],.053,.062,20);
  ring(m,a,b,6.166,.061,.002);
  ball('trim',a,b,6.168,.043,.041,.015);
  rod('ceramic',[a,b,6.118],[a-.023,b+.04,6.247],.003);
 }
}

// Share the original cabin mesh and its maps across the fleet. Any new
// materials belong to this one visit, never to the Dubai ride or island.
function install(T,D,scene,groups,look,studio,gpu){
 const sliders=doors(T,scene,studio,true),terrace=doors(T,scene,studio,false);
 const suite=groups.find(g=>g.key==='MotorSuite').meshes,changed=new Map();
 let active=false,kit=null,s=null,evening=false;
 const villaPose=new T.Matrix4(),origin=new T.Vector3(...D.rooms.Retreat.xyz);
 function villa(frame,amount,wall){
  if(!frame){terrace.place(null);return}
  villaPose.makeRotationZ(frame.angle).setPosition(frame.world(origin.clone()));
  terrace.place(villaPose,amount,wall);
 }
 function updateLights(){
  if(!kit)return;
  kit.materials.cove.emissiveIntensity=evening?3.55:1.16;
  kit.materials.cove.emissive.set(evening?0xffac60:0xffe3bf);
  kit.materials.chart.emissiveMap=kit.materials.chart.map;
  kit.materials.chart.emissiveIntensity=evening?.48:.30;
 }
 function prepare(style){
  if(s?.id===style.id)return;
  for(const m of changed.values())m.dispose();
  changed.clear();kit?.dispose();
  s=style;kit=root.AquaFinVillaFit.createKit(T,D,scene,look,studio,gpu,s,outfit);
  const paint={Biscuit:s.sheet,Quilt:s.drape,Dune:s.accent,Chalk:s.sofa,Parchment:s.sofa,
   Indigo:s.accent,Leather:s.accent,DarkOak:s.wood,WalnutSilk:s.wood,Oak:s.wood,SilkOak:s.wood,
   SatinGold:s.metal,Brass:s.metal,BrushedGold:s.metal,Curtain:s.drape,Weave:s.sheet,Wool:s.sofa,
   Sheets:s.sheet,PlaidIvory:s.sofa,PlaidOat:s.sheet,PlaidStone:s.accent,PlaidMist:s.drape};
  for(const mesh of suite){
   const name=mesh.userData.name,original=look[name];
   if(!paint[name])continue;
   const m=original.clone();
   m.onBeforeCompile=original.onBeforeCompile;m.customProgramCacheKey=original.customProgramCacheKey;
   const mix=name==='Sheets'?.57:name==='Parchment'?.91:name==='SilkOak'?.62:1;
   m.color.lerp(new T.Color('#'+paint[name]).multiplyScalar(m.map?1/.456411:1),mix);
   if(['Quilt','Dune','Weave'].includes(name)&&kit.materials.woven.map){
    m.map=kit.materials[name==='Weave'?'plaid':'woven'].map;m.color.set(0xffffff);
   }
   changed.set(mesh,m);
  }
  updateLights();
 }
 function bind(){if(active)for(const [mesh,m] of changed)mesh.material=m}
 function show(ship,style,opening){
  if(!ship){
   if(active){
    for(const mesh of changed.keys())mesh.material=look[mesh.userData.name];
    active=false;kit.group.visible=false;sliders.place(null);
   }
   return;
  }
  if(!active||style.id!==s.id){prepare(style);active=true;bind()}
  kit.group.visible=true;kit.group.matrixAutoUpdate=false;
  kit.group.matrix.copy(ship.matrix);kit.group.matrixWorldNeedsUpdate=true;
  kit.group.updateMatrixWorld(true);
  sliders.place(ship.matrix,opening);
 }
 function drawSoftware(draw){
  const add=m=>{if(m.isMesh&&!m.material.transparent)draw(m.geometry,m.material,m.matrixWorld)};
  if(terrace.root.visible)terrace.root.traverseVisible(add);
  if(!active)return;
  sliders.root.traverseVisible(add);kit.group.traverseVisible(add);
 }
 return {show,bind,villa,drawSoftware,get evening(){return evening},
  toggle(){evening=!evening;updateLights();return evening}};
}
root.AquaFinBoarding={install,design,doors};
})(globalThis);
