// A second scene in the same AquaFin renderer. Reuse the exact yacht hull, decks,
// surface maps and collision layout generated for the OpenUSD stage.
'use strict';
// Thin polished tubes need a wider specular lobe than mirror hardware.
// The same response is used on the pier, the sailing yacht and the moored fleet.
window.AquaFinRail=function(mat){
 mat.roughness=.43;mat.metalness=.51;mat.envMapIntensity=.42;mat.flatShading=false;
 mat.customProgramCacheKey=()=>'aquafin.satin-rail.2';
 mat.onBeforeCompile=shader=>{
  shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',[
   'float rangeFade=smoothstep(8.,38.,length(vViewPosition));',
   'float skyRail=dot(normal,normalize(vViewPosition));',
   'vec3 brushed=vec3(.235,.281,.298)+.103*abs(skyRail);',
   'vec3 bounded=outgoingLight/(1.+outgoingLight*1.09);',
   'outgoingLight=mix(bounded,brushed,.23+.61*rangeFade);',
   '#include <opaque_fragment>'].join('\n'));
 };
};

window.AquaFinVoyage=function({T,renderer,canvas,geometry:source,look,D,daySky,studio,maps,boardLamp,restore}){
 const $=id=>document.getElementById(id),dlg=$('voyage'),area=$('seaDrag'),docs=$('svDocs');
 const V=(...v)=>new T.Vector3(...v),pi=Math.PI,TAU=2*pi;
 const clamp=(a,l,h)=>Math.max(l,Math.min(a,h)),smooth=(a,b,t)=>a+(b-a)*t;
 const decay=(a,b,dt,k)=>smooth(a,b,1-Math.exp(-dt*k)),delta=(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a));
 const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
 const low=(navigator.hardwareConcurrency||8)<6||innerWidth<820||matchMedia('(pointer:coarse)').matches;
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(65,1,.045,6100),boat=new T.Group(),model=new T.Group(),rig=new T.Group();
 scene.fog=new T.FogExp2(0xbdd6e4,.000331);
 scene.add(boat);boat.add(model,rig);rig.add(cam);
 model.rotation.set(-pi/2,pi,0,'YXZ');
 // Match the USD surface cleanup only in the cruise. Share the original
 // attributes (including texture seams) and leave the island buffers alone.
 function cleanGeometry(src){
  const p=src.attributes.position.array,ix=src.index.array,kept=[],seen=new Set();
  const ids=new Map(),vertex=new Uint32Array(p.length/3);
  for(let i=0;i<p.length;i+=3){
   const key=Math.round(p[i]*1e5)+','+Math.round(p[i+1]*1e5)+','+Math.round(p[i+2]*1e5);
   if(!ids.has(key))ids.set(key,ids.size);
   vertex[i/3]=ids.get(key);
  }
  const a=V(),b=V(),c=V();
  for(let i=0;i<ix.length;i+=3){
   a.fromArray(p,ix[i]*3);b.fromArray(p,ix[i+1]*3);c.fromArray(p,ix[i+2]*3);
   if(b.sub(a).cross(c.sub(a)).lengthSq()<=1e-20)continue;
   const key=[vertex[ix[i]],vertex[ix[i+1]],vertex[ix[i+2]]].sort((x,y)=>x-y).join(',');
   if(seen.has(key))continue;
   seen.add(key);kept.push(ix[i],ix[i+1],ix[i+2]);
  }
  if(kept.length===ix.length)return src;
  const geo=new T.BufferGeometry();
  for(const [key,attr] of Object.entries(src.attributes))geo.setAttribute(key,attr);
  geo.setIndex(kept);geo.boundingSphere=src.boundingSphere;
  return geo;
 }
 const geometry={...source};
 for(const [asset,names] of Object.entries({
  Superyacht:['Olive','Lime','Lemon','SatinGold'],
  MotorSuite:['SatinGold','Leather','Olive','Lime','Lemon'],
  Palace:['RoseStone','LightWash','Vault']
 })){
  geometry[asset]={...source[asset]};
  for(const name of names)if(source[asset][name])geometry[asset][name]=cleanGeometry(source[asset][name]);
 }
 // Rasterise the actual cabin and deck triangles once in vessel coordinates.
 // Filtered levels of this occupancy volume give soft contact shading that
 // stays attached to the furniture through rolls, deck changes and sunsets.
 function contactVolume(){
  if(!renderer.capabilities.isWebGL2||low)return null;
  const nx=96,ny=320,nz=120,slab=nx*ny,field=new Uint8Array(slab*nz);
  for(const asset of ['Superyacht','MotorSuite']){
   for(const [key,geo] of Object.entries(geometry[asset])){
    const xyz=geo.attributes.position.array,index=geo.index?.array; if(!index)continue;
    if(look[key].transparent||/Glass|LED|Lamp|Cove|LightWash|Crystal|Ripple|Rail|Seam|Opal/.test(key))continue;
    const coord=new Float32Array(xyz.length);
    for(let j=0;j<xyz.length;j+=3){
     coord[j]=xyz[j]*9+48;coord[j+1]=xyz[j+1]*9+123;coord[j+2]=xyz[j+2]*9+7;
    }
    for(let i=0;i<index.length;i+=3){
     const a=3*index[i],b=3*index[i+1],c=3*index[i+2];
     const x=coord[a],y=coord[a+1],z=coord[a+2];
     const ux=coord[b]-x,uy=coord[b+1]-y,uz=coord[b+2]-z;
     const vx=coord[c]-x,vy=coord[c+1]-y,vz=coord[c+2]-z;
     const steps=1+Math.floor(1.26*Math.max(Math.abs(ux),Math.abs(uy),Math.abs(uz),Math.abs(vx),Math.abs(vy),Math.abs(vz)));
     for(let u=0;u<=steps;u++){
      const f=u/steps,ax=x+ux*f,ay=y+uy*f,az=z+uz*f;
      for(let v=0;v<=steps-u;v++){
       const g=v/steps,ix=Math.floor(ax+vx*g),iy=Math.floor(ay+vy*g),iz=Math.floor(az+vz*g);
       if(ix>=0&&ix<nx&&iy>=0&&iy<ny&&iz>=0&&iz<nz)field[ix+iy*nx+iz*slab]=255;
      }
     }
    }
   }
  }
  const t=new T.Data3DTexture(field,nx,ny,nz);
  t.format=T.RedFormat;t.type=T.UnsignedByteType;t.generateMipmaps=true;
  t.minFilter=T.LinearMipmapLinearFilter;t.magFilter=T.LinearFilter;t.needsUpdate=true;
  return t;
 }
 const volume=contactVolume();
 function groundMaterial(m){
  const original=m.onBeforeCompile,cache=m.customProgramCacheKey();
  m.customProgramCacheKey=()=>cache+'.occlusion';
  m.onBeforeCompile=(shader,r)=>{
   original.call(m,shader,r);
   shader.uniforms.solid={value:volume};
   shader.vertexShader='varying vec3 solidP;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nsolidP=position;');
   shader.fragmentShader='varying vec3 solidP; uniform highp sampler3D solid;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',[
    'vec3 grad=cross(dFdx(solidP),dFdy(solidP));',
    'vec3 sideN=grad*inversesqrt(max(dot(grad,grad),1.e-22));',
    'vec3 cell=(solidP*9.+vec3(48.,123.,7.))/vec3(96.,320.,120.);',
    'vec3 biasN=sideN/vec3(96.,320.,120.);',
    'float contact=textureLod(solid,cell+biasN*1.87,1.).r;',
    'float broad=textureLod(solid,cell+biasN*3.43,2.).r;',
    'float shelter=textureLod(solid,cell+biasN*6.8,3.).r;',
    'float cavity=clamp(.77*contact+.78*broad+.63*shelter-.052,0.,.69);',
    'outgoingLight*=1.-cavity*vec3(.83,.881,.916);',
    '#include <opaque_fragment>'
   ].join('\n'));
  };
 }
 // A separate linear cube records the city's actual elevations. Sample the
 // radiance directly, avoiding a full environment prefilter on every update.
 const captureTarget=()=>new T.WebGLCubeRenderTarget(low?128:256,{generateMipmaps:false,minFilter:T.LinearFilter});
 let coastCube=captureTarget(),spareCube=captureTarget();
 const coastCurrent={value:coastCube.texture},coastPrior={value:coastCube.texture},coastMix={value:1};
 const probeCam=new T.PerspectiveCamera(90,1,.24,5300);
 const probeFaces=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
 const captureOrder=[0,4,1,5,2,3],probeOrigin=V(),probeTarget=V();
 let captureFace=6,lastProbe=-20,probeGold=-2,blendStart=-20;
 const marineGlass=[],clockTime={value:0},tint={value:1};
 for(const asset of ['Superyacht','MotorSuite']){
  for(const [name,geo] of Object.entries(geometry[asset])){
   const mat=look[name].clone();
   mat.side=T.DoubleSide;
   if(name==='Crystal'){
    mat.roughness=.062;mat.envMapIntensity=.76;mat.opacity=.21;mat.side=T.DoubleSide;
    mat.customProgramCacheKey=()=>'aquafin-crystal';
    mat.onBeforeCompile=shader=>{
     shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',[
      'float rim=pow(1.-min(1.,abs(dot(normal,normalize(vViewPosition)))),3.3);',
      'outgoingLight=mix(outgoingLight,vec3(.69,.848,.872),.34+.57*rim);',
      'diffuseColor.a+=.46*rim;','#include <opaque_fragment>'
     ].join('\n'))
    };
   }
   if(name.startsWith('Plaid')){
    mat.roughness=.86;mat.metalness=.002;mat.envMapIntensity=.18;
    mat.customProgramCacheKey=()=>'aquafin-linen';
    mat.onBeforeCompile=shader=>{
     shader.vertexShader='varying vec3 weaveP;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nweaveP=position;');
     shader.fragmentShader='varying vec3 weaveP;\n'+shader.fragmentShader.replace('#include <color_fragment>',[
      '#include <color_fragment>',
      'vec2 q=weaveP.xy+vec2(weaveP.z*.53,.013*sin(weaveP.x*5.));',
      'vec2 stripe=abs(fract(vec2(q.x+q.y,q.y-q.x)*1.715)-.5);',
      'vec2 w=vec2(1.)-smoothstep(vec2(.113),vec2(.24),stripe);',
      'float lightThread=1.-smoothstep(.003,.017,min(stripe.x,stripe.y));',
      'vec3 check=mix(vec3(.686,.624,.549),vec3(.243,.236,.219),(w.x+w.y)*.46);',
      'diffuseColor.rgb=mix(diffuseColor.rgb,check,.743)+lightThread*.044;'
     ].join('\n'));
    }
   }
   if(name==='MarineGlass'){
    mat.color.set(0x9ac5d2);mat.roughness=.155;mat.metalness=0;mat.opacity=.119;mat.transparent=true;mat.depthWrite=false;mat.forceSinglePass=true;marineGlass.push(mat);
   }
   if(name==='SatinRail')window.AquaFinRail(mat);
   if(name==='MarineSteel'||name==='Brass'){mat.metalness=.73;mat.roughness=.296;mat.envMapIntensity=.78}
   if(name==='MarineSteel'){mat.roughness=.285;mat.metalness=.74}
   if(/LampEdge|Opal|Alabaster|Amber/.test(name)){mat.emissive.set(0xffb464);mat.emissiveIntensity=1.62}

   if(['Polar','PearlHull','Quilt','PoolRipple','PoolGlass','MarineGlass','MarineSteel','IceGlass','PoolLiner','Chalk','SilkOak','Wool'].includes(name)){
    if(name==='Polar'||name==='PearlHull'){mat.metalness=.035;mat.roughness=.235;mat.envMapIntensity=.26}
    if(name==='PoolGlass'){mat.transparent=true;mat.depthWrite=false;mat.opacity=.477;mat.forceSinglePass=true;mat.color.set(0x57bfca);mat.envMapIntensity=.19;mat.roughness=.118;mat.metalness=0}
    if(name==='PoolRipple'){mat.color.set(0x239ca7);mat.transparent=true;mat.opacity=.756;mat.depthWrite=false;mat.forceSinglePass=true;mat.roughnessMap=null;mat.roughness=.165;mat.metalness=0}
    mat.customProgramCacheKey=()=>'aquafin.marine.'+name;
    mat.onBeforeCompile=shader=>{
     shader.uniforms.oceanClock=clockTime;shader.uniforms.golden=tint;
     shader.uniforms.harbourView=coastCurrent;
     shader.uniforms.harbourPrior=coastPrior;
     shader.uniforms.harbourMix=coastMix;
     shader.vertexShader='varying vec3 boatP;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nboatP=position;');
     shader.fragmentShader=[
      'uniform samplerCube harbourView,harbourPrior; varying vec3 boatP;uniform float oceanClock,golden,harbourMix;',
      'vec3 coastAt(vec3 d){return mix(textureCube(harbourPrior,d).rgb,textureCube(harbourView,d).rgb,harbourMix);}',
      shader.fragmentShader].join('\n');
     const fx={
      MarineGlass:[
       'vec3 glassRay=reflect(-localViewV,normalize(normal));',
       'vec3 wr=inverseTransformDirection(glassRay,viewMatrix);',
       'vec3 viewCoast=coastAt(wr);',
       'float atSea=smoothstep(.14,.6,opacity);',
       'vec3 coat=mix(vec3(.362,.588,.664),vec3(.46,.54,.631),golden);',
       'float gasket=smoothstep(.005,.058,abs(boatP.z-3.287));',
       'outgoingLight=mix(outgoingLight*.61,coat*viewCoast*(.82+.56*fres),.28+.42*atSea)*(.76+gasket*.24);',
       'diffuseColor.a=opacity*(.858+.14*fres)+fres*.126;'
      ],
      Polar:['vec3 paintReflect=coastAt(reflect(-inverseTransformDirection(localViewV,viewMatrix),worldN));',
             'outgoingLight+=paintReflect*(.017+.081*fres);',
             'outgoingLight+=vec3(.31,.116,.036)*golden*(.49+.51*ripple)*max(0.,-dot(worldN,vec3(0,1,0)));',
             'outgoingLight+=vec3(.005,.017,.026)*ripple;',
             'float capLine=min(abs(boatP.z-5.04),min(abs(boatP.z-7.583),abs(boatP.z-10.13)));',
             'outgoingLight+=vec3(.482,.216,.051)*golden*exp(-capLine*10.)*smoothstep(1.75,6.72,boatP.y);',
             'float stripGlow=exp(-abs(boatP.z-1.073)*5.)*smoothstep(16.2,18.,boatP.y);outgoingLight+=vec3(.19,.092,.021)*stripGlow;'],
      PearlHull:[
       'vec3 keelRay=inverseTransformDirection(reflect(-localViewV,normal),viewMatrix);',
       'float bounced=1.-smoothstep(.093,2.48,boatP.z);',
       'outgoingLight*=mix(vec3(1.),vec3(.58,.736,.807),bounced);',
       'outgoingLight+=coastAt(keelRay)*(.036+.13*fres);',
       'outgoingLight+=vec3(.059,.173,.184)*bounced*ripple;'],
      MarineSteel:[
       'vec3 chrome=inverseTransformDirection(reflect(-localViewV,normal),viewMatrix);',
       'float horizon=smoothstep(-.095,-.01,chrome.y)*(1.-smoothstep(.014,.224,chrome.y));',
       'vec3 reflectedSky=mix(vec3(.029,.082,.106),vec3(.669,.745,.838),smoothstep(-.235,.382,chrome.y));',
       'vec3 quayLight=coastAt(chrome);',
       'reflectedSky=mix(reflectedSky,quayLight,.65-.24*smoothstep(7.,34.,length(vViewPosition)));',
       'outgoingLight=.37*outgoingLight/(1.+.42*outgoingLight)+reflectedSky*(.47+.294*fres)+horizon*mix(vec3(.41,.464,.49),vec3(.548,.34,.18),golden)*(1.-.81*smoothstep(4.,25.,length(vViewPosition)));'
      ],
      Chalk:['outgoingLight*=.896+.104*smoothstep(.0,.42,fract(boatP.z+.379));outgoingLight+=.052*fres;'],
      Quilt:[
       'vec2 q=vec2((boatP.x+boatP.y)*12.4,boatP.z*9.7);',
       'vec2 weft=abs(fract(vec2(q.x+q.y,q.x-q.y))-.5);',
       'float raised=smoothstep(.018,.069,min(weft.x,weft.y));',
       'float puff=sin(min(1.,weft.x*2.)*1.571)*sin(min(1.,weft.y*2.)*1.571);outgoingLight*=.583+.33*raised+.236*puff;outgoingLight+=vec3(.046)*fres;'
      ],
      PoolLiner:['vec2 tile=fract(vec2(boatP.x+boatP.y,boatP.z+boatP.y)*17.);',
        'outgoingLight=mix(outgoingLight,vec3(.009,.127,.231),.74)+vec3(.018,.129,.148)*ripple;',
        'outgoingLight+=vec3(.044)*smoothstep(.89,.98,max(tile.x,tile.y));'],
      PoolGlass:[
       'vec3 frontRay=inverseTransformDirection(reflect(-localViewV,normal),viewMatrix);',
       'vec3 harbour=coastAt(frontRay);',
       'float upperPool=step(4.,boatP.z);',
       'float x=boatP.x-.579*upperPool;',
       'float z=(boatP.z-mix(1.188,5.278,upperPool))/mix(1.588,.773,upperPool);',
       'float depth=clamp(1.-z,0.,1.);',
       'float surfaceLine=exp(-abs(z-.934+.008*sin(x*4.7+tt))*83.);',
       'float bubbles=sin(x*11.+.85*sin(z*13.+tt))*cos(z*8.+.5*sin(x*18.+tt*1.3));',
       'float glow=exp(-17.*abs(abs(x)-1.272)-7.*abs(z-.43));',
       'vec3 waterTint=mix(vec3(.012,.132,.251),vec3(.072,.614,.711),z*.87);',
       'waterTint+=vec3(.061,.196,.218)*(.38*bubbles+.83*glow+.91*surfaceLine);',
       'outgoingLight=mix(waterTint,harbour,.17+.49*fres)+.091*outgoingLight;',
       'diffuseColor.a=opacity+.16*depth+.093*fres;'
      ],
      PoolRipple:[
       'vec2 p=boatP.xy*5.;float t=oceanClock*.78;',
       'float lines=sin(p.x*1.992+1.67*cos(p.y*1.572+t)+t)+cos(p.y*2.459+1.118*sin(p.x+t)-t);',
       'vec3 poolRay=inverseTransformDirection(reflect(-localViewV,normal),viewMatrix);',
       'float shine=.12+.55*pow(max(0.,1.-abs(lines)*.77),7.);',
       'outgoingLight=mix(outgoingLight*.34,vec3(.006,.156,.209),.796)+vec3(.353,.756,.843)*(ripple*.117+shine*.37+fres*.381);',
       'vec3 poolHighlight=coastAt(normalize(poolRay+.059*vec3(cos(p.x-t),lines,sin(p.y+t))));',
       'outgoingLight=mix(outgoingLight,poolHighlight*(.68+.37*shine),.198+.401*fres);',
       'vec2 riff=boatP.xy*vec2(17.,33.);riff+=vec2(2.9*sin(p.y*1.83+t)+sin(p.x*1.17),2.31*cos(p.x*2.1-t*.87)+sin(p.y+t));',
       'float wavelets=sin(riff.x+sin(riff.y*.38+t)+t)*cos(riff.y+sin(riff.x*.35-t)+t*.47);',
       'float caustic=exp(-12.*abs(wavelets+.4*sin(riff.x*.48+riff.y*.31)))*(1.-smoothstep(.22,1.28,length(fwidth(riff))));outgoingLight+=vec3(.16,.247,.296)*(.09*wavelets+.57*caustic);'
      ],
      IceGlass:['float star=fract(sin(dot(floor(boatP.xy*108.),vec2(17.59,311.14)))*8922.77);',
       'float scale=1.-smoothstep(.32,1.,length(fwidth(boatP.xy))*108.);',
       'outgoingLight+=vec3(.53,.91,1.)*mix(.028,step(.951,star)*(.58+sin(star*211.+oceanClock)*.25),scale);'],
      SilkOak:['vec2 woodUV=vec2(boatP.x+boatP.y,boatP.z);',
       'float grain=sin(woodUV.x*348.+sin(woodUV.y*4.9)*3.31+sin(woodUV.x*55.));',
       'outgoingLight=outgoingLight*(1.+grain*.049*(1.-smoothstep(.002,.016,fwidth(woodUV.x))))+vec3(.049,.028,.014);'],
      Wool:['outgoingLight*=.93;']
     }[name].join('\n');
     shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',[
       'vec3 localViewV=normalize(vViewPosition);vec3 worldN=inverseTransformDirection(normal,viewMatrix);',
       'float fres=pow(max(0.,1.-abs(dot(normal,localViewV))),3.);',
       'vec2 lp=boatP.xy+boatP.z;float tt=oceanClock;',
       'float ripple=.5+.5*sin(lp.x*5.61+tt+sin(lp.y*3.+tt*.49))*sin(lp.y*8.89-tt*1.3+cos(lp.x*3.497-tt*.71));',
       fx,'#include <opaque_fragment>'].join('\n'));
    }
   }

   if(name==='LightWash'){mat.color.set(0xf9ac6f);mat.emissive.set(0xff9542);mat.emissiveIntensity=.87}
   if(['Indigo','Quilt','Sheets','Biscuit','Parchment','Chalk','Wool','Leather'].includes(name)){
    mat.metalness=.002;mat.roughness=name==='Leather'?.54:.88;mat.envMapIntensity=.126;
    if(name==='Indigo'){mat.color.set(0x3d6379);mat.emissive.set(0x152433);mat.emissiveIntensity=.41}
    if(name==='Quilt')mat.color.multiplyScalar(1.23);
    if(mat.roughnessMap&&name!=='Leather')mat.roughnessMap=null;
    const originalCloth=mat.onBeforeCompile,clothProgram=mat.customProgramCacheKey();
    mat.customProgramCacheKey=()=>clothProgram+'.linen';
    mat.onBeforeCompile=(shader,r)=>{
     originalCloth.call(mat,shader,r);
     shader.vertexShader='varying vec3 fabricPoint;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nfabricPoint=position;');
     shader.fragmentShader='varying vec3 fabricPoint;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',[
      'vec2 weave=vec2(fabricPoint.x+.823*fabricPoint.y,fabricPoint.z+.61*fabricPoint.y);',
      'float close=1.-smoothstep(.0022,.009,length(fwidth(weave)));',
      'float thread=sin(weave.x*911.)*sin(weave.y*886.);',
      'float rimlight=pow(max(0.,1.-abs(dot(normal,normalize(vViewPosition)))),2.3);',
      'outgoingLight*=.984+.06*thread*close;',
      'outgoingLight+=vec3(.087,.078,.069)*rimlight;',
      '#include <opaque_fragment>'
     ].join('\n'));
    }
   }
   if(name==='StepLED'||name==='Cove'){mat.emissive.set(0xffad56);mat.emissiveIntensity=3.84}
   if(name==='MarineTeak'){
    mat.color.multiplyScalar(.786);
    mat.onBeforeCompile=shader=>{
     shader.vertexShader='varying vec3 deckLocal;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\ndeckLocal=position;');
     shader.fragmentShader='varying vec3 deckLocal;\n'+shader.fragmentShader.replace('#include <color_fragment>',[
      '#include <color_fragment>',
      'if(deckLocal.y< -6.07||deckLocal.z>5.12||deckLocal.y>9.56||abs(deckLocal.x)>2.51){',
      ' float f=deckLocal.x/.117;float w=clamp(fwidth(f),.002,.43);',
      ' float line=1.-smoothstep(.001,.016+w,min(fract(f),1.-fract(f)));',
      ' float joint=abs(fract((deckLocal.y+1.391*mod(floor(f),4.))*.185)-.5);',
      ' float groove=1.-smoothstep(.0009,.0016+fwidth(deckLocal.y)*.115,joint);',
      ' diffuseColor.rgb*=1.-.71*line*clamp(.052/w,.17,1.)+.08*cos(floor(f)*37.97)-.32*groove*(1.-smoothstep(.018,.11,fwidth(deckLocal.y)));',
      '}'
     ].join('\n'));
     shader.uniforms.twilight=tint;
     shader.fragmentShader='uniform float twilight;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',[
      'vec2 pos=deckLocal.xy;',
      'float softOcclusion=0.;',
      'if(deckLocal.z>2.579&&deckLocal.z<2.693){',
      ' vec2 c=vec2(abs(pos.x)-1.273,pos.y-10.39);vec2 d=max(abs(c)-vec2(1.079,.436),vec2(0.));',
      ' softOcclusion+=.61*exp(-dot(d,d)*6.2);',
      ' vec2 legs=vec2((abs(pos.x)-1.33)*1.59,(pos.y-11.547)*2.26);',
      ' softOcclusion+=.57*exp(-dot(legs,legs));',
      ' vec2 sunbed=max(abs(vec2(abs(pos.x)-3.44,pos.y-12.12))-vec2(.307,.974),vec2(0.));',
      ' softOcclusion+=.53*exp(-dot(sunbed,sunbed)*7.2);',
      ' softOcclusion+=.341*exp(-max(0.,abs(pos.x)-1.66)*4.)*smoothstep(12.08,12.66,pos.y);',
      '}',
      'if(abs(deckLocal.z-5.27)<.081){',
      ' vec2 barStools=vec2(pos.x-1.28,mod(pos.y-.435+.4035,.807)-.4035);',
      ' if(pos.y>-.14&&pos.y<4.162)softOcclusion+=.549*exp(-dot(barStools,barStools)*19.)+.284*exp(-abs(1.77-pos.x)*3.2);',
      ' vec2 stem=vec2(mod(pos.x-.565+.475,.95)-.475,pos.y-6.222-.118*min(abs(pos.x-.565),1.));',
      ' if(pos.x>-.91&&pos.x<1.99)softOcclusion+=.631*exp(-dot(stem,stem)*20.);',
      ' softOcclusion+=.421*exp(-abs(6.97-pos.y)*2.4);',
      '}',
      'outgoingLight*=1.-min(.736,softOcclusion);',
      'if(deckLocal.y>9.43){',
      ' float along=deckLocal.y-14.64;float stripe=abs(fract(along/.27+.5)-.5);float h=exp(-10.*stripe)*(1.-smoothstep(.035,.36,fwidth(along/.27)));',
      ' float lit=smoothstep(1.48,1.865,abs(deckLocal.x))*(1.-smoothstep(3.29,3.49,abs(deckLocal.x)));',
      ' lit*=smoothstep(.192,.287,along)*(1.-smoothstep(2.718,2.87,along));',
      ' float rim=smoothstep(17.39,17.48,deckLocal.y)*exp(-max(0.,deckLocal.y-17.49)*7.);',
      ' outgoingLight+=vec3(1.,.395,.083)*(.283+.709*twilight)*(lit*(h*.46+.085)+rim*.782);',
      '}',
      '#include <opaque_fragment>'].join('\n'))
    };
    mat.customProgramCacheKey=()=>'nautical-teak'
   }
   if(volume&&!mat.transparent&&mat.isMeshStandardMaterial&&
     /Polar|PearlHull|MarineTeak|Chalk|Quilt|Sheets|Leather|Biscuit|Plaid|Indigo|Wool|Weave|SilkOak|Calacatta|BathStone|DarkOak|WalnutSilk|Parquet|Linen|Oak|Stucco|Enamel|Parchment/.test(name))groundMaterial(mat);
   const mesh=new T.Mesh(geo,mat);mesh.receiveShadow=!mat.transparent;mesh.castShadow=!mat.transparent;model.add(mesh);
  }
 }
 const ambient=new T.HemisphereLight(0xd6ecff,0xffdfbe,1.56),sun=new T.DirectionalLight(0xffedd4,2.46);
 sun.castShadow=true;sun.shadow.mapSize.setScalar(low?1024:2048);
 Object.assign(sun.shadow.camera,{left:-22,right:22,top:22,bottom:-22,near:4,far:105});
 sun.shadow.camera.updateProjectionMatrix();sun.shadow.bias=-.000099;sun.shadow.normalBias=.009;
 scene.add(ambient,sun,sun.target);
 [...boardLamp,V(-1.55,-2.23,2.05),V(.34,-4.11,4.59),V(.96,7.29,7.41),V(-.48,10.41,4.66)].forEach((p,i)=>{
  const l=new T.PointLight([1,4,5].includes(i)?0xfff1d8:0xffcf98,[3.9,3.6,4.25,3.76,4.03,2.84,2.18,3.48,4.6][i],5.65,2);
  l.position.copy(p);model.add(l)
 });
 // Soft contact shading underneath the beds, tables, dining seats and helm chairs.
 const contact=document.createElement('canvas');contact.width=contact.height=96;
 const brush=contact.getContext('2d'),fade=brush.createRadialGradient(48,48,3,48,48,48);
 fade.addColorStop(0,'rgba(31,16,7,.72)');fade.addColorStop(.63,'rgba(31,16,7,.33)');fade.addColorStop(1,'rgba(31,16,7,0)');
 brush.fillStyle=fade;brush.fillRect(0,0,96,96);
 const ao=new T.MeshBasicMaterial({map:new T.CanvasTexture(contact),transparent:true,depthWrite:false,toneMapped:false});
 const room=D.rooms.Yacht;
 for(const [deck,x,y,w,d] of [[0,1.38,10.531,3.21,2.11],[0,-1.38,10.531,3.21,2.11],[0,1.331,11.524,2.19,1.41],[0,-1.331,11.524,2.19,1.41],[2,1.61,2.1,2.41,5.12],[2,.49,6.58,3.97,1.56],[0,1.22,8.9,3.8,1.45],[0,-1.79,3.51,1.84,4.91],[0,1.87,3.52,1.67,4.45],[0,-1,3.3,1.92,2.83],[0,-.49,-.91,1.42,3.3],[1,0,-7.14,3.2,3.7],[1,-1.29,5.76,2.17,3.22],[1,1.29,5.76,2.17,3.22],[2,.87,-2.27,1.38,1.5],[2,-.87,-2.27,1.38,1.5],[2,-1.24,1.69,2.3,4.21]]){
  const m=new T.Mesh(new T.PlaneGeometry(w,d),ao);m.position.set(x,y,room.levels[deck]+.032);model.add(m);
 }
 const sea=window.AquaFinSea(T,scene,renderer,boat,maps,low,geometry,look);
 const {stops,route,length,update:updateCoast}=window.AquaFinCoast(T,scene,geometry,look,sea,low);
 // A live plotter, speed log and compass sit over the six original displays.
 const panel=document.createElement('canvas');panel.width=1152;panel.height=224;
 const gauge=panel.getContext('2d'),dashboard=new T.CanvasTexture(panel);
 dashboard.colorSpace=T.SRGBColorSpace;dashboard.anisotropy=4;
 const instrument=new T.MeshBasicMaterial({map:dashboard,toneMapped:false});
 for(const [x,y,z] of [[-.964,-5.302,2.65],[0,-3.716,5.27]]){
  for(let i=0;i<3;i++){
   const face=new T.PlaneGeometry(.507,.32),uv=face.attributes.uv;
   for(let j=0;j<uv.count;j++)uv.setX(j,(2-i+uv.getX(j))/3);
   const screen=new T.Mesh(face,instrument);
   screen.rotation.set(pi/2,pi,0);screen.position.set(x+.608*(i-1),y+.151,z+1.237);model.add(screen);
  }
 }
 const plotPoints=Array.from({length:101},(_,i)=>route.getPointAt(i/100));
 function plot(){
  const ctx=gauge;
  ctx.fillStyle='#061722';ctx.fillRect(0,0,panel.width,224);
  ctx.strokeStyle='#153648';ctx.lineWidth=1;
  for(let j=0;j<224;j+=32){ctx.beginPath();ctx.moveTo(0,j);ctx.lineTo(1152,j);ctx.stroke()}
  for(let j=0;j<1152;j+=32){ctx.beginPath();ctx.moveTo(j,0);ctx.lineTo(j,224);ctx.stroke()}
  const label=(t,x,y,size=20,color='#a8e7ea')=>{ctx.fillStyle=color;ctx.font='600 '+size+'px Segoe UI, sans-serif';ctx.fillText(t,x,y)};
  const dial=(x,value,t,cap)=>{
   ctx.lineWidth=9;
   for(const [pct,c] of [[1,'#295266'],[value,'#51ebcc']]){
    ctx.strokeStyle=c;ctx.beginPath();ctx.arc(x,132,97,pi*.846,pi*(.846+1.31*pct));ctx.stroke()
   }
   label(t,x,154,46,'#fff');label(cap,x,199);
  };
  ctx.textAlign='center';dial(192,speed/18,(speed*1.94384).toFixed(1),'KNOTS');
  const compass=(360-boat.rotation.y*180/pi)%360;
  dial(960,compass/360,Math.round(compass)+'°','HEADING');
  label('DUBAI  /  COAST',576,33,20,'#fff');
  ctx.lineWidth=4;ctx.strokeStyle='#69d8d4';ctx.beginPath();
  for(const p of plotPoints)ctx.lineTo(411+p.x*.075,131+p.z*.171);ctx.stroke();
  for(const [j,e] of stops.entries()){
   const p=route.getPointAt(e.u);ctx.fillStyle=j<=stopId?'#7dffcc':'#80aabe';ctx.beginPath();ctx.arc(411+p.x*.075,131+p.z*.171,5,0,TAU);ctx.fill()
  }
  ctx.fillStyle='#fac859';ctx.beginPath();ctx.arc(411+boat.position.x*.075,131+boat.position.z*.171,9,0,TAU);ctx.fill();
  label(stops[stopId].name,576,205,21,'#fdd699');
  dashboard.needsUpdate=true;
 }

 const locationMenu=$('svDeck'),stopMenu=$('svStop'),chapterBar=$('svTime');
 // [name, floor, walking x and y, yaw and pitch, cushion x,y,yaw,eye height].
 // Deck coordinates match the design file, where the bow is at negative Y.
 const places=[
  ['Bow sun deck',0,2.35,-6.55,-.441,-.115,[.99,-7.39,-.19,1.24]],
  ['Stern terrace',0,-.78,9.24,-.29,-.174,[1.14,8.91,-1.16,1.19]],
  ['Panoramic saloon',0,.21,5.88,.138,-.154,[1.92,3.48,-1.59,1.16]],
  ['Marble galley',0,.63,1.18,-.65,-.234],
  ['Wheelhouse',0,.49,-2.5,-.51,-.117,[-1.115,-4.082,0,1.42]],
  ['Owner’s cabin',1,.343,-5.228,-.397,-.341,[.58,-7.67,pi,1.38]],
  ['Marble en suite',1,-1.47,-1.37,-.332,-.303],
  ['Twin cabin',1,.035,1.42,pi,-.188,[-1.29,5.89,.26,1.38]],
  ['Flybridge lounge',2,-.26,5.19,.025,-.19,[-1.79,1.79,1.56,1.2]],
  ['Upper helm',2,.02,-1.57,0,-.152,[.88,-2.27,-.13,1.49]],
  ['Stern wake',0,-1.92,18.147,pi,-.184],
  ['Yacht exterior',3,0,0,-1.05,-.195],
  ['Stern pool',0,2.53,13.69,-2.05,-.42,[3.48,12.14,2.903,1.16]],
  ['Swim platform',0,-2.299,18.662,.555,.058],
  ['Sky bar',2,-.544,4.951,.725,-.262,[1.265,2.049,1.55,1.404]],
  ['Spa bar',2,-.872,4.228,2.639,-.213,[.565,6.222,3.13,1.415]],
  ['Stern panorama',3,0,0,-.351,-.159],
  ['Marine life',3,0,0,-1.206,-.116],
  ['Pool lounge',0,-2.607,12.173,1.012,-.309,[1.088,10.58,3.167,1.184]]
 ];
 const groupNames=['Main deck','Below deck','Upper deck','Outside'];
 const menuGroups=groupNames.map(n=>{const o=document.createElement('optgroup');o.label=n;locationMenu.append(o);return o});
 places.forEach(([n,d],i)=>menuGroups[d].append(new Option(n,String(i))));
 stops.forEach(({name,u},i)=>{
  stopMenu.add(new Option(name,String(i)));
  const tick=document.createElement('i');tick.style.left=u*100+'%';$('svTicks').append(tick)
 });
 const icons={
  sound:'<path d="M3 9h4l5-4v14l-5-4H3zM16 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14"/>',
  muted:'<path d="M3 9h4l5-4v14l-5-4H3zM16 10l5 5m0-5-5 5"/>',
  vr:'<path d="M3 6h18l1 11h-6l-3-3h-2l-3 3H2z"/><circle cx="7" cy="11" r="1.3"/><circle cx="17" cy="11" r="1.3"/>',
  sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',
  sea:'<path d="M2 7q3-3 6 0t6 0 7 0M2 12q3-3 6 0t6 0 7 0M2 17q3-3 6 0t6 0 7 0"/>',
  seat:'<path d="M4 11V7q0-3 3-3h10q3 0 3 3v4M4 18H2v-6a2 2 0 0 1 4 0v2h12v-2a2 2 0 0 1 4 0v6H4zm1 0v2m14-2v2"/>',
  walk:'<circle cx="14" cy="4" r="2"/><path d="M7 21l4-6 2-7-5 2-2 4m7-6 3 4 3 1m-8 2 5 2 1 4"/>',
  pause:'<path d="M9 5v14m6-14v14" stroke-width="3"/>',
  play:'<path d="M6 4v16l13-8z" fill="currentColor"/>',
  focus:'<circle cx="12" cy="12" r="7"/><path d="M12 1v5m0 12v5M1 12h5m12 0h5"/><circle cx="12" cy="12" r="1"/>',
  hide:'<path d="M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5"/><circle cx="12" cy="12" r="3"/>'
 };
 const icon=id=>'<svg viewBox="0 0 24 24" aria-hidden="true">'+icons[id]+'</svg>';
 $('svXR').innerHTML=icon('vr')+'<span>VR</span>';$('svSun').innerHTML=icon('sun');
 $('svFocus').innerHTML=icon('focus')+'<span>Look ashore</span>';$('svClean').innerHTML=icon('hide');
 $('svSound').innerHTML=icon('muted');
 const toggle=(el,v)=>$(el).setAttribute('aria-pressed',String(v));
 let noteTimer;
 function note(text,duration=3200){
  clearTimeout(noteTimer);$('svInfo').textContent=text;$('svInfo').hidden=false;
  noteTimer=setTimeout(()=>$('svInfo').hidden=true,duration)
 }
 const state={x:0,y:0,deck:0,place:0,yaw:0,pitch:0,seat:false,eye:1.67,vx:0,vy:0};
 let time=0,distance=0,speed=5,cruising=true,weather=reduced?0:1,swell=.3,targetGold=1,gold=1,stopId=0,shore=false;
 let guided=false,shot=0,elapsed=0,keys=new Set(),drag=null,pad=null,joyX=0,joyY=0,last=0,active=false,frame=0;
 let saved,originHash,xrSession=null,xrOffset=null,controllerWalk=0,controllerSide=0,vrYaw=0;
 let dimTimer,underCover=false,zoom=28,sway=0,firstPaint=true,ambientAudio=null;
 // The yacht meshes and this camera share the local Z-up USD frame.
 // A separate camera keeps the current seat, ride and orbit intact on close.
 const sectionCam=new T.PerspectiveCamera(45,1,.04,6100);
 const deckPanel=$('seaPlan');
 const deckUI=AquaFinPlans.controls(deckPanel,showDeck,leaveDeck);
 let deckPlan=null;
 const placeByDeck={lower:[5,6,7],main:[0,4,3,2,1,12],bridge:[9,8,14,15]};
 const back=deckPanel.querySelector('.cutBack');
 back.lastChild.textContent='Close plan';back.title='Return to the cruise (Esc)';
 function frameDeck(){
  if(!deckPlan)return;
  const w=dlg.clientWidth,h=dlg.clientHeight;
  if(!w||!h)return;
  sectionCam.aspect=w/h;
  const anchor=V(0,0,room.levels[deckPlan.mode-11]);
  AquaFinPlans.view(sectionCam,deckPlan,anchor,0,w,h,deckUI.arrange(w,h));
 }
 function showDeck(key){
  if(xrSession)return;
  if(!deckPlan){
   finishMove();stopWalking();hideHelp();
   model.add(sectionCam);dlg.classList.add('inPlan');
  }
  deckPlan=AquaFinPlans.layout(key||['main','lower','bridge'][state.deck]||'main',true);
  deckUI.show(deckPlan);frameDeck();
  deckPanel.querySelector('button[aria-pressed=true]').focus({preventScroll:true});
 }
 function leaveDeck(pin){
  if(!deckPlan)return;
  const slot=pin?placeByDeck[deckPlan.key][deckPlan.pins.indexOf(pin)]:null;
  deckPlan=null;deckUI.close();model.remove(sectionCam);dlg.classList.remove('inPlan');
  if(slot!==null){endRide();endGuide();place(slot)}
  firstPaint=true;focusArea();
 }
 $('svCut').onclick=()=>showDeck();
 function free(d,x,y){
  const deck=room.decks[d], [l,r,b,t]=deck.bounds;
  return x>=l&&x<=r&&y>=b&&y<=t&&!deck.blocks.some(([x0,x1,y0,y1])=>x>x0&&x<x1&&y>y0&&y<y1)
 }
 function floorAt(d,x,y){
  let z=room.levels[d]||0;
  if(d===0&&y< -6)z+=.46*((-y-6)/6.89)**2;
  if(!d&&y>14.64)z-=1.81*clamp((y-14.64)/2.7,0,1);
  if(!d)for(const [lo,hi,entry,end,dest] of room.stairs)
   if(x>=lo&&x<=hi&&y<entry&&y>end-.065)z+=(room.levels[dest]-z)*clamp((entry-y)/(entry-end),0,1);
  return z
 }
 function standingRoom(){
  const {x,y,deck}=state;
  if(deck===1)return y< -4.21?5:x<-.98&&y<.4?6:y>.74?7:state.place===6?6:5;
  if(deck===2){
   if(y>5.23||(y>4.07&&state.place===15))return 15;
   if(y< -1.5)return 9;
   return (x>.07&&y>-.18)||(y>3.98&&state.place===14)?14:8;
  }
  if(deck===3)return state.place;
  if(y>17.37)return state.place===10?10:13;
  if(y>12.275)return 12;
  if(y>9.925)return 18;
  if(y< -6.15)return 0;
  if(y>6.23)return 1;
  if(y< -2.85)return 4;
  return y<1.3?3:2;
 }
 function uiPlace(i){
  state.place=i;locationMenu.value=String(i);
  const exterior=places[i][1]===3;
  $('svSeat').hidden=exterior;
  $('svSeat').innerHTML=icon(state.seat?'walk':'seat')+(state.seat?'Stand':'Sit');
  $('svSeat').title=state.seat?'Stand up':places[i][6]?'Sit down here':'Walk to the nearest seat';
  toggle('svSeat',state.seat);
  for(const mat of marineGlass){
   mat.opacity=exterior?.682:.094;mat.color.set(exterior?0x234052:0x8fabbb);mat.envMapIntensity=exterior?.28:.37
  }
 }
 // Resolve the earlier action before accepting a second selection during a fade.
 // The destination and the coastal stop can change independently in the same frame.
 let pendingMove=null;
 function finishMove(){
  if(!pendingMove)return;
  clearTimeout(dimTimer);
  const fn=pendingMove;pendingMove=null;
  try{fn()}finally{underCover=false;$('seaShade').style.opacity='0'}
 }
 function cover(fn){
  finishMove();
  if(xrSession||reduced||firstPaint){fn();return}
  $('seaShade').style.opacity='1';underCover=true;pendingMove=fn;
  dimTimer=setTimeout(finishMove,192)
 }
 function place(i,sit=false){
  const [,deck,x,y,q,p,chair]=places[i];
  const [u,v,angle]=sit&&chair?chair:[x,y,q];
  Object.assign(state,{x:u,y:v,yaw:angle,pitch:sit?-.092:p,deck,seat:!!(sit&&chair),vx:0,vy:0,eye:sit&&chair?chair[3]:1.67});
  uiPlace(i);shore=false;toggle('svFocus',false);xrOffset=null;firstPaint=true;zoom=i===16?36.5:38.2;
 }
 function seat(){
  endGuide();finishMove();
  let i=state.place;
  if(state.deck===3)return;
  if(!places[i][6])i=i===3?2:i===6?5:i===10||i===13?12:1;
  const seated=!state.seat;
  cover(()=>{place(i,seated);note((seated?'Seated · ':'Standing · ')+places[i][0],1950)})
 }
 function stopWalking(){keys.clear();pad=null;joyX=joyY=0;drag=null;$('svStick').style.transform='';state.vx=state.vy=0}
 function move(dx,dy){
  if(state.deck===3||state.seat)return;
  const steps=Math.max(1,Math.ceil(Math.hypot(dx,dy)/.043));
  for(let j=0;j<steps;j++){
   const {deck,x,y}=state,u=x+dx/steps,v=y+dy/steps;
   const stair=deck===0&&room.stairs.find(([a,b,top,base])=>x>a&&x<b&&y<top-.04&&y>base+.01);
   if((!stair||u>=stair[0]&&u<=stair[1])&&free(deck,u,y))state.x=u;
   let level=deck;
   for(const [l,h,entry,end,d] of room.stairs){
    if(state.x<l||state.x>h)continue;
    if(deck===0&&v<=end&&y>end)level=d;
    if(deck===d&&v>end&&y<=end)level=0;
   }
   if(free(level,state.x,v)){state.y=v;state.deck=level}
  }
  const id=standingRoom();if(id!==state.place)uiPlace(id);
 }
 function locomotion(dt){
  const held=(...codes)=>codes.some(c=>keys.has(c))?1:0;
  const rotation=held('KeyQ')-held('KeyE');
  if(rotation){shore=false;toggle('svFocus',false);state.yaw+=rotation*1.26*dt}
  let fwd=held('KeyW','ArrowUp')-held('KeyS','ArrowDown')-joyY+controllerWalk;
  let side=held('KeyD','ArrowRight')-held('KeyA','ArrowLeft')+joyX+controllerSide;
  if(state.deck===3){if(side&&shore)faceShore(false);zoom=clamp(zoom-dt*6*fwd,21,66);state.yaw-=side*.7*dt;return}
  if(state.seat){if((fwd||side)&&!underCover)seat();return}
  const v=(held('ShiftLeft','ShiftRight')?2.36:1.48)/Math.max(1,Math.hypot(fwd,side));
  const angle=state.yaw+vrYaw,s=Math.sin(angle),c=Math.cos(angle);
  state.vx=decay(state.vx,(s*fwd-c*side)*v,dt,14);
  state.vy=decay(state.vy,(-c*fwd-s*side)*v,dt,14);
  if(Math.abs(state.vx)+Math.abs(state.vy)>.001)move(dt*state.vx,dt*state.vy);
 }
 // Distance-locked photography. Seeking the route or changing speed never
 // leaves a camera behind on a timer. Each record gives roof height, stand-off,
 // camera height and the start and end angles of a tracking arc.
 const shots=[
  [235,37,14,-.37,.17], [196,50,16,-.31,.24], [115,67,51,-.29,.16],
  [118,75,32,-.23,.24], [30,44,7,-.36,.3], [227,54,13,-.22,.19],
  [78,39,12,-.34,.24], [519,55,20,-.23,.19], [93,43,12,-.24,.24],
  [112,47,16,-.21,.24], [57,45,12,-.35,.29]
 ];
 const rideButton=$('svRide');
 const flightFrame=new T.Quaternion(),ridePos=V();
 let riding=false,preferences=null,rideLight=true;
 const ease=t=>{t=clamp(t,0,1);return t*t*(3-2*t)};
 function labelRide(){
  toggle('svRide',riding);
  rideButton.querySelector('span').textContent=riding?'End ride':'Dubai ride';
  rideButton.title=riding?'Return to free camera':'Start the Dubai sightseeing ride';
 }
 function endRide(){
  if(!riding)return;
  riding=false;
  weather=preferences.weather;targetGold=preferences.gold;$('svSpeed').value=preferences.speed;
  lightButton();toggle('svSun',!!targetGold);labelRide();
  // Start the free orbit on the same side of the ship as the tracking shot.
  const localPos=rig.position;
  state.yaw=Math.atan2(localPos.x,localPos.z-6.64);
  state.pitch=-clamp(Math.atan2(localPos.y-4.27,Math.hypot(localPos.x,localPos.z-6.64)),.085,1.25);
  zoom=clamp(Math.hypot(localPos.x,localPos.y-4.27,localPos.z-6.64),24,66);
  clearTimeout(noteTimer);$('svInfo').hidden=true;
  firstPaint=true
 }
 function boardRide(){
  if(xrSession)return;
  finishMove();
  if(riding){endRide();return}
  endGuide();stopWalking();
  preferences={weather,gold:targetGold,speed:$('svSpeed').value};
  cover(()=>{
   place(16);riding=true;rideLight=true;distance=0;speed=5;cruising=true;
   weather=reduced?0:2;$('svSpeed').value='18';targetGold=0;gold=.13;
   lightButton();labelRide();toggle('svSun',false);runButton();updateHud(true);
   note('Dubai Marina  ·  1 / '+stops.length+'  ·  Space to pause, drag to take over',3800)
  });
 }
 function legAt(d){
  let i=0;
  while(i+1<stops.length&&d>=stops[i+1].u*length)i++;
  return i
 }
 function chapterTime(i,d){
  return clamp((d/length-stops[i].u)/((stops[i+1]?.u??1)-stops[i].u),0,1)
 }
 function ridePace(){
  const i=legAt(distance),t=chapterTime(i,distance);
  const drift=Math.sin(pi*t)**2;
  return 1-drift*[.2,.23,.04,.36,0,.32,.09,.17,.24,.21,.32][i]
 }
 // Compute a pitch and lens from the angular extent of the roofline and
 // the waterline. Keep the horizon level independently of roll and pitch.
 function trackingShot(i,at){
  const [roof,stand,elevation,from,to]=shots[i],mark=stops[i].landmark;
  const t=ease(chapterTime(i,distance)),arc=reduced?0:Math.sin(pi*t);
  const dx=mark.x-at.x,dz=mark.z-at.z,shoreRange=Math.hypot(dx,dz);
  const portrait=clamp(1/cam.aspect-1,0,1.6);
  let height=elevation+(i===2?34:i===3?12:5)*arc;
  let radius=stand*(1+.41*portrait)-arc*4;
  let off=smooth(from,to,t);
  // Stay in the marina channel on departure. Peel away into a wide
  // aerial over the Palm, descend toward the wakes at sea and sail home.
  if(i===0){
   const bank=ease((at.x-73)/133);
   off=smooth(.641,.071,bank)/(1+.54*portrait);height=8.9+6.5*bank+6*portrait;radius=34+11*bank+15*portrait;
  }
  if(i===2){height+=36*arc;radius+=31*arc}
  if(i===10){height+=37*ease((t-.44)/.56);radius+=36*ease((t-.44)/.56)}
  const az=Math.atan2(dx,dz)+off;
  const bearing=Math.atan2(dx+Math.sin(az)*radius,dz+Math.cos(az)*radius);
  const yaw=az+.61*delta(az,bearing);
  const top=Math.atan2(roof-height,shoreRange+radius*Math.cos(off));
  const deck=Math.atan2(14.2-height,radius);
  const upper=Math.max(top,deck);
  const lower=-Math.atan2(height+1.56,radius-14.5);
  const pitch=(upper+lower)*.5+(i===0?.044:-.011);
  const minWidth=i===3?Math.atan(210/(shoreRange+radius))+.053:.0;
  const halfX=Math.max(minWidth,Math.atan2(22.3,radius)+Math.abs(delta(az,yaw)));
  const fov=clamp(Math.max((upper-lower)*(i===0?1.332:1.29),2*Math.atan(Math.tan(halfX)/cam.aspect))*180/pi,40,i===0?101:98);
  return {az,radius,height,yaw,pitch,fov}
 }
 function rideCamera(p,angle){
  const i=legAt(distance),u=chapterTime(i,distance);
  let aftCenter=3.79;
  let a=trackingShot(i,p);
  function morph(b,t){
   for(const k of ['az','yaw'])a[k]+=delta(a[k],b[k])*t;
   for(const k of ['radius','height','pitch','fov'])a[k]=smooth(a[k],b[k],t);
  }
  // Ease between sights across a short shared approach, including when
  // dragging the distance slider backwards across a chapter marker.
  const lead=Math.min(76,((stops[i+1]?.u??1)-stops[i].u)*length*.31);
  const before=distance-stops[i].u*length,after=(stops[i+1]?.u??1)*length-distance;
  if(i+1<stops.length&&after<lead)morph(trackingShot(i+1,p),.5*ease(1-after/lead));
  if(i&&before<Math.min(76,(stops[i].u-stops[i-1].u)*length*.31)){
   const overlap=Math.min(76,(stops[i].u-stops[i-1].u)*length*.31);
   morph(trackingShot(i-1,p),.5*ease(1-before/overlap));
  }
  if(i===4&&!reduced){
   // A low pass beside the bow. Local -X is outboard, negative Z is forward.
   // Approach from the open sea so the lens never cuts through the hull.
   const pull=ease((u-.14)/.22)*(1-ease((u-.66)/.20));
   aftCenter*=1-pull;
   const az=angle+Math.atan2(15.5,8.6);
   morph({az,radius:17.72,height:2.19,yaw:angle+pi-1.206,pitch:-.126,fov:51},pull);
  }
  ridePos.set(-Math.sin(a.az)*a.radius,a.height-boat.position.y,-Math.cos(a.az)*a.radius);
  // The stern pool makes the hull longer aft than forward. Frame the
  // centre of the whole yacht when moving past a landmark.
  ridePos.x+=Math.sin(angle)*aftCenter;ridePos.z+=Math.cos(angle)*aftCenter;
  qCalm.copy(boat.quaternion).invert();
  rig.position.copy(ridePos).applyQuaternion(qCalm);
  flightFrame.setFromAxisAngle(upAxis,a.yaw+pi);
  rig.quaternion.copy(qCalm).multiply(flightFrame);rig.rotateX(a.pitch);
  cam.position.setScalar(0);cam.quaternion.identity();
  if(Math.abs(cam.fov-a.fov)>.002){cam.fov=a.fov;cam.updateProjectionMatrix()}
 }
 // A camera walk, not a recorded clip. The same vessel and route keep moving during each shot.
 const tour=[
  [16,7,-.084,-.151,-.55,-.211],[11,6,-1.86,-.198,-1.09,-.156],
  [13,5,.141,.05,.769,.138],[12,5,-2.29,-.329,-1.99,-.447],[18,6,1.327,-.417,.802,-.188],
  [1,5,.51,-.18,.12,-.1,-.79,9.35,-.56,6.52],
  [2,7,.0,-.135,-1.06,-.25,.11,5.97,.49,2.35],[3,5,-.57,-.24,-.91,-.349,.6,1.22,.59,-.18],
  [4,5,-.35,-.11,-.58,-.21,.56,-1.62,.48,-3.24],
  [5,6,-.06,-.23,.16,-.375,.3,-4.39,.04,-5.57],[6,4,-.121,-.23,-.537,-.348],
  [7,6,pi,-.146,pi-.18,-.27,.04,.99,.04,3.63],
  [8,6,.05,-.204,-.12,-.129,-.32,5.06,.066,.11],[9,5,.1,-.25,-.28,-.09],
  [14,5,.735,-.23,.33,-.33],[15,5,2.331,-.259,2.901,-.177],[17,8,-1.26,-.11,-1.09,-.14],
  [10,4,pi+.43,-.2,pi-.22,-.157],[0,7,-.47,-.17,-.27,-.07,2.35,-6.53,2.33,-8.69]
 ];
 function guideLabel(){
  $('svGuided').innerHTML=icon(guided?'pause':'play')+'<span>'+(guided?'End tour':'Guided tour')+'</span>';
  toggle('svGuided',guided);$('svGuided').setAttribute('aria-label',guided?'End tour':'Guided tour');
 }
 function endGuide(){if(guided){guided=false;guideLabel()}}
 function beginShot(){
  if(!guided)return;
  if(shot>=tour.length){
   endGuide();place(0,true);note('Bow sun deck · Drag to look around, or stand to explore.');return
  }
  const [i]=tour[shot];place(i);elapsed=0;
  note((shot+1)+' / '+tour.length+'   ·   '+places[i][0],2300)
 }
 function guideFrame(dt){
  if(underCover)return;
  const [,duration,q,p,q1,p1,x,y,x1,y1]=tour[shot];
  elapsed+=dt;let t=clamp(elapsed/duration,0,1);t=t*t*(3-2*t);
  state.yaw=smooth(q,q1,t);state.pitch=smooth(p,p1,t);
  if(x!=null){state.x=smooth(x,x1,t);state.y=smooth(y,y1,t)}
  if(elapsed>=duration)cover(()=>{shot++;beginShot()})
 }
 function onGuide(){
  finishMove();endRide();
  if(guided){endGuide();return}
  shot=0;guided=true;guideLabel();cover(beginShot)
 }

 function lightButton(){
  $('svWeather').innerHTML=icon('sea')+'<span>'+['Calm','Swell','Adventure'][weather]+'</span>';
  $('svWeather').title='Sea state: '+['Calm','Swell','Adventure'][weather]+' · click to change';
 }
 function runButton(){
  $('svRun').innerHTML=icon(cruising?'pause':'play');
  $('svRun').title=distance>=length?'Sail again':cruising?'Pause sailing':'Resume sailing';
  $('svRun').setAttribute('aria-label',$('svRun').title);
 }
 function run(){
  finishMove();
  if(distance>=length){cover(()=>{distance=0;speed=3;cruising=true;runButton();place(riding?16:0);updateHud(true)});return}
  cruising=!cruising;if(!cruising)speed=0;runButton()
 }
 function stopAt(u,look=false){
  distance=u*length;firstPaint=true;
  if(look&&!riding){
   endGuide();if(state.deck===3||state.deck===2||state.place===0||state.place===1||state.place>=10)faceShore(true)
  }
  if(distance>=length){cruising=false;speed=0}
  updateHud(true);runButton()
 }
 function jump(idx){
  idx=(idx+stops.length)%stops.length;
  // A deliberate chapter jump opens on the sight, clear of the moving transition.
  const start=stops[idx].u,span=(stops[idx+1]?.u??1)-start;
  const targetU=riding&&idx?start+span*[0,.41,.37,.43,.48,.52,.45,.53,.46,.42,.45][idx]:start;
  cover(()=>{stopAt(targetU,true);note(stops[idx].name+'  ·  '+(idx+1)+' of '+stops.length,1900)})
 }
 function faceShore(on){
  shore=on;toggle('svFocus',on);
  if(!on)return;
  if(state.place===17||state.deck===1){place(0);shore=true;toggle('svFocus',true)}
 }
 function updateHud(force){
  let id=0;
  for(let j=1;j<stops.length;j++){if(distance+.02>=stops[j].u*length)id=j}
  if(id!==stopId||force){
   stopId=id;stopMenu.value=String(id);
   if(xrSession)displayXR();
   [...$('svTicks').children].forEach((tick,j)=>tick.classList.toggle('passed',j<=id));
   if(!force&&!guided)note(stops[id].name+(riding?'  ·  '+(id+1)+' / '+stops.length:'')+(id===4?'  ·  Watch for dolphins beside the bow':''),3100);
  }
  const u=distance/length;
  chapterBar.value=Math.round(u*10000);chapterBar.setAttribute('aria-valuetext',stops[id].name+' · '+Math.round(100*u)+'%');
  $('svTicks').style.setProperty('--pct',100*u+'%');
  $('svKts').textContent=(speed*1.94384).toFixed(1)+' kn';
 }
 // Original procedural wave wash, wind and low motor rumble. Never enable audio on load.
 function audioGraph(){
  const C=window.AudioContext||window.webkitAudioContext;
  if(!C)return null;
  const ctx=new C(),master=ctx.createGain(),wind=ctx.createGain(),motor=ctx.createGain(),filter=ctx.createBiquadFilter();
  master.gain.value=0;master.connect(ctx.destination);
  const len=ctx.sampleRate*6,buf=ctx.createBuffer(2,len,ctx.sampleRate);
  for(let ch=0;ch<2;ch++){let arr=buf.getChannelData(ch);for(let j=0;j<len;j++)arr[j]=Math.random()*2-1}
  const src=ctx.createBufferSource();src.buffer=buf;src.loop=true;
  filter.type='lowpass';filter.frequency.value=750;src.connect(filter).connect(wind).connect(master);src.start();
  const harmonics=[1,1.023,2,3.01].map((ratio,index)=>{
   const s=ctx.createOscillator(),g=ctx.createGain();g.gain.value=[.38,.25,.21,.09][index];s.frequency.value=39*ratio;s.connect(g).connect(motor);s.start();return [s,ratio]
  });
  motor.connect(master);
  return {ctx,enabled:false,update(){
   if(!this.enabled)return;
   const now=ctx.currentTime,k=speed/18,inside=state.deck===1||state.deck===0&&Math.abs(state.y)<6;
   master.gain.setTargetAtTime(inside?.19:.41,now,.219);
   wind.gain.setTargetAtTime((.19+k*.27+swell*.09)*(.81+.15*Math.cos(time*1.19)+.10*Math.sin(time*.73)),now,.14);
   filter.frequency.setTargetAtTime((inside?405:1420)*(1+k*.61+.16*Math.sin(time*1.72)),now,.13);
   motor.gain.setTargetAtTime(.026+.079*k,now,.19);
   for(const [s,ratio] of harmonics)s.frequency.setTargetAtTime((36+28*k+Math.sin(time*.91)*.71)*ratio,now,.28)
  }}
 }
 let wantsSound=true;
 function speaker(){
  const on=!!ambientAudio?.enabled&&ambientAudio.ctx.state==='running';
  toggle('svSound',on);$('svSound').innerHTML=icon(on?'sound':'muted');
  $('svSound').title=on?'Mute sound':'Turn on sea and engine sound';
 }
 function sound(enable,manual=false){
  if(manual)wantsSound=enable;
  if(!active)return;
  if(!enable||document.hidden){
   if(ambientAudio){
    ambientAudio.enabled=false;
    ambientAudio.ctx.suspend().catch(()=>{});
   }
   speaker();return;
  }
  try{
   if(!ambientAudio){
    ambientAudio=audioGraph();
    if(!ambientAudio)throw Error();
    ambientAudio.ctx.onstatechange=speaker;
   }
   const track=ambientAudio;
   track.enabled=true;track.update();
   track.ctx.resume().then(speaker).catch(()=>{
    if(track!==ambientAudio)return;
    track.enabled=false;speaker();
    if(manual)note('Tap the speaker to enable sound.');
   });
   speaker();
  }catch{if(manual)note('Audio is unavailable in this browser.')}
 }
 // A direct link can open before Chrome permits audio. Start on the first
 // gesture aboard, preserving the visitor's mute choice for the whole session.
 function unlock(e){
  if(!active||!wantsSound||e.target.closest?.('#svSound,#svBack'))return;
  if(ambientAudio?.ctx.state!=='running')sound(true);
 }
 for(const type of ['pointerdown','keydown','click'])dlg.addEventListener(type,unlock,true);
 document.addEventListener('visibilitychange',()=>{
  if(active&&ambientAudio)sound(wantsSound&&!document.hidden);
 });
 const target=V(),tangent=V(),local=V(),upAxis=V(0,1,0),qCalm=new T.Quaternion();
 const neutralFog=new T.Color(0x98bacc),pinkFog=new T.Color(0xddc5bc),paleSun=new T.Color(0xfff2de),amberSun=new T.Color(0xffbd8d);
 const highSky=new T.Color(0xdcf1ff),roseSky=new T.Color(0xe0c9ca);
 let lastReflect=-2,lastShadow=-2;
 const shadowFromBoat=new T.Matrix4(),boatFromWorld=new T.Matrix4();
 function sternFov(aspect){
  if(shore&&[0,5,7].includes(stopId)){
   const mark=stops[stopId].landmark,range=Math.hypot(mark.x-boat.position.x,mark.z-boat.position.z);
   const top=Math.atan2(shots[stopId][0]-9.,range+zoom);
   return clamp((top+.387)*71.3,49,94)
  }
  if(shore&&stopId===3)return Math.max(48,Math.min(90,Math.atan(.765/aspect)*360/pi));
  const height=state.place===16?43.5:46;
  return Math.min(92,Math.max(height,2*Math.atan((state.place===16?.51:.654)/Math.max(.38,aspect))*180/pi));
 }
 function positionBoat(dt){
  if(cruising&&!underCover){
   const limit=Math.min(1,.49+distance/170,.32+(length-distance)/134);
   speed=decay(speed,Number($('svSpeed').value)*limit*(riding?ridePace():1),dt,1.25);
   distance+=dt*speed;
   if(distance>=length){distance=length;speed=0;cruising=false;runButton();note('Dubai Creek · End of the cruise. Press play to sail again.',5800)}
  }
  const u=distance/length,p=route.getPointAt(u,target);
  route.getTangentAt(u,tangent);
  const angle=Math.atan2(-tangent.x,-tangent.z);
  if(riding&&rideLight){
   targetGold=ease((u-.49)/.446);
   const dusk=targetGold>.5;
   if(($('svSun').getAttribute('aria-pressed')==='true')!==dusk)toggle('svSun',dusk);
  }
  gold=decay(gold,targetGold,dt,1.54);clockTime.value=time;tint.value=gold;
  swell=decay(swell,[.015,.33,.97][weather],dt,1.76);
  const a=.397*p.x+.226*p.z-time*2.07,b=-.091*p.x+.28*p.z-time*1.73;
  const strength=(.466+1.31*swell)*(xrSession?.22:1);
  const roll=strength*(.012*Math.sin(time*1.35)+.011*Math.cos(b));
  const pitch=strength*(.006*Math.cos(a)+.012*Math.sin(time*.933));
  boat.position.set(p.x,strength*(.052*Math.sin(a)+.087*Math.sin(b)),p.z);
  boat.rotation.set(pitch,angle,roll,'YXZ');
  sea.update(time,gold,swell,clamp(speed/9,0,1),angle,distance,state.place===17||((stopId===4||weather===2)&&cruising));
  updateCoast(time);
  scene.fog.color.copy(neutralFog).lerp(pinkFog,gold);
  sun.color.copy(paleSun).lerp(amberSun,gold);
  ambient.color.copy(highSky).lerp(roseSky,gold);
  const inside=state.deck===1||(state.deck===0&&Math.abs(state.x)<2.61&&Math.abs(state.y)<6.15);
  ambient.intensity=decay(ambient.intensity,(inside?.88:1.52)-.33*gold,dt,5);
  sun.intensity=2.43-.99*gold;
  sun.target.position.copy(p);sun.position.copy(p).addScaledVector(sea.sun,59);
  if(shore&&!guided){
   const mark=stops[stopId].landmark;local.copy(mark).sub(boat.position);
   const q=Math.atan2(-local.x,-local.z)-angle;
   const h=Math.atan2(local.y-(room.levels[state.deck]||0)-state.eye,Math.hypot(local.x,local.z));
   state.yaw+=delta(state.yaw,q)*(1-Math.exp(-3.65*dt));state.pitch=decay(state.pitch,state.deck===3?-.093:h*.73-.046,dt,4.12);
  }
  const near=(state.deck===3&&!xrSession) ? (riding?.65:.38) : .045;
  if(cam.near!==near){cam.near=near;cam.updateProjectionMatrix()}
  if(riding)rideCamera(p,angle);
  else if(state.deck===3){
   const h=state.place===17?-state.pitch:Math.max(.065,-state.pitch);
   const stern=state.place===16;
   rig.position.set(Math.sin(state.yaw)*Math.cos(h)*zoom,(stern?4.27:4.9)+Math.sin(h)*zoom,(stern?6.64:2.81)+Math.cos(state.yaw)*Math.cos(h)*zoom);
   if(state.place===17){
    const pull=(zoom-38.2)*.178;
    rig.position.set(-15.094-pull,1.794+pull*.113,-8.301+.146*pull);
   }
   const postcard=shore&&stopId===3;
   if(postcard){
    const reach=zoom*1.926;
    rig.position.set(Math.sin(state.yaw)*reach,reach*.332,Math.cos(state.yaw)*reach);
    // Stabilise the horizon while framing the full beachfront from above the stern.
    qCalm.setFromAxisAngle(upAxis,angle+state.yaw);
    rig.quaternion.copy(boat.quaternion).invert().multiply(qCalm);
    rig.rotateX(-.061);
   }else if(shore&&[0,5,7].includes(stopId)){
    const mark=stops[stopId].landmark,range=Math.hypot(mark.x-boat.position.x,mark.z-boat.position.z);
    const roof=Math.atan2(shots[stopId][0]-9.,range+zoom);
    qCalm.setFromAxisAngle(upAxis,angle+state.yaw);
    rig.quaternion.copy(boat.quaternion).invert().multiply(qCalm);
    rig.rotateX((roof-.37)*.5);
   }else rig.rotation.set(-h,state.yaw,0,'YXZ');cam.position.setScalar(0);cam.quaternion.identity()
  }else{
   const eye=floorAt(state.deck,state.x,state.y)+state.eye;
   const walkSpeed=Math.min(1,Math.hypot(state.vx,state.vy));
   sway+=dt*7.4*walkSpeed;
   const headBob=reduced||xrSession?0:Math.sin(sway)*.019*walkSpeed;
   rig.position.set(-state.x,eye+headBob,state.y);
   rig.rotation.set(0,state.yaw,0,'YXZ');
   if(xrSession){
    // Keep horizon stable in the headset. The ship moves under the passenger.
    qCalm.setFromAxisAngle(V(0,1,0),angle+state.yaw);
    rig.quaternion.copy(boat.quaternion).invert().multiply(qCalm);
    if(xrOffset)rig.position.sub(local.copy(xrOffset).applyQuaternion(rig.quaternion));
   }else{
    cam.position.setScalar(0);cam.rotation.set(state.pitch,0,0,'YXZ')
   }
  }
  if(!xrSession&&!riding){
   const fov=state.place===13?78:state.deck===3?(state.place===17?45:sternFov(cam.aspect)):state.place===5||state.place===6||state.place===15?76:inside?69:62;
   const next=decay(cam.fov,Math.min(99,fov+Math.max(0,1.36-cam.aspect)*21),dt,4);
   if(Math.abs(cam.fov-next)>.002){cam.fov=next;cam.updateProjectionMatrix()}
  }
 }
 function sampleCoast(canCapture){
  if(renderer.xr.isPresenting)return;
  const progress=clamp((time-blendStart)/.26,0,1);
  coastMix.value=progress*progress*(3-2*progress);
  if(progress>=1)coastPrior.value=coastCurrent.value;
  const gap=probeOrigin.distanceTo(boat.position);
  const jump=gap>90||firstPaint||lastProbe<0;
  if(jump||captureFace>=6&&progress>=1&&(gap>(low?35:13)||Math.abs(tint.value-probeGold)>.13||time-lastProbe>5)){
   captureFace=0;probeGold=tint.value;lastProbe=time;probeOrigin.copy(boat.position);probeOrigin.y=5.34;
  }
  if(captureFace===6||!canCapture)return;
  // Draw one face on a free frame. Never sample a half-updated skyline in
  // the upper deck glazing, even when a landmark jump spans several km.
  const prev=renderer.getRenderTarget(),shadow=renderer.shadowMap.needsUpdate;
  const reflect=sea.uniforms.useRef,used=reflect.value;
  try{
   boat.visible=false;
   reflect.value=0;renderer.shadowMap.needsUpdate=false;
   probeCam.position.copy(probeOrigin);
   const face=captureOrder[captureFace++];
   probeCam.up.set(0,face===2||face===3?0:-1,face===2?1:face===3?-1:0);
   probeCam.lookAt(probeTarget.fromArray(probeFaces[face]).add(probeOrigin));
   renderer.setRenderTarget(spareCube,face);renderer.render(scene,probeCam);
   if(captureFace===6){
    coastPrior.value=coastCube.texture;coastCurrent.value=spareCube.texture;
    [coastCube,spareCube]=[spareCube,coastCube];blendStart=time;coastMix.value=0;
   }
  }finally{
   boat.visible=true;
   renderer.setRenderTarget(prev);reflect.value=used;renderer.shadowMap.needsUpdate=shadow;
  }
 }
 // Keep presentation independent of simulated time. Use sustained frame
 // intervals to adjust only the pixel budget, never the scene or route.
 let tier=0,framesInWindow=0,secondsInWindow=0,slowWindows=0,fastWindows=0;
 function pace(dt){
  if(xrSession||firstPaint||underCover||frame<12||dt<=0)return;
  framesInWindow++;secondsInWindow+=Math.min(dt,.25);
  if(secondsInWindow<1.5)return;
  const fps=framesInWindow/secondsInWindow;
  slowWindows=fps<49?slowWindows+1:0;
  fastWindows=fps>57?fastWindows+1:0;
  framesInWindow=secondsInWindow=0;
  if((slowWindows>=2&&tier<2)||(fastWindows>=8&&tier>0)){
   tier+=slowWindows>=2?1:-1;slowWindows=fastWindows=0;
   fitPixels(dlg.clientWidth,dlg.clientHeight);
  }
 }
 function paint(ms,frameXR){
  if(!active)return;
  if(document.hidden&&!xrSession){last=0;return}
  const elapsed=last?(ms-last)/1000:1/60;last=ms;
  pace(elapsed);
  const dt=clamp(elapsed,0,.067);
  time+=dt;frame++;
  if(xrSession)vrInput(frameXR);
  if(!deckPlan){if(guided)guideFrame(dt);else if(!underCover&&!riding)locomotion(dt)}
  positionBoat(dt);
  if(frame%5===1||firstPaint){updateHud();ambientAudio?.update();if(firstPaint||state.deck===2||state.place===4||state.place===3)plot()}
  boat.updateMatrixWorld(true);
  // Only the yacht casts and receives this shadow. Keep the cached projection
  // in hull space so it follows travel, turns and swell between shadow passes.
  const refreshShadow=firstPaint||renderer.shadowMap.needsUpdate||renderer.shadowMap.autoUpdate||
   !sun.shadow.map||time-lastShadow>(xrSession?.21:low?.16:.075+.024*tier);
  if(refreshShadow){
   renderer.shadowMap.needsUpdate=true;lastShadow=time
  }else{
   sun.shadow.matrix.multiplyMatrices(shadowFromBoat,boatFromWorld.copy(boat.matrixWorld).invert());
  }
  const reflections=!deckPlan&&!xrSession&&state.deck!==1;
  const mirrorDue=reflections&&(firstPaint||!sea.uniforms.useRef.value||
   time-lastReflect>(low?.143:.065+.019*tier)&&(!refreshShadow||time-lastReflect>.19));
  if(!xrSession)sampleCoast(!mirrorDue&&(!refreshShadow||time-lastProbe>.4));
  if(mirrorDue){
   sea.mirror(cam,true);lastReflect=time
  }else if(!reflections)sea.uniforms.useRef.value=0;
  renderer.render(scene,deckPlan?sectionCam:cam);
  // Only the main pass refreshes the hull's shadow.
  if(refreshShadow)shadowFromBoat.multiplyMatrices(sun.shadow.matrix,boat.matrixWorld);
  firstPaint=false
 }
 function fitPixels(w,h){
  if(!w||!h)return;
  const budget=(low?[1450000,1130000,921600]:[2840000,2073600,1440000])[tier];
  const ideal=Math.min(Math.max(low?1:1.25,devicePixelRatio||1),1.75);
  // Back off supersampling even if this window already fits the cap.
  const ratio=Math.min(Math.max(1,ideal*(1-.1*tier)),Math.sqrt(budget/(w*h)));
  if(Math.abs(renderer.getPixelRatio()-ratio)>.0001)renderer.setPixelRatio(ratio);
 }
 function resize(){
  if(!active||xrSession||renderer.xr.isPresenting)return;
  const w=dlg.clientWidth,h=dlg.clientHeight;if(!w||!h)return;
  cam.aspect=w/h;cam.updateProjectionMatrix();
  fitPixels(w,h);
  renderer.setSize(w,h,false);frameDeck();firstPaint=true;
 }
 function focusArea(){area.focus({preventScroll:true})}
 function clean(on){dlg.classList.toggle('clean',on);$('svReveal').hidden=!on}
 function help(vr=false,problem=''){
  $('svHelpTitle').textContent=vr?'Immersive VR':'Signature Model Yacht';
  $('svHelpBody').innerHTML=vr?
   '<p>'+problem+'</p><p>Open this dashboard on <b>HTTPS or localhost</b> in a browser with an immersive WebXR headset connected. Select <b>VR</b> again to start.</p><p>Use your left stick to walk, right stick to snap turn. Right trigger changes room, left trigger changes coastal stop. Squeeze the right grip to sit or stand and the left to pause the yacht.</p><p>You can also explore with the mouse or touch controls in 360° here.</p>':
   '<p><b>Walk</b> with WASD, arrow keys or the touch stick. Drag anywhere to look around. Q and E turn. Select a room to move directly to it. Open <b>Cutaway</b> for all three decks. Pick a number to walk there or close the plan to resume your view.</p><p><b>Stairs</b> beside the galley descend to the cabins. Climb the stairs at the stern to reach the flybridge. Walk aft beside the sofas, then follow either side of the pool down to the swim platform. Use the side decks to reach the bow.</p><p><b>Sit</b> on a deck cushion or chair with F. Press F or walk to stand. Space pauses the yacht. Use the wave and sun buttons for rougher seas and sunset.</p><p><b>Dubai ride</b> tracks the yacht from Dubai Marina to the Creek. Use the route bar to seek, the arrows to skip stops and Space to pause. Drag or choose a room to take over.</p><p><b>Guided tour</b> explores the yacht. Drag to take over. Choose Marine life to follow the dolphins. Look ashore follows the current landmark. For the full Atlantis view, select Stern panorama and then Atlantis. H hides the controls. Esc returns to AquaFin.</p><p>This imagined cruise compresses the Dubai coastline for sightseeing. For headset controls, choose VR.</p>';
  docs.hidden=false;$('svDismiss').focus()
 }
 function hideHelp(){docs.hidden=true;focusArea()}
 $('svDismiss').onclick=hideHelp;
 $('svHelp').onclick=()=>docs.hidden?help():hideHelp();
 rideButton.onclick=()=>{boardRide();focusArea()};
 $('svGuided').onclick=()=>{onGuide();focusArea()};
 $('svRun').onclick=()=>{run();focusArea()};
 $('svSeat').onclick=()=>{seat();focusArea()};
 $('svWeather').onclick=()=>{weather=(weather+1)%3;lightButton();note(['Calm water','Rolling swell','Adventure · Stronger waves and dolphins'][weather]);focusArea()};
 $('svSun').onclick=()=>{rideLight=false;targetGold=targetGold>.5?0:1;toggle('svSun',!!targetGold);focusArea()};
 $('svSound').onclick=()=>{sound($('svSound').getAttribute('aria-pressed')!=='true',true);focusArea()};
 $('svFocus').onclick=()=>{finishMove();endRide();endGuide();faceShore(!shore);focusArea()};
 $('svPrev').onclick=()=>{jump(stopId-1);focusArea()};$('svNext').onclick=()=>{jump(stopId+1);focusArea()};
 locationMenu.onchange=()=>{const index=Number(locationMenu.value);finishMove();endRide();endGuide();cover(()=>place(index));focusArea()};
 stopMenu.onchange=()=>{jump(+stopMenu.value);focusArea()};
 chapterBar.oninput=()=>{endGuide();finishMove();stopAt(Number(chapterBar.value)/10000)};
 $('svSpeed').onchange=()=>{if(!cruising)run();focusArea()};
 $('svFull').onclick=async()=>{
  try{
   if(document.fullscreenElement)await document.exitFullscreen();
   else await document.documentElement.requestFullscreen();
  }catch{note('Full screen unavailable. Use your browser’s full screen control.')}
 };
 $('svClean').onclick=()=>clean(true);$('svReveal').onclick=()=>clean(false);
 window.addEventListener('blur',stopWalking);
 dlg.addEventListener('keydown',e=>{
  if(deckPlan)return;
  if(!active||e.ctrlKey||e.altKey||e.metaKey||e.code==='Escape')return;
  if(e.target.matches('select,input')&&['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Space'].includes(e.code))return;
  if(!docs.hidden)return;
  if(underCover)finishMove();
  if(e.target.matches('select,input')&&['KeyW','KeyA','KeyS','KeyD'].includes(e.code))focusArea();
  if(['KeyW','KeyA','KeyS','KeyD','KeyQ','KeyE','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','ShiftLeft','ShiftRight'].includes(e.code)){
   e.preventDefault();endRide();endGuide();keys.add(e.code)
  }
  if(!e.repeat){
   if(e.code==='KeyF'){seat();e.preventDefault()}
   if(e.code==='Space'&&!e.target.closest('button')){e.preventDefault();run()}
   if(e.code==='KeyH')clean(!dlg.classList.contains('clean'))
  }
 });
 window.addEventListener('keyup',e=>keys.delete(e.code));
 area.onpointerdown=e=>{
  if(!docs.hidden){hideHelp();return}
  if(drag)return;
  finishMove();
  endRide();endGuide();faceShore(false);focusArea();drag=[e.pointerId,e.clientX,e.clientY];area.setPointerCapture(e.pointerId)
 };
 area.onpointermove=e=>{
  if(drag?.[0]!==e.pointerId)return;
  const scale=e.pointerType==='touch'?.006:.0044;
  state.yaw-=(e.clientX-drag[1])*scale;
  state.pitch=clamp(state.pitch-(e.clientY-drag[2])*scale,-1.36,state.deck===3&&state.place!==17?-.065:1.31);
  drag[1]=e.clientX;drag[2]=e.clientY
 };
 area.onlostpointercapture=()=>drag=null;
 area.onwheel=e=>{if(state.deck===3){endRide();zoom=clamp(zoom+e.deltaY*.028,21,66);e.preventDefault()}};
 const touch=$('svPad');
 touch.onpointerdown=e=>{finishMove();endRide();endGuide();pad=e.pointerId;touch.setPointerCapture(pad);touch.onpointermove(e)};
 touch.onpointermove=e=>{
  if(pad!==e.pointerId)return;const p=touch.getBoundingClientRect();
  let x=e.clientX-p.left-p.width/2,y=e.clientY-p.top-p.height/2;const r=Math.max(28,Math.hypot(x,y));
  joyX=x/r;joyY=y/r;$('svStick').style.transform='translate('+joyX*27+'px,'+joyY*27+'px)'
 };
 touch.onlostpointercapture=()=>{joyX=joyY=0;pad=null;$('svStick').style.transform=''};

 // Immersive VR. A local reference space keeps the head height consistent whether the
 // headset is worn sitting or standing. Physical steps are swept against the deck plan.
 let snapHeld=false,xrPrevious=null,previousRoom=-1,hudSeen=0;
 const hudBoard=document.createElement('canvas');hudBoard.width=1024;hudBoard.height=200;
 const hudTexture=new T.CanvasTexture(hudBoard);hudTexture.colorSpace=T.SRGBColorSpace;
 const label=new T.Mesh(new T.PlaneGeometry(.81,.158),new T.MeshBasicMaterial({map:hudTexture,transparent:true,depthTest:false,depthWrite:false,toneMapped:false}));
 label.renderOrder=100;label.visible=false;rig.add(label);
 function displayXR(){
  const c=hudBoard.getContext('2d');c.clearRect(0,0,1024,200);
  c.fillStyle='rgba(5,31,40,.91)';c.fillRect(0,0,1024,200);
  c.fillStyle='#a2ffdc';c.font='bold 44px sans-serif';c.fillText(places[state.place][0]+'   /   '+stops[stopId].name,30,63);
  c.font='31px sans-serif';c.fillStyle='#fff';c.fillText('Triggers    L  Next stop        R  Next room',30,120);
  c.fillText('Grips           L  Pause / sail      R  Sit / stand',30,165);
  hudTexture.needsUpdate=true;hudSeen=time;previousRoom=state.place;
 }
 function vrInput(frameXR){
  if(!frameXR)return;
  const pose=frameXR.getViewerPose(renderer.xr.getReferenceSpace());if(!pose)return;
  const o=pose.transform.orientation,p=pose.transform.position;
  const head=V(p.x,p.y,p.z);
  const rotation=new T.Quaternion(o.x,o.y,o.z,o.w);
  const forward=V(0,0,-1).applyQuaternion(rotation);vrYaw=Math.atan2(-forward.x,-forward.z);
  if(!xrOffset){
   xrOffset=head.clone();xrPrevious=head.clone();state.yaw-=vrYaw;displayXR()
  }else{
   const step=head.clone().sub(xrPrevious);step.y=0;
   step.applyAxisAngle(V(0,1,0),state.yaw);
   if(step.length()<.35)move(-step.x,step.z);
   xrPrevious.copy(head);xrOffset.x=head.x;xrOffset.z=head.z
  }
  controllerWalk=controllerSide=0;
  let snap=0;
  for(const input of xrSession.inputSources){
   if(!input.gamepad)continue;
   const a=input.gamepad.axes,dx=a[2]||a[0]||0,dy=a[3]||a[1]||0;
   if(input.handedness==='left'){controllerSide=Math.abs(dx)>.19?dx*.68:0;controllerWalk=Math.abs(dy)>.19?-dy*.68:0}
   else if(Math.abs(dx)>.71)snap=Math.sign(dx);
  }
  if(snap&&!snapHeld)state.yaw-=snap*pi/6;
  snapHeld=!!snap;
  if(state.place!==previousRoom)displayXR();
  label.visible=time-hudSeen<5;
  label.position.set(0,-.318,-1.28).applyQuaternion(rotation).add(head);label.quaternion.copy(rotation)
 }
 function endVR(){
  state.yaw+=vrYaw;xrSession=null;controllerWalk=controllerSide=vrYaw=0;xrOffset=xrPrevious=null;
  snapHeld=false;
  label.visible=false;cam.position.setScalar(0);cam.scale.setScalar(1);cam.quaternion.identity();
  renderer.xr.enabled=false;requestAnimationFrame(()=>{resize();firstPaint=true;last=0});
 }
 async function enterXR(){
  if(xrSession)return;
  if(!isSecureContext||!navigator.xr){help(true,'This browser does not currently offer an immersive VR session.');return}
  let session;
  try{
   session=await navigator.xr.requestSession('immersive-vr',{optionalFeatures:['local-floor']});
   if(!active){await session.end();return}
   finishMove();endRide();endGuide();stopWalking();faceShore(false);docs.hidden=true;
   if(state.deck===3)place(0);
   xrOffset=null;xrSession=session;renderer.xr.enabled=true;renderer.xr.setReferenceSpaceType('local');
   renderer.xr.setFramebufferScaleFactor(.91);renderer.xr.setFoveation(.5);
   session.addEventListener('end',endVR,{once:true});
   session.addEventListener('select',e=>{
    if(e.inputSource.handedness==='left')stopAt(stops[(stopId+1)%stops.length].u);
    else {let i=state.place;do{i=(i+1)%places.length}while(places[i][1]===3);place(i)}
    displayXR()
   });
   session.addEventListener('squeeze',e=>{if(e.inputSource.handedness==='left')run();else seat();displayXR()});
   await renderer.xr.setSession(session)
  }catch(e){
   if(session)try{await session.end()}catch{}
   if(xrSession)endVR();
   help(true,e.name==='NotAllowedError'?'The headset session wasn’t authorized.':'No immersive headset session was available.')
  }
 }
 $('svXR').onclick=enterXR;
 function close(){
  if(!active)return;
  if(xrSession){xrSession.end().catch(()=>{});return}
  leaveDeck();finishMove();active=false;renderer.setAnimationLoop(null);
  clearTimeout(noteTimer);clearTimeout(dimTimer);underCover=false;$('seaShade').style.opacity='0';
  if(ambientAudio){ambientAudio.ctx.onstatechange=null;ambientAudio.ctx.close().catch(()=>{});ambientAudio=null;toggle('svSound',false);$('svSound').innerHTML=icon('muted');$('svSound').title='Turn on sea and engine sound'}
  endRide();endGuide();stopWalking();docs.hidden=true;clean(false);
  if(!saved.fullscreen&&document.fullscreenElement===document.documentElement)document.exitFullscreen().catch(()=>{});
  if(dlg.open)dlg.close();
  saved.host.insertBefore(canvas,saved.next);
  renderer.xr.enabled=saved.xr;renderer.toneMapping=saved.tone;renderer.toneMappingExposure=saved.ev;
  renderer.setPixelRatio(saved.ratio);renderer.setSize(saved.size.x,saved.size.y,false);
  renderer.shadowMap.needsUpdate=true;restore();
  if(location.hash==='#voyage'&&location.protocol!=='file:')history.replaceState(history.state,'',location.pathname+location.search+originHash);
  saved.focus?.focus({preventScroll:true})
 }
 dlg.addEventListener('cancel',e=>{
  e.preventDefault();
  if(deckPlan)leaveDeck();else if(!docs.hidden)hideHelp();else if(dlg.classList.contains('clean'))clean(false);else close()
 });
 dlg.addEventListener('close',()=>{if(active&&!dlg.open)close()});
 $('svBack').onclick=close;
 window.addEventListener('resize',resize);
 window.addEventListener('hashchange',()=>{if(active&&location.hash!=='#voyage')close()});
 function open(){
  if(active)return;
  saved={host:canvas.parentElement,next:canvas.nextSibling,focus:document.activeElement,ratio:renderer.getPixelRatio(),size:renderer.getSize(new T.Vector2()),tone:renderer.toneMapping,ev:renderer.toneMappingExposure,xr:renderer.xr.enabled,fullscreen:document.fullscreenElement};
  try{
   active=true;dlg.showModal();$('seaScene').append(canvas);focusArea();
   if(wantsSound&&navigator.userActivation?.isActive)sound(true);
   originHash=location.hash==='#voyage'?'':location.hash;
   if(location.protocol!=='file:')history.replaceState(history.state,'',location.pathname+location.search+'#voyage');
   renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=.955;
   last=0;framesInWindow=secondsInWindow=slowWindows=fastWindows=0;firstPaint=true;resize();
   if(frame===0)place(16);toggle('svSun',!!targetGold);
   if(distance>=length){distance=0;cruising=true;speed=5;faceShore(false)}
   guideLabel();lightButton();runButton();updateHud(true);
   note(stops[stopId].name+(state.deck===3?'   ·   Drag to orbit   ·   Choose a deck to walk aboard':'   ·   Drag to look   ·   WASD to walk   ·   F to '+(state.seat?'stand':'sit')),4500);
   if(!frame&&new URLSearchParams(location.search).get('ride')==='1')boardRide();
   renderer.setAnimationLoop(paint)
  }catch(e){close();throw e}
 }
 function warm(){
  if(!renderer.compileAsync||!renderer.extensions.has('KHR_parallel_shader_compile'))return;
  const tone=renderer.toneMapping;
  try{
   renderer.toneMapping=T.ACESFilmicToneMapping;
   renderer.compileAsync(scene,cam).catch(()=>{});
  }catch{/* The first draw compiles any remaining variants. */}
  finally{renderer.toneMapping=tone}
 }
 return {open,close,warm};
};
