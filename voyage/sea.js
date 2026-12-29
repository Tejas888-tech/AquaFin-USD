// Gulf water, light and the small moving details around the boat. All distances in metres.
window.AquaFinSea=function(T,scene,renderer,boat,maps,low,geometry,look){
 const V=(...a)=>new T.Vector3(...a),tau=2*Math.PI;
 let seed=5847;
 const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
 const N=256,bytes=new Uint8Array(N*N*4);
 for(let i=0;i<bytes.length;i++)bytes[i]=Math.floor(rand()*256);
 const noise=new T.DataTexture(bytes,N,N);
 noise.minFilter=T.LinearMipmapLinearFilter;noise.magFilter=T.LinearFilter;
 noise.wrapS=noise.wrapT=T.RepeatWrapping;noise.generateMipmaps=true;noise.needsUpdate=true;
 // A rough water surface reflects broad areas of the city. Keep the sharp
 // architecture in the main pass and prefilter only the reflected image.
 const mip=renderer.capabilities.isWebGL2;
 const rt=new T.WebGLRenderTarget(low?512:960,low?288:540,{depthBuffer:true,
  generateMipmaps:mip,minFilter:mip?T.LinearMipmapLinearFilter:T.LinearFilter});
 const refcam=new T.PerspectiveCamera(),sun=V();
 const uniforms={tm:{value:0},sunVec:{value:sun},noiseTex:{value:noise},gold:{value:0},rough:{value:0},hull:{value:V()},flow:{value:0},
  gulfTex:{value:noise},washTex:{value:noise},sprayTex:{value:noise},ready:{value:0},
  fwd:{value:new T.Vector2()},refImg:{value:rt.texture},refPV:{value:new T.Matrix4()},useRef:{value:0}};
 // Use the same linear data maps as the Isaac Sim scene. Start sailing
 // immediately with analytic waves while the three images are in transit.
 let loadedAt=Infinity;
 if(location.protocol!=='file:'){
  const loader=new T.TextureLoader();
  const fields=['SignatureGulfNormal','SignatureWakeMask','SignatureSpindrift'];
  Promise.all(fields.map(name=>loader.loadAsync('Materials/'+name+'.png'))).then(textures=>{
   textures.forEach((tex,i)=>{
    tex.colorSpace=T.NoColorSpace;
    if(i!==1)tex.wrapS=tex.wrapT=T.RepeatWrapping;
    tex.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());
    tex.needsUpdate=true;
   });
   [uniforms.gulfTex.value,uniforms.washTex.value,uniforms.sprayTex.value]=textures;
   loadedAt=uniforms.tm.value;
  }).catch(()=>console.warn('AquaFin: using analytic waves while the Signature maps are unavailable.'));
 }
 const code=[
 'uniform float tm, gold, rough, flow;',
 'uniform vec3 sunVec, hull;',
 'uniform vec2 fwd;',
 'uniform sampler2D noiseTex;',
 'float N(vec2 p){return texture2D(noiseTex,(p+.5)/256.).r;}',
 'float fb(vec2 p){return .5*N(p)+.23*N(p*2.07)+.142*N(p*4.17)+.085*N(p*8.44)+.043*N(p*17.11);}',
 'vec3 haze(){return mix(vec3(.55,.696,.844),vec3(1.191,.633,.403),gold);}',
 'vec3 skyAt(vec3 d){',
 ' float h=max(0.,d.y),ca=clamp(dot(sunVec,d),0.,1.);',
 ' vec3 high=mix(vec3(.009,.142,.395),vec3(.031,.065,.18),gold);',
 ' vec3 sky=mix(haze(),high,1.-exp(-h*(4.38+gold)));',
 ' vec3 ray=mix(vec3(1.,.88,.68),vec3(1.,.52,.205),gold);',
 ' return sky+ray*(.23*pow(ca,7.)+.68*pow(ca,83.)+3.*pow(ca,1200.)+8.*smoothstep(.99991,.99997,ca));',
 '}'
 ].join('\n')+'\n';
 const output='\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}';
 const sky=new T.Mesh(new T.SphereGeometry(4200,36,20),new T.ShaderMaterial({
  side:T.BackSide,depthWrite:false,uniforms,
  vertexShader:'varying vec3 ray; void main(){ray=position;gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.);}',
  fragmentShader:code+[
   'varying vec3 ray;',
   'void main(){vec3 d=normalize(ray);vec3 light=skyAt(d);',
   'vec2 uv=(d.xz/(.186+abs(d.y)))*vec2(5.24,8.24)+vec2(tm*.017,tm*.005);',
   'float shape=fb(uv*.43+2.113*fb(uv*.214));',
   'float wisps=fb(uv*vec2(.91,1.87)+3.3*shape);',
   'float cloud=shape+.132*wisps+.071*fb(uv*4.7+wisps*2.7);',
   'float s=smoothstep(.565,.818,cloud)*smoothstep(.018,.28,d.y);',
   'float sideLight=clamp(dot(d,sunVec)*.65+.36,0.,1.);',
   'vec3 c=mix(vec3(.859,.929,1.),vec3(.852,.54,.476),gold);',
   'c*=.83+.516*sideLight+.294*wisps-.425*s;',
   'c+=vec3(1.,.659,.412)*gold*smoothstep(.48,.87,sideLight)*(1.-s);',
   'light=mix(light,c+.24*light,s*.91);',
   'gl_FragColor=vec4(light,1.);'
  ].join('\n')+output
 }));
 sky.frustumCulled=false;sky.renderOrder=-100;scene.add(sky);
 // The step grows with distance so close swells have much denser geometry than the horizon.
 const size=low?156:262,grid=new T.PlaneGeometry(2,2,size,size),pos=grid.attributes.position;
 const remap=x=>x*(17+75*x*x+3600*Math.pow(x,10));
 for(let i=0;i<pos.count;i++)pos.setXYZ(i,remap(pos.getX(i)),0,remap(pos.getY(i)));
 const wave=[
 'float wave(vec2 p){',
 ' float a=sin(dot(p,vec2(.397,.226))-tm*2.07);',
 ' float b=sin(dot(p,vec2(-.091,.28))-tm*1.73);',
 ' float c=sin(dot(p,vec2(.86,-.479))-tm*3.06);',
 ' return (.084*a+.11*b+.037*c)*(.75+rough*1.65);',
 '}'
 ].join('\n');
 const sea=new T.Mesh(grid,new T.ShaderMaterial({
  uniforms,side:T.DoubleSide,
  vertexShader:code+wave+'\nvarying vec3 wp;void main(){wp=position+vec3(hull.x,0.,hull.z);wp.y=wave(wp.xz)*(1.-smoothstep(70.,280.,length(position)));gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}',
  fragmentShader:code+wave+'\n'+[
   'uniform sampler2D refImg,gulfTex,washTex,sprayTex;uniform mat4 refPV;uniform float useRef,ready;varying vec3 wp;',
   'void main(){',
   ' vec2 p=wp.xz;vec3 eye=cameraPosition-wp;float dist=length(eye);vec3 v=normalize(eye);',
   ' vec2 a=p-hull.xz;float aft=-dot(a,fwd);float side=dot(a,vec2(fwd.y,-fwd.x));float beam=abs(side);',
   // The waterline moves during heave and roll. Exclude the dry space inside
   // the lower hull in vessel coordinates, retaining all waves outside the chine.
   ' float chine=min(2.73,1.984+.337*(aft+9.08));',
   ' if(aft> -9.08 && aft<8.19 && beam<chine)discard;',
   ' float wash=max(0.,aft+9.7);',
   ' float hot=smoothstep(-10.,-4.,aft)*(1.-smoothstep(28.,103.,aft))*flow;',
   ' float phase=beam-1.7-.256*wash;',
   ' float swell=1.-smoothstep(32.,170.,dist);',
   // Analytic derivative of the three vertex displacements.
   ' vec2 g=.084*vec2(.397,.226)*cos(dot(p,vec2(.397,.226))-tm*2.07);',
   ' g+=.11*vec2(-.091,.28)*cos(dot(p,vec2(-.091,.28))-tm*1.73);',
   ' g+=.037*vec2(.86,-.479)*cos(dot(p,vec2(.86,-.479))-tm*3.06);',
   ' vec2 wind=vec2(tm*.54,-tm*.79);',
   // World-locked 104 m spectral slope field, with a second swell travelling across it.
   ' vec2 warp=p+vec2(4.2*sin(.029*p.y+.016*p.x)+2.1*sin(.035*p.x-.012*p.y),4.8*sin(.023*p.x+.013*p.y)+2.7*sin(.033*p.y-.026*p.x));',
   ' vec2 uvSea=(warp+vec2(.354,-.354)*tm)/104.;',
   ' vec2 spectrum=texture2D(gulfTex,uvSea).rg*2.-1.;',
   ' vec2 crossSea=texture2D(gulfTex,uvSea.yx*2.41+wind*.014).gr*2.-1.;',
   ' vec2 ripple=texture2D(noiseTex,(p*vec2(1.55,2.967)+wind)/256.).xy-.5;',
   ' vec2 micro=mix(.114*ripple,.65*spectrum+.225*crossSea,ready);',
   ' vec2 slope=(g*swell*(.45+.52*rough)+micro*(.72+.42*rough))*(.46+.54*swell);',
   ' slope+=.026*sin(phase*3.-tm*3.2)*exp(-abs(phase)*.43)*hot;',
   ' vec3 n=normalize(vec3(-slope.x,1.,-slope.y));vec3 r=reflect(-v,n);',
   ' float facing=clamp(dot(v,n),0.,1.),fr=.02037+.91*pow(1.-facing,5.);',
   ' vec3 sky=.731*skyAt(vec3(r.x,abs(r.y),r.z));',
   ' vec4 clip=refPV*vec4(wp,1.);vec2 uv=clip.xy/max(.001,clip.w)*.5+.5;',
   ' uv+=slope.yx*vec2(.117,.226)*(.61+.39*swell);',
   ' float valid=useRef*smoothstep(0.,.09,min(min(uv.x,uv.y),min(1.-uv.x,1.-uv.y)))*step(.1,clip.w);',
   ' vec3 reflected=texture2D(refImg,clamp(uv,0.,1.),1.42+.69*rough+.82*(1.-swell)).rgb;',
   ' sky=mix(sky,reflected*vec3(.629,.71,.784),valid*(.57-.095*rough));',
   ' float turbulence=.63*N(.051*p+wind*.033)+.37*N(.21*p-wind*.12);',
   ' vec3 blue=mix(vec3(.002,.035,.089),vec3(.004,.143,.213),clamp(.31+.23*swell+.28*turbulence-.88*slope.y+.19*wp.y,0.,1.));',
   ' float harbour=(1.-smoothstep(133.,410.,hull.x));',
   ' blue=mix(blue,vec3(.007,.111,.124)*(.72+.46*turbulence-.5*slope.y),harbour*.7);',
   ' blue+=vec3(.009,.064,.065)*smoothstep(-386.,-303.,p.y)*(1.-smoothstep(162.,256.,abs(p.x-1370.)));',
   ' blue*=mix(vec3(1.),vec3(.489,.433,.576),gold);',
   ' vec3 water=mix(blue,sky,fr*(.47+.104*gold+.145*smoothstep(6.,103.,dist)));',
   ' float lee=exp(-max(0.,beam-2.62)*.743)*(1.-smoothstep(12.8,20.1,abs(aft-2.84)));',
   ' float contour=exp(-.22*max(0.,abs(p.y-61.6)-1.))*(1.-smoothstep(280.,362.,abs(p.x)));',
   ' float sandEdge=1.-smoothstep(.1,29.,abs(p.y+311.3));',
   ' float tide=sandEdge*(1.-smoothstep(179.,226.,abs(p.x-1370.)));',
   ' water=mix(water,vec3(.061,.28,.25)*(.68+.32*turbulence),tide*.61*(1.-.57*gold));',
   ' water*=1.-.42*lee-.31*contour;',
   ' float sparkle=clamp(dot(n,normalize(sunVec+v)),0.,1.);',
   // Broaden the sun glint where more than one wave fits in a pixel.
   ' float footprint=clamp(length(fwidth(slope))*5.,0.,1.);',
   ' float lobe=mix(520.,116.,footprint);',
   ' water+=mix(vec3(1.,.95,.78),vec3(1.,.493,.16),gold)*(pow(sparkle,lobe)*(.0022*lobe)+.055*pow(sparkle,38.));',
   // Composite the 40 x 80 m stern plume in the sea pass. No extra surface
   // can intersect the water, and no transparent card can cover the cabins.
   ' vec2 local=vec2(side,aft);',
   ' vec2 trail=local+vec2(.19,.36)*ripple*smoothstep(-9.,22.,aft);',
   ' vec2 washUv=(trail+vec2(20.,14.))/vec2(40.,80.);',
   ' float mask=clamp((texture2D(washTex,washUv,.47).r-.013)/.87,0.,1.);',
   ' vec2 spray=texture2D(sprayTex,local*vec2(.129,.076)-vec2(.04,.31)*tm).rg-.5;',
   ' float suds=N(vec2(side*2.17,aft*.68-tm*3.51));',
   ' float crest=exp(-abs(phase+1.28*(suds-.5))*.88);',
   ' float jets=smoothstep(16.,20.,aft)*(1.-smoothstep(1.4,4.6+.094*wash,beam))*(1.-smoothstep(19.,64.,aft));',
   ' float edge=exp(-abs(beam-mix(3.1,3.86,smoothstep(4.,12.,aft)))*1.32)*(1.-smoothstep(10.,20.,abs(aft)));',
   ' float plume=mix(smoothstep(.25,1.,(.5+suds*.7)*(crest+jets+edge))*hot,mask*flow,ready);',
   ' float lace=clamp(.82+.24*suds+ready*(spray.x+spray.y)*1.46,.55,1.);',
   ' water+=vec3(.019,.129,.149)*(jets+.53*crest+.54*edge)*(.43+.57*suds)*hot;',
   ' water=mix(water,mix(vec3(.81,.943,.994),vec3(.61,.551,.544),gold),clamp((plume+.13*jets*hot)*lace,0.,.965));',
   ' water=mix(water,haze()*.68,1.-exp(-dist*.000245));gl_FragColor=vec4(water,1.);'
  ].join('\n')+output
 }));
 sea.frustumCulled=false;scene.add(sea);
 const direction=V(),up=V(),aim=V();
 function mirror(camera,enabled){
  uniforms.useRef.value=enabled?1:0;
  if(!enabled)return;
  camera.updateMatrixWorld(true);camera.getWorldPosition(refcam.position);refcam.position.y*=-1;
  camera.getWorldDirection(direction);direction.y*=-1;
  up.set(0,1,0).transformDirection(camera.matrixWorld);up.y*=-1;
  refcam.up.copy(up);refcam.lookAt(aim.copy(refcam.position).add(direction));
  refcam.projectionMatrix.copy(camera.projectionMatrix);refcam.projectionMatrix.elements[0]*=.89;
  refcam.projectionMatrix.elements[5]*=.89;refcam.updateMatrixWorld();
  uniforms.refPV.value.multiplyMatrices(refcam.projectionMatrix,refcam.matrixWorldInverse);
  // Project the stationary coastline only. A cached moving hull or spray
  // would slide out from under the live boat on turns and camera cuts.
  const previous=renderer.getRenderTarget(),shadow=renderer.shadowMap.needsUpdate;
  sea.visible=boat.visible=false;renderer.shadowMap.needsUpdate=false;
  try{renderer.setRenderTarget(rt);renderer.render(scene,refcam)}
  finally{renderer.setRenderTarget(previous);sea.visible=boat.visible=true;renderer.shadowMap.needsUpdate=shadow}
 }
 const foam=new T.BufferGeometry(),sprayCount=low?200:480,sprayXYZ=new Float32Array(sprayCount*3),seeds=Array.from({length:sprayCount},()=>[rand(),rand(),rand(),rand()]);
 foam.setAttribute('position',new T.BufferAttribute(sprayXYZ,3));
 // Feather each droplet in screen space, including through cabin windows.
 function droplets(color,size,opacity){
  const mist=new T.PointsMaterial({color,size,transparent:true,opacity,depthWrite:false});
  mist.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',
    'diffuseColor.a*=1.-smoothstep(.06,.49,length(gl_PointCoord-.5));\n#include <opaque_fragment>')};
  return mist
 }
 const spray=new T.Points(foam,droplets(0xe2fcff,.059,.38));
 spray.frustumCulled=false;boat.add(spray);
 const gulls=[],birdWhite=new T.MeshStandardMaterial({color:0xf5f2ed,side:T.DoubleSide}),wingShape=new T.BufferGeometry();
 wingShape.setAttribute('position',new T.Float32BufferAttribute([0,0,0,.39,.162,-.1,.957,.022,.183,.41,.15,.138,0,0,.18],3));
 wingShape.setIndex([0,1,3,1,2,3,0,3,4]);wingShape.computeVertexNormals();
 for(let i=0;i<9;i++){
  const bird=new T.Group();
  for(const d of [-1,1]){
   const wing=new T.Mesh(wingShape,birdWhite);wing.scale.x=d;bird.add(wing);
  }
  const body=new T.Mesh(new T.SphereGeometry(1,10,6),birdWhite);body.scale.set(.083,.079,.347);bird.add(body);
  const head=new T.Mesh(new T.SphereGeometry(.083,8,6),birdWhite);head.position.set(0,.061,-.291);bird.add(head);
  scene.add(bird);gulls.push(bird);
 }

 // Reuse the stage's multi-material meshes. Bend the tail along the animal's
 // length. Fish use lateral beats and the dolphins flex vertically.
 const swimmers=[];
 const splashMap=document.createElement('canvas');splashMap.width=splashMap.height=128;
 const brush=splashMap.getContext('2d');
 for(let j=0;j<340;j++){
  const a=rand()*tau,r=24+rand()*32;
  brush.fillStyle='rgba(229,254,255,'+(.09+rand()*.66)+')';brush.beginPath();
  brush.arc(64+r*Math.cos(a),64+r*Math.sin(a),.49+rand()*3,0,tau);brush.fill()
 }
 const bubbles=new T.CanvasTexture(splashMap);
 for(let j=0;j<(low?12:21);j++){
  const small=j>=3,root=new T.Group(),body=new T.Group(),phase={value:0};
  const size=small?.594+.413*rand():1.12-.113*j;
  body.scale.setScalar(size);body.rotation.x=-Math.PI/2;root.add(body);
  for(const [k,g] of Object.entries(geometry[small?'Trevally':'Bottlenose'])){
   const m=look[k].clone();m.side=T.DoubleSide;
   m.envMap=look.MarineSteel.envMap;m.envMapIntensity=small?.58:.268;m.roughness=small?.254:.308;m.metalness=small?.272:.067;
   m.customProgramCacheKey=()=>small?'aquafin-fish':'aquafin-pod-'+k;
   m.onBeforeCompile=shader=>{
    shader.uniforms.beat=phase;
    if(!small&&['Cetacean','Pewter','PearlBelly'].includes(k)){
     shader.vertexShader='varying vec3 flank;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nflank=position;');
     shader.fragmentShader='varying vec3 flank;\n'+shader.fragmentShader.replace('#include <color_fragment>',[
      '#include <color_fragment>',
      'float depthScale=clamp((flank.x+1.5)*.16,.05,.297)*(1.-.81*smoothstep(.684,1.13,flank.x));',
      'float band=clamp(flank.z/depthScale,-1.,1.);',
      'vec3 back=mix(vec3(.323,.434,.494),vec3(.061,.124,.152),smoothstep(-.285,.568,band));',
      'float jaw=1.-smoothstep(-.83,-.162,band+.142*sin(flank.x*2.49));',
      'diffuseColor.rgb=mix(back,vec3(.708,.77,.752),jaw);',
      'diffuseColor.rgb*=1.-.33*smoothstep(.221,.416,abs(flank.y));'
     ].join('\n'));
    }
    shader.vertexShader='uniform float beat;\n'+shader.vertexShader.replace('#include <begin_vertex>',[
     '#include <begin_vertex>',
     small?'float flex=smoothstep(.04,.64,-position.x);transformed.y+=flex*.138*sin(beat+position.x*4.1);':
     'float flex=smoothstep(.08,1.64,-position.x);transformed.z+=flex*.243*sin(beat+position.x*1.87);'
    ].join('\n'))
   };
   const part=new T.Mesh(g,m);part.castShadow=false;body.add(part);
  }
  const splash=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:bubbles,transparent:true,depthWrite:false,opacity:.6,side:T.DoubleSide}));
  splash.rotation.x=-Math.PI/2;
  const sprayGeo=new T.BufferGeometry(),drops=new Float32Array((small?14:65)*3);
  sprayGeo.setAttribute('position',new T.BufferAttribute(drops,3));
  const burst=new T.Points(sprayGeo,droplets(0xe4ffff,small?.026:.057,.86));
  burst.frustumCulled=false;
  boat.add(root,splash,burst);swimmers.push({root,splash,burst,drops,phase,small,size,j,r:rand()})
 }
 function swim(t,show,motion,dist){
  for(const {root,splash,burst,drops,phase,small,size,j,r} of swimmers){
   const half=small?.77:1.48,cycle=small?3.49:4.81;
   const u=((t/cycle+6.133-(small?r:.294*j))%1)*cycle/half;
   const z=small?-10.82-r*5.94+Math.sin(t*1.2+j)*.79:-8.16-j*3.14+Math.sin(t*1.17+j)*.382;
   const x=small?-4.91-(j%6)*.382-Math.sin(.53*t+j)*.382:-6.37-j*1.3-.529*Math.sin(.684*t+j);
   const h=small?.842:1.667;
   const y=-.41+4*h*u*(1-u);
   root.visible=show&&u<1.112;
   splash.visible=burst.visible=show&&u<1.41;
   if(!show)continue;
   phase.value=t*(small?17.8:7.9)+j*3.26;
   root.position.set(x,y,z+(small?2.03:4.072)*(.61-u));
   root.rotation.set(0,Math.PI/2+.129*Math.sin(t*.97+j),Math.atan((.5-u)*(small?2.41:2.832)),'YXZ');
   if(!splash.visible)continue;
   const flow=u>.632?u-.928:u-.065,sz=(small?.81:1.981)*(.43+Math.max(0,flow)*2.91);
   splash.position.set(x,.112,z+(small?2.03:4.072)*(.61-u+flow)+Math.max(0,flow)*motion*4.86);
   splash.scale.set(sz,sz*1.491,1);splash.material.opacity=.79*Math.max(0,1-1.93*Math.abs(flow));
   burst.position.copy(splash.position);
   for(let k=0;k<drops.length;k+=3){
    const a=1.607*k+j,v=(.799+.348*Math.sin(k*2.22))*flow;
    drops[k]=Math.sin(a)*sz*v*1.171;
    drops[k+1]=(small?.575:1.242)*(4.864*v-10.581*v*v)*(.778+.479*Math.sin(k));
    drops[k+2]=Math.cos(a)*sz*v*.779;
   }
   burst.geometry.attributes.position.needsUpdate=true
  }
 }

 function update(t,light,weather,motion,angle,dist,showWildlife){
  sky.position.copy(boat.position);
  sun.set(.72,.648-.557*light,-.54+.32*light).normalize();
  uniforms.tm.value=t;uniforms.gold.value=light;uniforms.rough.value=weather;
  uniforms.ready.value=Math.min(1,Math.max(0,(t-loadedAt)*1.25));
  uniforms.hull.value.copy(boat.position);uniforms.fwd.value.set(-Math.sin(angle),-Math.cos(angle));uniforms.flow.value=motion;
  spray.visible=motion>.09;spray.material.opacity=.37*motion;
  for(let i=0;i<sprayCount;i++){
   const [s,r,h,v]=seeds[i],phase=(s+t*(.59+.32*r))%1;
   sprayXYZ[3*i]=(i%2?1:-1)*Math.max(Math.min(3.46,2.1+phase*6.1),1.48+Math.sin(phase*1.6)*(2.32+r*2.15));
   sprayXYZ[3*i+1]=(.26+Math.sin(phase*Math.PI)*h*(.64+weather*.9))*motion-.19;
   sprayXYZ[3*i+2]=-10+phase*(14+v*11);
  }
  foam.attributes.position.needsUpdate=true;
  for(let i=0;i<gulls.length;i++){
   const g=gulls[i],p=t*.139+i*.29;
   g.position.set(boat.position.x+52+Math.sin(p)*29,18+Math.sin(p*1.74)*4+i*.72,boat.position.z+15+Math.cos(p)*25);
   g.rotation.y=p-1.57;g.rotation.z=Math.sin(p)*.19;
   g.children[1].rotation.z=-(g.children[0].rotation.z=.38*Math.sin(5.3*t+i)*Math.max(0,Math.sin(.67*t+i)));
  }
  swim(t,showWildlife,motion,dist)
 }
 return {update,mirror,sun,uniforms};
};
