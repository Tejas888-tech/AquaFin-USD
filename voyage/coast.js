// A scenic, distance-compressed interpretation of the Dubai waterfront.
// +X follows the coast, +Y is up, +Z is landward. Vessel coordinates stay in metres.
window.AquaFinCoast=function(T,scene,geometry,look,sea,low){
 const pi=Math.PI,TAU=2*pi,V=(...a)=>new T.Vector3(...a);
 let seed=32141;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),pick=a=>a[Math.floor(rnd()*a.length)];
 const route=new T.CatmullRomCurve3([[0,0],[135,0],[305,-35],[495,-66],[737,-157],[975,-333],[1340,-501],[1670,-394],[1902,-266],[2110,-182],[2330,-155],[2590,-39],[2780,5],[2980,-75],[3240,-66],[3530,17],[3770,33],[3980,68],[4220,76],[4380,69]].map(([x,z])=>V(x,0,z)),false,'centripetal');
 route.arcLengthDivisions=1200;
 const length=route.getLength(),stops=[
  ['Dubai Marina',0,145,96,105],['Bluewaters',274,508,91,104],['Palm Jumeirah',731,1272,22,-67],
  ['Atlantis',1210,1370,43,-223],['The open Gulf',1578,1760,14,-241],
  ['Burj Al Arab',2025,2320,101,132],['Jumeirah Beach',2480,2700,44,214],
  ['Downtown Dubai',2920,3372,205,485],['Museum of the Future',3382,3500,46,348],
  ['Dubai Frame',3615,3780,62,304],['Dubai Creek',3970,4260,14,176]
 ].map(([name,x,a,b,c])=>{
   let l=0,h=1;
   for(let n=0;n<21;n++){const m=(l+h)/2;if(route.getPointAt(m).x<x)l=m;else h=m}
   return {name,u:x?(l+h)/2:0,landmark:V(a,b,c)};
 });
 const segments=new Map(),standard=new T.MeshStandardMaterial({roughness:.7,metalness:.09,side:T.DoubleSide});
 const cube=new T.BoxGeometry(),cylinder=new T.CylinderGeometry(.5,.5,1,20),cap=new T.SphereGeometry(.5,18,12),spire=new T.ConeGeometry(.5,1,12);
 const tmp=new T.Object3D(),up=V(0,1,0);
 function add(g,color,mat=standard){
  const key=g.uuid+mat.uuid;
  if(!segments.has(key))segments.set(key,{g,mat,entries:[]});
  tmp.updateMatrix();segments.get(key).entries.push([tmp.matrix.clone(),color]);
 }
 function obj(g,c,x,y,z,w,h,d,rot=0,mat=standard){
  tmp.position.set(x,y,z);tmp.rotation.set(0,rot,0);tmp.scale.set(w,h,d);add(g,c,mat)
 }
 const box=(...a)=>obj(cube,...a),round=(...a)=>obj(cylinder,...a),dome=(...a)=>obj(cap,...a);
 function rod(c,a,b,r){
  const dir=b.clone().sub(a);tmp.position.lerpVectors(a,b,.5);tmp.scale.set(r*2,dir.length(),r*2);
  tmp.quaternion.setFromUnitVectors(up,dir.normalize());add(cylinder,c)
 }
 const ivory=0xf4ebe1,silver=0xbdc8ce,tan=0xe5c79e,steel=0x55687a,teal=0x348394,gold=0xd3a664;
 // Instanced glass towers. Facade bays, balcony slabs and reflected light scale in world space.
 const facade=new T.ShaderMaterial({
  uniforms:{...sea.uniforms,fogTone:{value:scene.fog.color}},
  vertexShader:[
   'varying vec3 loc,dim,world,nor,tint;',
   'void main(){',
   'dim=vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz));',
   'loc=position*dim;world=(modelMatrix*instanceMatrix*vec4(position,1.)).xyz;',
   'nor=normalize(mat3(modelMatrix*instanceMatrix)*normal);tint=instanceColor;',
   'gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);}'
  ].join('\n'),
  fragmentShader:[
   'varying vec3 loc,dim,world,nor,tint;uniform vec3 sunVec,fogTone;uniform float gold;',
   'float random(vec2 v){return fract(sin(dot(v,vec2(11.87,76.13)))*3851.19);}',
   'void main(){',
   'vec3 v=normalize(cameraPosition-world); float dist=distance(cameraPosition,world);',
   'vec3 n=normalize(nor);float a=abs(n.z);vec2 uv=vec2(mix(loc.z,loc.x,step(.61,a)),world.y)/vec2(2.23,3.4);',
   'vec2 u=fract(uv),pw=min(vec2(.37),.62*fwidth(uv));float sun=max(0.,dot(sunVec,n));',
   'float sill=smoothstep(.738-pw.y,.776+pw.y,u.y);',
   'float id=random(floor(uv)+floor(dim.xy));',
   'float roomHash=random(floor(uv*vec2(.33,1.))+floor(dim.yz));',
   'float visibleBay=1.-smoothstep(.28,.88,max(fwidth(uv.x),fwidth(uv.y)));',
   'vec3 r=reflect(-v,n);',
   'float sky=smoothstep(.0,.53,r.y+.04);',
   'float fresnel=pow(1.-min(1.,abs(dot(v,n))),3.);',
   'float azi=atan(r.x,r.z)*38.;',
   'float block=mix(random(vec2(floor(azi),11.)),random(vec2(floor(azi)+1.,11.)),smoothstep(.28,.72,fract(azi)));',
   'float edgeSky=smoothstep(-.014,.016,r.y-.03-.38*block*block);',
   'vec3 dome=mix(vec3(.505,.662,.821),vec3(.074,.286,.544),sky);',
   'dome=mix(dome,mix(vec3(.844,.49,.312),vec3(.154,.164,.278),sky),gold);',
   'vec3 lens=mix(.149*tint,dome*(.24+.41*tint),.21+.78*edgeSky);',
   'float dotVN=max(.24,abs(dot(n,v)));',
   'vec2 recess=vec2(dot(v,vec3(n.z,0.,-n.x)),v.y)/dotVN*.32;',
   'vec2 back=u-recess;',
   'float ceiling=1.-smoothstep(.02,.19,1.-back.y);',
   'float jamb=1.-smoothstep(-.04,.056,min(back.x,1.-back.x));',
   'float gauze=step(.49,roomHash)*(1.-smoothstep(.03,.14+roomHash*.37,abs(back.x-.19)));',
   'float shade=1.-.46*smoothstep(.482,.778,u.y)-.15*(1.-smoothstep(.0,.21,u.x));',
   'float lit=step(.773,id)*step(.25,roomHash);',
   'vec3 suite=vec3(.011,.025,.039)*(.741+.51*id)+vec3(.083,.074,.057)*(gauze+.23*ceiling);',
   'suite+=vec3(.72,.367,.122)*lit*gold*(.64+.36*ceiling)*(1.-.63*jamb);',
   'vec3 c=mix(suite,lens,.43+.37*fresnel);',
   'c=mix(lens*.61+vec3(.009,.016,.023)+gold*vec3(.048,.024,.01),c,visibleBay);',
   'c*=mix(.9,shade,visibleBay*.73)*(.93+.146*id);',
   'float frameBand=1.-smoothstep(.002,.018+pw.x,min(u.x,1.-u.x));',
   'vec3 metal=mix(vec3(.163,.205,.222),vec3(.655,.633,.571),.23+.71*sun);',
   'c=mix(c,metal,max(.57*frameBand,.441*sill)*visibleBay);',
   'c=mix(c,vec3(.36,.393,.401),smoothstep(.72,.94,abs(n.y)));',
   'c*=.72+.28*sun;c*=mix(vec3(1.),vec3(.99,.881,.829),gold*.49);',
   'c+=pow(max(0.,dot(r,sunVec)),96.)*vec3(.82,.57,.38);',
   'float fog=1.-exp(-pow(max(0.,dist-90.)*.000352,1.88));gl_FragColor=vec4(mix(c,fogTone,fog),1.);',
   '#include <tonemapping_fragment>','#include <colorspace_fragment>','}'
  ].join('\n')
 });
 const glazing=(c,x,y,z,w,h,d,rot=0,g=cube)=>obj(g,c,x,y,z,w,h,d,rot,facade);
 const palette=[0x8c9eac,0x254459,0x9caeb0,0xcbb48e,0x2d5771,0x2e4559,0x587388,0x87abb7,0x3a6378,0x485d68,0x567699];
 function tower(x,z,h,w,d,r=0){
  const col=pick(palette),form=rnd(),c=pick([ivory,silver,tan,steel]);
  box(c,x,4,z,w*1.22,8,d*1.18,r);
  glazing(col,x,h*.5,z,w,h,d,r,form<.15?cylinder:cube);
  if(form>.19)for(const s of [-1,1])for(const t of [-1,1]){
   box(c,x+s*w*.48*Math.cos(r)+t*d*.48*Math.sin(r),h*.5,z-s*w*.48*Math.sin(r)+t*d*.48*Math.cos(r),w*.055,h+3,d*.057,r);
  }
  box(c,x,h+.65,z,w*.96,1.3,d*.96,r);
  if(form>.33){
   glazing(col,x,h*1.05,z,w*.74,h*.106,d*.72,r);
   box(c,x,h*1.108,z,w*.776,1.21,d*.763,r);
   if(form>.65){
    glazing(col,x,h*1.145,z,w*.45,.086*h,d*.447,r);
    obj(spire,silver,x,h*1.22,z,w*.2,h*.134,d*.193)
   }
  }
  if(form>.48&&h>48){
   // Set-back fins, paired lift cores and ventilated mechanical levels.
   const local=(dx,dy,dz,ww,hh,dd,tone)=>box(tone,x+Math.cos(r)*dx+Math.sin(r)*dz,dy,z-Math.sin(r)*dx+Math.cos(r)*dz,ww,hh,dd,r);
   const ribs=form>.73?6:3;
   for(let k=0;k<ribs;k++){
    const side=(k/(ribs-1)-.5)*.844,ex=h*(.946+.12*Math.sin(k*.633+form*12));
    local(w*side,ex*.5,-d*.516,.394+.264*form,ex,d*.055,k%2?0xaabcca:c);
   }
   if(form<.672){
    local(w*.273,h*.526,-d*.487,w*.151,h*1.055,d*.209,steel);
    local(w*.278,h*.506,-d*.612,w*.096,h*.985,d*.052,c);
   }
   for(let i=21;i<h-4;i+=form>.78?21:32){
    local(0,i,0,w*1.017,1.934,d*1.025,0x3c4954);
    local(0,i+1.244,0,w*1.034,.467,d*1.038,0xbdc7c6);
   }
  }
  if(h>64&&form<.48){
   const jump=low||z>470?7.61:3.805;
   for(let i=3;i<h;i+=jump){
    const roll=.031*Math.sin(i*.217+h),wide=(1.063+roll)*w;
    obj(form<.15?cylinder:cube,c,x,i,z,wide,.376,d*1.068,r);
    if(jump<6)obj(form<.15?cylinder:cube,0x435966,x,i+.624,z,wide-.386,.829,d*1.057,r);
   }
  }
 }
 // A stepped seawall, beach, lawns, breakwaters and mooring pontoons.
 const seaSand=0xe8caa5;
 box(seaSand,0,-1,1200,10400,4,1820);
 for(let i=-12;i<107;i++){
  const x=i*46,beach=x>2320&&x<3620;
  const z=beach?221+24*Math.sin(i*.61):x>3550?174:155+12*Math.sin(i*.83);
  box(beach?seaSand:0xaeaa9d,x,-1,z+145,46.1,beach?3.5:5.1,290);
  box(beach?0x84a050:0xf1d9b6,x,1.38,z+(beach?61:33),46.1,2,62);
  for(let j=0;j<3;j++)box(0xd9be94,x,1.75+j*.19,z+3.8+j*.7,46,.21,1.8);
  if(x>3650){
   for(let j=0;j<4;j++){
    const h=7+rnd()*10,xx=x-16+j*11;
    const wall=pick([0xcfaa7c,0xceb697,0xe2c192]);
    box(wall,xx,h*.5,z+14,10,h,17);
    box(0xf0d7ac,xx,h+.169,z+14,10.362,.388,17.42);
    const shade=[0x915138,0x824638,0x50655a,0xb88d4b][(i+3*j)%4];
    const corners=low?2:3;
    for(let k=0;k<corners;k++){
     const u=xx-3+k*3;
     box(0x48372f,u,5.1,z+5.4,1.74,4,.29);
     dome(0x48372f,u,7.014,z+5.41,1.74,1.81,.28);
     box(0x99734a,u,4.84,z+5.273,1.44,3.246,.137);
     for(let s of [-1,1])box(0x49301f,u+.437*s,4.89,z+5.118,.415,3.265,.124);
     if(h>11){
      box(0x543e30,u,9.62,z+5.277,1.812,2.419,.47);
      for(let a=0;a<4;a++)box(0xb47d48,u,8.797+a*.526,z+4.99,1.67,.119,.23);
      box(0xe2c8a3,u,10.96,z+5.085,2.018,.227,1.027);
     }
    }
    if((i+j)%3){
     box(shade,xx,7.835,z+3.47,9.877,.243,4.588);
     for(let k=-1;k<=1;k++)round(0x765b43,xx+k*4.586,5.15,z+1.41,.209,5.359,.209);
     for(let k=-4;k<=4;k++)box(0xe0c18f,xx+k,7.419,z+1.21,.271,.682,.154);
    }
    if((i+j)%5===0)round(0x766142,xx,3.43,z-1.9,.59,4.16,.59);
    if(rnd()>.47){
     box(tan,xx,h+3,z+12,4.86,6.86,4.6);
     box(steel,xx,h+3.3,z+9.66,3.33,3.78,.25);
     box(tan,xx,h+6.73,z+12,5.67,.6,5.36);
     for(let k=0;k<3;k++)box(tan,xx-1.16+k*1.16,h+3.77,z+9.34,.26,4.5,.35);
    }
   }
  }else if(!beach&&x<2240){
   box(ivory,x,6.7,z+23,39,11,22);
   for(let j=0;j<3;j++)glazing(0x366178,x,4.8+j*3,z+11.94,38,2.34,.32);
   for(let j=-4;j<=4;j++)box(tan,x+j*4.5,6.96,z+11.44,.41,11.2,1.17);
   box(0xdcd1bf,x,12.34,z+23,41,.69,24);
  }else if(beach){
   for(let j=0;j<6;j++){
    const xx=x+j*7-17;
    round(steel,xx,2.63,z+14,.137,3.71,.137);
    obj(spire,j%3?ivory:0x659da4,xx,4.8,z+14,5.9,1.26,5.9);
    box(ivory,xx,1.26,z+10,2,.68,3.68);
   }
  }
 }
 for(let i=-11;i<=101;i++){
  const x=i*48;
  for(let j=0;j<3;j++){
   let h=23+Math.pow(rnd(),1.8)*95,w=16+20*rnd(),d=w*(.75+rnd()*.31),z=357+110*j+rnd()*72;
   if(x<630){h*=1.64;z-=94}
   if(x>661&&x<1999){z+=490;h*=.62}
   if(x>2480&&x<3620){z+=179;h*=1.33}
   if(x>3680){h*=.69;z+=62}
   if((Math.abs(x-3372)<98||Math.abs(x-3500)<64)&&j<2)continue;
   tower(x+16*rnd(),z,h,w,d,rnd()*.6-.3)
  }
 }
 // Sky bridge apartments at the inlet. Keep the opening unobstructed so
 // that the sunset can be seen through the towers from the wheel.
 const arcX=324,arcZ=212;
 for(const s of [-1,1]){
  const x=arcX+31*s;
  glazing(0x37566d,x,98,arcZ,33,192,31);
  for(const t of [-1,1]){
   box(0xc9c9c1,x+15.43*t,99,arcZ,1.54,194,33.76);
   box(0x657f85,x+13.69*t,99,arcZ-16,.838,193,1.39);
  }
  for(let k=0;k<49;k++){
   const y=3.86*k+6;
   box(0xcee0de,x,y,arcZ,32.27,.487,33.922);
   box(0x223d4b,x,y+.634,arcZ-16.616,30.461,.791,.208);
  }
  for(let k=-3;k<=3;k++)box(0xa1b6ba,x+3.824*k,98,arcZ-16.89,.247,184,1.13);
 }
 for(const [b,h] of [[4,27],[173,23]]){
  glazing(0x3e697e,arcX,b+h/2,arcZ,37,h,31.28);
  for(let k=0;k<h;k+=3.78)box(0x91a2a3,arcX,b+k,arcZ,35.41,.351,33.51);
 }
 box(ivory,arcX,196.442,arcZ,97,1.46,33.871);
 box(0x46b5c5,arcX,197.201,arcZ-9.5,91,.64,11.38);
 for(let j=-6;j<=6;j++)box(0xded2ba,arcX+j*6.12,198.037,arcZ+4,4.42,1.62,6.327);
 // Low rounded podium with horizontal sunbreaks, a marina crescent and
 // short inset glazing between the thicker limestone reveals.
 for(let i=0;i<12;i++){
  const a=(i-5.5)*.131,x=arcX+69*Math.sin(a),z=arcZ+30-69*Math.cos(a);
  glazing(0x214a5b,x,7,z,9.122,11,13.635,-a);
  for(const y of [3.56,8.134,12.61])box(ivory,x,y,z,9.833,.473,15.793,-a);
  const x1=x+7.486*Math.sin(a),z1=z-7.486*Math.cos(a);
  box(0xdbba85,x1,7.94,z1,.616,9.714,.79,-a);
  for(let k=0;k<4;k++)box(k===3?0xe7d7b8:0x9a8362,x1,9.828+.608*k,z1,8.78,.158,.741,-a);
 }
 for(let k=0;k<2;k++){
  const z=k?55:-55;
  box(0xa07850,17,1,z,238,1.65,5.6);
  for(let i=0;i<13;i++){
   const x=-87+i*17;
   box(0x58483e,x,.76,z*.743,1.8,1.18,24);
   box(0xbf996e,x,1.337,z*.743,1.765,.128,24);
   for(let k=0;k<12;k++)box(0xdcc9a7,x,1.409,Math.sign(z)*(29.69+2*k),1.72,.023,.026);
   for(const sign of [-1,1]){
    box(0x182d36,x+sign*.919,1.16,z*.743,.075,.261,23.78);
    for(let k=0;k<5;k++)round(0xeae6d9,x+sign*.973,.819,Math.sign(z)*(30.28+k*4.75),.226,.787,.226);
   }
   round(0x485766,x,1.81,z*.51,.52,3.52,.52);
   round(0xf3dfcf,x,3.71,z*.51,.535,.34,.535);
  }
 }
 function arch(cx,cy,z,r,thick,scale=1){
  let prev;
  for(let j=0;j<=24;j++){
   const p=V(cx+Math.cos(j*pi/24)*r,cy+Math.sin(j*pi/24)*r*scale,z);
   if(prev)rod(ivory,p,prev,thick);prev=p;
  }
 }
 // The observation wheel has two rims, diagonal lacing, cable spokes, A-frames and cabins.
 round(0xe5c9a8,508,1,126,215,4,122);
 for(let i=0;i<8;i++)tower(390+i*33,152,19+rnd()*15,28,29,.2);
 const wheel=new T.Group();wheel.position.set(508,102,104);scene.add(wheel);
 const white=new T.MeshStandardMaterial({color:0xf5f4ed,roughness:.29,metalness:.24});
 for(const side of [-1,1]){
  const rim=new T.Mesh(new T.TorusGeometry(89,1.18,8,144),white);rim.position.z=side*3.2;wheel.add(rim);
  for(const s of [-1,1])rod(ivory,V(508+s*41,2,104+side*21),V(508,102,104+side*7),3.12)
 }
 function ring(a,z,r=89){return V(508+r*Math.cos(a),102+r*Math.sin(a),104+z)}
 for(let i=0;i<48;i++){
  const a=i*TAU/48;
  for(const d of [-1,1]){
   rod(silver,ring(a,d*3.2),ring(a+TAU/48,-d*3.2),.29);
   rod(0xc8ced2,ring(a,d*3.2,88),ring(a+.38,-d*5,6),.124);
  }
  const p=ring(a,0,92);
  for(const s of [-1,1]){
   dome(0x254756,p.x,p.y,p.z+s*5.04,4.24,3.23,2.48);
   box(0x89adb1,p.x,p.y+.43,p.z+s*5.824,3.21,.734,.293);
   box(0x76919c,p.x+s*1.27,p.y,p.z, .169,3.31,10.713)
  }
  box(0x2a5567,p.x,p.y,p.z,4.08,3.1,10.4);
  box(ivory,p.x,p.y+1.65,p.z,4.48,.55,10.95);
  box(silver,p.x,p.y-1.66,p.z,4.48,.58,10.8);
 }
 rod(ivory,V(508,102,87),V(508,102,121),6);
 // Crescent breakwater, trunk and villa-lined fronds.
 const newRock=new T.DodecahedronGeometry(1,0);
 const palm=(a,r)=>V(1370+r*Math.cos(a),1,175+r*Math.sin(a));
 for(let i=0;i<76;i++){
  const a=pi+(i+.5)*pi/76,p=palm(a,428);
  if(Math.abs(p.x-1370)<222)continue;
  box(0xd1ad81,p.x,.1,p.z,52,3.3,19,-a);
  box(0x668358,p.x,1.54,p.z,36,.67,18.9,-a);
  for(let k=0;k<9;k++){const r=palm(a+k*.0044,454+rnd()*5);obj(newRock,pick([0x625b52,0x857b69,0xb1a183,0x877963]),r.x,.08,r.z,3+rnd()*2,1+rnd(),3+rnd(),rnd()*6)}
  if(Math.abs(p.x-1370)>221&&(p.x<1612||p.x>1747)){
   box(ivory,p.x,6,p.z,15,9,16,-a);box(0xc9b59c,p.x,10.39,p.z,17,1.2,17,-a);
   const pt=palm(a,436);
   box(0x243d43,pt.x,5.92,pt.z,1.3,5.99,11.17,-a);
   for(let q of [-1,1]){
    const pt=palm(a+q*.0096,437);
    box(0x8f7056,pt.x,6.14,pt.z,.56,6.83,.52,-a);
    const wall=palm(a+q*.0128,438);
    dome(0x37572e,wall.x,2.39,wall.z,4.41,2.06,6.022,-a)
   }
   const slab=palm(a,435);
   box(0xe9dbca,slab.x,9.14,slab.z,5,.44,14.84,-a);
   box(0xb5997d,slab.x,5.618,slab.z,5,.374,14.31,-a);
  }
 }
 box(0xc39970,1370,.42,31,39,4,364);
 for(let j=0;j<7;j++)for(const s of [-1,1]){
  let p=V(1370,0,137-j*42);const w=Math.sqrt(369**2-(p.z-175)**2);
  for(let i=1;i<=13;i++){
   const x=1370+s*w*i/14,z=137-j*42-48*Math.sin(i*.21);
   box(seaSand,x,.76,z,w/13+1,3.27,26);box(tan,x,5.86,z,12,7.53,13);box(0xbc7351,x,9.84,z,14,.79,14)
  }
 }
 // Shared construction from the stage. Rotate the USD seaward elevation toward -Z.
 scatter('Cayan',[[145,105,1,0,pi]]);
 scatter('Palace',[[1370,-215,1,0,pi]]);
 scatter('Royal',[[1682,-125,1,0,pi-.805]]);
 scatter('Corniche',[[-160,109,1,0,pi],[40,109,1,0,pi],[240,109,1,0,pi],
                     [-103,-109,1,0,0],[95,-109,.855,0,0],[713,210,.87,0,pi],[913,233,1,0,pi]]);
 // Burj Al Arab and its breakwater are built once in the USD generator.
 scatter('SailHotel',[[2320,132,1,0,pi+.34]]);
 for(let i=0;i<34;i++){
  const h=11+59*Math.pow(Math.sin(i*.076+.51),1.6);
  glazing(0x499eaf,2610+i*5,h/2,293,5.1,h,34);box(ivory,2610+i*5,h,293,5.41,2.12,36)
 }
 // A central core and three round-ended buttresses taper in a spiral.
 // Each buttress steps inward at a different mechanical floor, with no
 // projecting boxes above a setback. The crown continues into a spire.
 const baseX=3372,baseZ=485;
 for(let j=0;j<24;j++){
  const h=17.3,y=h*(j+.5),r=44-1.638*j;
  glazing(0x6591aa,baseX,y,baseZ,r,h,r,0,cylinder);
  for(let k=0;k<3;k++){
   const angle=k*TAU/3+.225,dx=Math.cos(angle),dz=Math.sin(angle);
   const setback=1-(Math.floor((j+k)/3)*3-k)*.041;
   const arm=51.4*setback,diam=21*setback+2.48;
   const x=baseX+dx*arm*.5,z=baseZ+dz*arm*.5;
   const tipX=baseX+dx*arm,tipZ=baseZ+dz*arm;
   glazing(0x759bac,x,y,z,arm,h,diam,-angle);
   glazing(0x608ea5,tipX,y,tipZ,diam,h,diam,0,cylinder);
   box(silver,x,y+h/2,z,arm+.26,.591,diam+.463,-angle);
   round(silver,tipX,y+h/2,tipZ,diam+.413,.578,diam+.413);
   for(const side of [-1,1]){
    const d=side*diam*.503;
    for(let k=1;k<5;k++){
     const t=k/5;
     box(0xa5bac5,baseX+dx*arm*t-dz*d,y,baseZ+dz*arm*t+dx*d,.312,h,.394,-angle);
    }
    if(j<19)for(let k=1;k<4;k++){
     const t=angle+side*.392699*k;
     round(0xd8e1e0,tipX+Math.cos(t)*diam*.501,y,tipZ+Math.sin(t)*diam*.501,.282,h,.282);
    }
    round(0xd0d7d7,tipX-dz*d,y,tipZ+dx*d,.512,h,.512);
    if((j+k)%3===2)box(0x435461,x-dz*d,y+h/2-1.55,z+dx*d,arm,2.39,.232,-angle);
   }
  }
 }
 for(let k=0;k<7;k++){
  const d=7.62-k*.957;
  round(k%2?0x92a9b4:0xaebbbd,baseX,418+10*k,baseZ,d,11,d);
 }
 round(silver,baseX,492,baseZ,1.27,47,1.27);
 for(let s of [-1,1]){
  const x=3060+s*28;
  glazing(steel,x,85,570,43,170,42,.5);
  rod(silver,V(x-15,120,565),V(x+16,220,570),2);round(silver,x+16,193,570,1.29,71,1.29);
 }
 for(const x of [3750,3810]){box(gold,x,55,304,8.75,110,11);box(0xe5bd6e,x,55,298,4.75,110,.7)}
 box(gold,3780,106,304,68,8.7,11);
 box(gold,3780,8,304,68,9,11);
 // Elliptical torus on a landscaped berm. The off-centre aperture passes
 // all the way through the shell. Recessed ribbon windows wrap the outer skin.
 const alloy=new T.MeshStandardMaterial({color:0xbcc9ca,roughness:.32,metalness:.44,side:T.DoubleSide});
 const skin=[],facets=[],inlays=[],steps=100,slices=40;
 function shellPoint(i,j,r=1){
  const u=i*TAU/steps,v=j*TAU/slices;
  const width=(16.75+6.82*Math.cos(u)-2.87*Math.sin(u))*r;
  const X=(43.7+width*Math.cos(v))*Math.cos(u)-6.82,Y=(28.4+width*.91*Math.cos(v))*Math.sin(u);
  return V(3500+X*.991-Y*.132,49+Y*.991+X*.132,348+23.3*r*Math.sin(v));
 }
 for(let i=0;i<steps;i++){
  for(let j=0;j<slices;j++){
   const p=shellPoint(i,j),a=i*slices+j,b=((i+1)%steps)*slices+j,d=(j+1)%slices-j;
   skin.push(p.x,p.y,p.z);facets.push(a,b,b+d,a,b+d,a+d);
  }
 }
 const shell=new T.BufferGeometry();
 shell.setAttribute('position',new T.Float32BufferAttribute(skin,3));shell.setIndex(facets);shell.computeVertexNormals();
 scene.add(new T.Mesh(shell,alloy));
 const ribbon=new T.MeshStandardMaterial({color:0x233b47,roughness:.24,side:T.DoubleSide});
 for(let j=0;j<11;j++){
  for(let i=0;i<200;i++){
   if((i+j*7)%13>9||(i*11+j*9)%47<4)continue;
   const pt=(t,v)=>shellPoint(t,21+j*1.72+Math.sin(t*.51+j)*.49+.31*Math.sin(t*2.1+j*3)+v,1.016);
   const depth=.19+.151*Math.abs(Math.sin(.63*i+j));
   const a=pt(i*.5,0),b=pt(i*.5+.5,0),c=pt(i*.5+.5,depth),d=pt(i*.5,depth);
   for(const p of [a,b,c,a,c,d])inlays.push(p.x,p.y,p.z);
  }
 }
 const bandGeo=new T.BufferGeometry();bandGeo.setAttribute('position',new T.Float32BufferAttribute(inlays,3));bandGeo.computeVertexNormals();
 scene.add(new T.Mesh(bandGeo,ribbon));
 dome(0x478040,3500,1,348,190,30,127);
 for(let i=-2;i<=2;i++)box(i%2?0xbebab2:0x2d5261,3500,4+i*1.17,293,61-5*i,1.22,17);
 // Lattice reveals and a glazed deck inside the Frame.
 for(const x of [3750,3810]){
  box(0x91642d,x,55,297.5,6.4,93,.74);
  for(let i=0;i<17;i++){
   for(const s of [-1,1])rod(0xffce70,V(x+s*3,10+i*5.4,297),V(x-s*3,15.4+i*5.4,297),.482);
  }
 }
 box(0x263f43,3780,106,298,56,3.24,.89);
 for(let i=0;i<26;i++)box(0xebbd67,3753+i*2.16,106,297.38,.28,3.31,.47);
 // Gold rings overlap the glazed observation deck and continue up both jambs.
 const bezel=new T.TorusGeometry(1,.076,5,16),rings=new T.MeshStandardMaterial({roughness:.367,metalness:.56});
 for(let j=0;j<26;j++){
  for(const x of [3750,3810]){
   obj(bezel,0xe4ba64,x,8.73+3.85*j,296.29,2.26,2.27,1,0,rings);
   obj(bezel,0x965c2c,x+1.413,9.826+3.85*j,296.43,1.085,1.084,1,0,rings);
  }
  const x=3752+j*2.24;
  box(0x875321,x,108.78,297.13,1.442,.744,.236);
  box(0xeabf62,x,103.59,297.31,1.97,.822,.26);
 }
 // Date palms use the same leaf and trunk meshes as the resort.
 const palms=[[138.5,60,1.03,5.491],[151.5,60,1.17,5.493]];
 for(let i=-6;i<=6;i++){
  const n=i*11.4;
  palms.push([1682+n*.693+15.57,-125+n*.721-15.26,.75+.19*Math.sin(n),2.44]);
 }
 for(let i=0;i<48;i++){
  const x=3690+17.51*i;
  const z=175.526+1.36*Math.sin(3.17*i);
  if(i%3!==1)palms.push([x,z,1.41+.37*Math.cos(i*2.125),2.53]);
  box(0xac9476,x,2.676,z,5.41,.82,1.86);
  for(let j=-1;j<=1;j++)dome(j?0x405c25:0x5b672c,x+1.752*j,3.21,z,2.431,1.53,1.94);
 }
 for(let i=0;i<235;i++){
  const x=-325+i*21,z=x<2290?176+13*Math.sin(x/55):x<3630?259+22*Math.sin(x*.013):205;
  palms.push([x,z,1.03+rnd()*.59]);
 }
 for(let i=0;i<50;i++){const p=palm(pi+(i+.5)*pi/50,446);if(Math.abs(p.x-1370)>228)palms.push([p.x,p.z,1.11+rnd()*.396,1.23])}
 for(let i=0;i<10;i++)palms.push([450+i*13,98,.75+rnd()*.24]);
 for(let j=0;j<46;j++){
  const x=1165+j*9.1;
  palms.push([x,-283+2.864*Math.sin(j),1.036+rnd()*.547,1.22]);
  palms.push([x,-262+5.91*Math.sin(j*.32),.815+rnd()*.651,1.441]);
 }
 for(let j=0;j<47;j++){
  const x=-247+j*12.536;
  const palmHeight=1.14+rnd()*.56;if(x<129||x>161)palms.push([x,69.571,palmHeight,4.095]);
  if(x<169)palms.push([x,-73.69,1.1+rnd()*.39,3.82]);
  const y=4.64;
  if(x>129&&x<161)continue;
  box(0x28512e,x,y,69.571,1.91,1.098,1.911);
  dome(pick([0x53762e,0x33522f,0x324b25]),x,y+.325,69.73,2.163,1.097,2.166);
 }
 for(let j=0;j<62;j++){
  const x=1165+j*6.525;
  for(let k=0;k<3;k++){
   const y=-275+10.2*Math.sin(j*.382)+k*10;
   dome(pick([0x345221,0x537125,0x1d482c,0x8b8541]),x,2.391,y,3+rnd()*5,3+2.1*rnd(),5.144)
  }
 }
 // Human-scale detail where the promenade meets the Gulf. These are instanced
 // batches shared with the upper skyline, with a lower density on mobile.
 for(let j=0;j<39;j++){
  const x=508+104*Math.cos(pi+j*pi/38),z=126+58*Math.sin(pi+j*pi/38);
  round(0x34414a,x,2.61,z,.43,5.6,.43);
  box(0xd4c6ac,x,3.94,z,7.78,.29,3.18,-pi-j*pi/38);
  if(j%2===0){
   round(steel,x,5.56,z+1,.112,3.76,.112);round(0xf9d392,x,7.57,z+1,.42,.52,.42);
  }
  if(j>5&&j<34&&j%3===0){
   palms.push([x, z+4.36,.728+.138*Math.sin(j),3.35]);
   dome(0x35603a,x,4.39,z+4.4,9,1.9,4.4);
  }
 }
 for(let j=0;j<13;j++){
  const x=436+j*12.22,z=85+.0033*(x-508)**2;
  box(ivory,x,6.23,z,11.73,4.91,9.52);
  box(0x213e4b,x,6.31,z-4.84,10.68,3.95,.373);
  box(j%3?0xb79664:0x406c72,x,8.23,z-5.69,10.76,.32,2.37);
  for(let s=-1;s<=1;s++)box(0xb3a08b,x+s*3.46,6.19,z-5.06,.153,4.09,.23);
  if(j%2===0){box(0x385545,x,9.06,z,10.49,.85,8);box(0xd5b08e,x,9.39,z-3.31,10.91,.438,.24)}
 }
 // Terrace restaurants and groves soften the long seawall at the beach hotels.
 for(let i=0;i<42;i++){
  const x=2411+22*i,z=270+16*Math.sin(i*.37);
  const b=8+Math.sin(i*2.16)*3;
  if(i<10 || i>18){
   box(0xe4c9a3,x,b*.5+2,z,19.68,b,16.9);
   box(0x25445a,x,b*.5+1.95,z-8.48,17.4,b*.781,.52);
   box(i%3?0xf2ead9:0x884d38,x,b+1.814,z-1.83,21.92,.72,18.53);
   for(let k=-2;k<=2;k++)box(0xbda17b,x+4.22*k,b*.5+1.36,z-9.48,.57,b,.57);
  }
  if(i%4===0){
   box(0xd5b490,x+3,10,z+4,7.2,18,7.2);
   box(0x6f5545,x+3,18,z+.25,5.7,5.14,.21);
   box(0xead3a7,x+3,20.65,z+4,8.1,.8,8.14);
   for(let k=-2;k<=2;k++)box(tan,x+3+k*1.236,18,z, .261,5.11,8.32)
  }
  for(let k=0;k<3;k++){
   const tx=x+7*k-6;
   palms.push([tx,z-16+2*Math.sin(i+k),1.07+.32*Math.sin(k*5.289+i*4.72),1.8]);
   dome(k%2?0x406532:0x426230,tx,2.87,z-14,8.51,4.27,5.4)
  }
 }
 for(let i=0;i<19;i++){
  const x=2320+52*Math.cos(i*TAU/19),z=132+52*Math.sin(i*TAU/19);
  palms.push([x,z,1.37+.16*Math.sin(i*3.26),4.13]);
  dome(i%2?0x3d5c27:0x466738,x,4.83,z,12.75,3.11,6.85)
 }

 function scatter(key,pts,glassy=false){
  // A single bounding sphere for every palm on the coast defeats frustum
  // culling in both the primary view and the reflected view. Preserve each
  // individual transform and let Three.js reject only off-camera groups.
  const plots=new Map();
  for(const pt of pts){
   const plot=key==='PalmB'?Math.floor(pt[0]/420):0;
   if(!plots.has(plot))plots.set(plot,[]);
   plots.get(plot).push(pt);
  }
  for(const [mat,geo] of Object.entries(geometry[key])){
   const m=look[mat].clone();m.side=T.DoubleSide;
   if(mat==='LagoonPane'){m.roughness=.223;m.metalness=.095}
   if(mat==='LagoonShade'){m.roughness=.217;m.metalness=.105}
   if(mat==='ReefGlass'){m.roughness=.213;m.metalness=.085}
   if(mat==='SatinRail')window.AquaFinRail(m);
   if(mat==='SailBlue'){
    m.envMapIntensity=.41;m.roughness=.25;
    m.customProgramCacheKey=()=>'jumeirah.sapphire';
    m.onBeforeCompile=shader=>{
     shader.uniforms.dusk=sea.uniforms.gold;
     shader.vertexShader='varying vec3 sail;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nsail=position;');
     shader.fragmentShader='uniform float dusk; varying vec3 sail;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',[
      'vec3 d=inverseTransformDirection(reflect(-normalize(vViewPosition),normal),viewMatrix);',
      'float g=1.-smoothstep(.004,.074+min(.19,fwidth(sail.x)*.17),abs(fract(sail.x/2.61)-.5));',
      'float bay=floor(sail.x/2.61)+floor(sail.z/3.604)*119.;',
      'float lamp=fract(sin(bay*3.631)*27806.);',
      'vec3 tint=mix(vec3(.038,.204,.32),vec3(.162,.241,.294),dusk);',
      'outgoingLight=outgoingLight*.41+tint*(.24+.71*max(d.y,0.)+.087*lamp)+.042*g;',
      'outgoingLight+=vec3(.41,.215,.067)*dusk*smoothstep(.926,.993,lamp);',
      '#include <opaque_fragment>'].join('\n'));
    }
   }
   if(mat==='CoralStucco'||mat==='RoseStone'){m.color.multiplyScalar(1.034)}if(glassy&&mat==='MarineGlass'){m.transparent=false;m.opacity=1;m.depthWrite=true;m.color.set(0x263d4c)}
   if(['LagoonPane','Balcony','LagoonShade','HarbourShade','SeaCurtain','NightSuite','Spandrel','CoralStucco','RoseStone'].includes(mat)){
    m.customProgramCacheKey=()=>'waterside.3.'+mat+'.'+key;
    m.onBeforeCompile=shader=>{
     shader.uniforms.dusk=sea.uniforms.gold;
     shader.uniforms.lightDir=sea.uniforms.sunVec;
     shader.vertexShader='varying vec3 unitP,quayP;\n'+shader.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\nunitP=position;quayP=(modelMatrix*instanceMatrix*vec4(position,1.)).xyz;');
     const stone=mat==='CoralStucco'||mat==='RoseStone';
     const room=mat==='NightSuite'||mat==='SeaCurtain';
     const pane=mat==='LagoonPane'||mat==='LagoonShade'||mat==='Spandrel';
     shader.fragmentShader='varying vec3 unitP,quayP;uniform float dusk;uniform vec3 lightDir;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',[
      'vec3 nWall=inverseTransformDirection(normal,viewMatrix),vw=normalize(cameraPosition-quayP);',
      'vec3 rr=reflect(-vw,nWall);',
      'float paneCoord=abs(nWall.z)>.55?unitP.x:unitP.y;',
      'vec2 stack=vec2(paneCoord/2.25,unitP.z/'+(key==='Cayan'?'3.05':key==='Royal'?'3.808':'3.583')+');',
      'vec2 bay=floor(stack);float pick=fract(sin(dot(bay,vec2(5.701,37.39))+floor(quayP.x/97.))*4882.75);',
      'vec2 paneUv=fract(stack);float vFrame=1.-smoothstep(.001,.027+min(.15,fwidth(stack.x)*.65),abs(paneUv.x-.5));',
      'float overhang=1.-smoothstep(.59,.973,fract(stack.y-.367));',
      stone ? 'float patina=fract(sin(dot(floor(unitP.xz*9.),vec2(12.11,38.92)))*8223.11);outgoingLight*=.661+.301*overhang+.043*pick+.026*patina;outgoingLight+=vec3(.185,.066,.018)*dusk*(.31+.69*overhang);'
       :room ? 'outgoingLight*=.66+.13*sin(unitP.x*18.6);outgoingLight+=vec3(.4,.165,.052)*dusk*(.04+.73*pick);'
       : [ 'vec3 hue=mix(vec3(.133,.281,.371),vec3(.341,.265,.241),dusk);',
        'float high=sin(3.*rr.x+1.415*rr.z)*.075+.161;float sector=atan(rr.x,rr.z)*66.;',
        'float stepId=floor(sector);float edge=mix(fract(sin(stepId*.973)*817.57),fract(sin((stepId+1.)*.973)*817.57),smoothstep(.29,.71,fract(sector)));',
        'float bldg=1.-smoothstep(.031,.048,rr.y-high*edge-.148*edge);',
        'float facing=.23+.77*clamp(dot(vw,nWall),0.,1.);',
        'vec3 reflectPane=hue*(.37+clamp(rr.y,0.,.83))*(1.-(.22+.39*edge)*bldg);',
        'reflectPane+=vec3(1.,.679,.32)*pow(max(0.,dot(lightDir,rr)),137.)*.81;',
        'vec3 viewIn=mix(vec3(.012,.036,.054),vec3(.048,.086,.105),pick);',
        'viewIn+=vec3(.54,.276,.087)*dusk*smoothstep(.854,.878,pick)*(.39+.61*overhang);',
        'viewIn+=vec3(.074,.069,.063)*step(.62,pick)*(1.-smoothstep(.12,.23,paneUv.x));',
        'float head=abs(dot(nWall,vw));',
        'vec2 viewBack=paneUv+.265*vec2(dot(vw,vec3(nWall.z,0.,-nWall.x)),vw.y)/max(.37,head);',
        'float reveal=smoothstep(.004,.16,min(viewBack.x,1.-viewBack.x));',
        'float venetian=.65+.29*cos(viewBack.y*54.)*(1.-smoothstep(.026,.089,fwidth(stack.y)));',
        'float drape=step(.6,pick)*(1.-smoothstep(.001,.16+pick*.26,paneUv.x));',
        'viewIn+=vec3(.14,.114,.092)*drape*venetian;',
        'viewIn*=.51+.39*reveal+.16*head;',
        'float soffit=1.-smoothstep(.0,.34,abs(viewBack.y-.796));',
        'viewIn+=vec3(.42,.223,.089)*dusk*smoothstep(.778,.889,pick)*soffit;',
        'reflectPane+=mix(vec3(.088,.108,.129),vec3(.201,.107,.036),dusk)*smoothstep(.07,.54,rr.y);',
        'vec3 bayFinish=mix(reflectPane,viewIn,(.33+.26*facing)*(.37+.63*head));',
        'outgoingLight=mix(outgoingLight*.67,bayFinish,'+(pane?'.837':'.54')+')*(.84+.17*overhang);',
        'outgoingLight+=vec3(.049,.056,.061)*vFrame;'
       ].join('\n'),
      '#include <opaque_fragment>'
     ].join('\n'));
    };
   }
   if(['Porcelain','QuayStone','HarbourPearl','HarbourSteel','PearlStone','Vault','HarbourSand'].includes(mat)){
    m.customProgramCacheKey=()=>'revetment.2.'+mat;
    m.onBeforeCompile=shader=>{
     shader.uniforms.dusk=sea.uniforms.gold;
     shader.vertexShader='varying vec3 masonryP;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nmasonryP=position;');
     shader.fragmentShader='varying vec3 masonryP;uniform float dusk;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',[
      'float base=1.-smoothstep(2.,23.,masonryP.z);',
      'vec3 face=inverseTransformDirection(normal,viewMatrix);',
      'float lowSun=max(0.,face.y);',
      'float ledge=1.-smoothstep(.006,.113,abs(fract(masonryP.z/3.581-.393)-.5));',
      'outgoingLight*=mix(vec3(1.),vec3(.56,.637,.686),base*(1.-lowSun*.72))*(.91+.132*lowSun-.104*ledge);',
      'outgoingLight+=vec3(.118,.071,.025)*dusk*lowSun;',
      '#include <opaque_fragment>'].join('\n'));
    }
   }
   if(key==='Corniche'){
    // Break the four-tower repeat at the individual building, preserving
    // the sill heights of shops and the sea wall across adjoining sections.
    const compile=m.onBeforeCompile,id=m.customProgramCacheKey();
    m.customProgramCacheKey=()=>id+'.marina-wings';
    m.onBeforeCompile=(shader,r)=>{
     compile.call(m,shader,r);
     shader.vertexShader='varying float district;\n'+shader.vertexShader.replace('#include <begin_vertex>',[
      '#include <begin_vertex>',
      'float plot=position.x < -52.7 ? 1. : (position.x < -9.65 ? 2. : (position.x < 41.45 ? 3. : 4.));',
      'float blockID=instanceMatrix[3].x;',
      'district=fract(sin(blockID*.718+2.137*plot)*983.34);',
      'float towerHeight=.693+.483*district;',
      'if(abs(blockID-40.)<.1 && plot==1.)towerHeight=.847;',
      'transformed.z+=max(0.,position.z-13.67)*(towerHeight-1.);'
     ].join('\n'));
     shader.fragmentShader='varying float district;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',[
      'vec3 cladding=mix(vec3(.78,.919,1.15),vec3(1.083,.963,.796),district);',
      'outgoingLight*=cladding*(.77+.247*district);',
      '#include <opaque_fragment>'
     ].join('\n'));
    }
   }
   for(const group of plots.values()){
    const set=new T.InstancedMesh(geo,m,group.length);
    group.forEach(([x,z,s,y=2,rot=x*1.61],i)=>{
     tmp.position.set(x,y,z);tmp.rotation.set(-pi/2,rot,0,'YXZ');tmp.scale.setScalar(s);tmp.updateMatrix();set.setMatrixAt(i,tmp.matrix)
    });
    set.computeBoundingSphere();
    if(key==='Corniche')set.boundingSphere.radius+=39;
    scene.add(set)
   }
  }
 }
 scatter('PalmB',palms.filter((p,i)=>i%(low?4:2)===0||(!low&&((p[0]>1140&&p[0]<1600)||(p[0]>2240&&p[0]<2390)||p[1]<0))));
 const moor=[];
 // Curved piles, mooring hardware and continuous dock-edge bumpers.
 for(const s of [-1,1])for(let j=0;j<12;j++){
  const x=-78+17*j;
  for(const dx of [-6.782,6.782]){
   const u=x+dx,y=1.455;
   round(0x566169,u,.712,s*37.53,.528,2.72,.528);
   round(0xdfd4c3,u,2.05,s*37.53,.552,.182,.552);
   for(let k=0;k<3;k++)round(0x1c3236,u,.194+.251*k,s*37.53,.81,.19,.81);
  }
  for(let i=0;i<3;i++){
   const p=s*(52.43+.437*i);
   box(0x2b444f,x,.56,p,15.18,.411,.562);
   box(0xb5a081,x,1.48,p,15.58,.185,.697);
   if(i===0)for(let k=-2;k<=2;k++)round(0xf4e9cb,x+3*k,1.703,p,.181,.429,.181)
  }
 }
 for(const s of [-1,1])for(let j=0;j<12;j++)moor.push([-78+j*17,39*s,.78+rnd()*.17,0,s===1?0:pi]);
 scatter('Yacht',moor,true);
 // Timber dhows near the creek and lateen sails offshore.
 for(let i=0;i<8;i++){
  const x=3950+i*56,z=151+5.48*Math.sin(i*2.36);
  dome(0x572815,x,.51,z,33,4.93,9.7);
  for(let j=0;j<4;j++)dome(j===3?0xd79c58:0x864727,x,1.04+.43*j,z,31+j*.66,.827,9.51+.21*j);
  box(0x8e5738,x,4.1,z,19,5,7);
  for(const s of [-1,1]){
   rod(0x6f3822,V(x+s*14,2.2,z),V(x+s*17,5.11,z),.57);
   rod(0xcdb18a,V(x,17.64,z),V(x+s*14,2.1,z),.052);
   for(let j=-6;j<=6;j++)round(0x91633f,x+j*1.45,7.995,z+s*3.75,.149,2.312,.149);
  }
  box(i%2?0xc36648:0xe7d3a7,x,9.096,z,20.5,.252,8.61);
  box(0x532519,x,7.53,z-3.83,19.8,.131,.14);
  for(let b=0;b<9;b++)box(0x283e42,x-8+b*2,4.92,z-3.54,1.3,2,.18);
  box(tan,x,6.8,z,20,.68,8);round(0x955736,x,9,z,.4,18,.4);
  const railColour=i%2?0xe8a454:0xc8874b;
  for(let k=-4;k<=4;k++){
   box(railColour,x+2*k,4.92,z-3.682,.108,2.046,.084);
   box(0xffcf87,x+2*k,5.74,z-3.695,1.14,.181,.094);
   round(0x3b2723,x+2*k,7.433,z-4.1,.173,1.034,.173);
  }
  box(railColour,x,7.936,z-4.1,18.31,.152,.153);
  for(const s of [-1,1])rod(0xc69c66,V(x+s*9,7,z-4.6),V(x+s*14,3.13,z-3.25),.181);
  for(let k=-1;k<=1;k++)dome(0x272724,x+8*k,2.12,z-4.74,1.166,1.166,.57);
 }
 const sails=[];
 for(let i=0;i<11;i++){
  const boat=new T.Group(),mast=new T.Mesh(cylinder,white);
  mast.scale.set(.176,18,.176);mast.position.y=9;boat.add(mast);
  const skiff=new T.Mesh(cap,white);skiff.scale.set(14,2.97,3);skiff.position.y=.38;boat.add(skiff);
  for(const sign of [-1,1]){
   const g=new T.BufferGeometry(),p=[0,3,.1,sign*6,2,0,0,sign<0?18:14,.05];
   g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.computeVertexNormals();
   const sail=new T.Mesh(g,new T.MeshStandardMaterial({color:sign<0?0xf5f3ed:pick([0xefe3ca,0x256a8a,0xc78065]),side:T.DoubleSide}));boat.add(sail)
  }
  const p=route.getPointAt((i+.63)/11);boat.position.set(p.x,0,p.z-120-rnd()*160);
  boat.rotation.y=.18+1.7*rnd();scene.add(boat);sails.push([boat,p.x])
 }
 for(const {g,mat,entries} of segments.values()){
  const mesh=new T.InstancedMesh(g,mat,entries.length);
  entries.forEach(([matrix,color],i)=>{mesh.setMatrixAt(i,matrix);mesh.setColorAt(i,new T.Color(color))});
  mesh.computeBoundingSphere();scene.add(mesh)
 }
 segments.clear();
 function update(t){
  for(const [b,x] of sails){b.position.x=x+Math.sin(t*.026+x)*57;b.position.y=.18*Math.sin(t*1.4+x);b.rotation.z=.053*Math.cos(t*1.38+x)}
 }
 return {stops,route,length,update};
};
