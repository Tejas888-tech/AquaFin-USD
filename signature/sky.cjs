// Lat-long radiance for the yacht's RTX environment. Seeded turbulence is
// sampled in world directions so the clouds meet across the azimuth seam.
const fs=require('node:fs'),path=require('node:path');
const {cos,sin,PI,abs,min,max,floor}=Math;
const width=1536,height=768,N=256,table=new Float32Array(N*N);
let seed=402279;
for(let i=0;i<table.length;i++){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  table[i]=seed/4294967296;
}
function smooth(x){x=min(1,max(0,x));return x*x*(3-2*x)}
function noise(x,y){
  const i=floor(x),j=floor(y),u=smooth(x-i),v=smooth(y-j);
  const a=i&255,b=(i+1)&255,c=(j&255)<<8,d=((j+1)&255)<<8;
  return (table[c+a]*(1-u)+table[c+b]*u)*(1-v)+(table[d+a]*(1-u)+table[d+b]*u)*v;
}
function cloud(x,y){
  let a=.52,f=0;
  for(let n=0;n<7;n++){
    f+=(noise(x,y)-.5)*a;
    const t=1.69*x+1.24*y;y=1.69*y-1.24*x;x=t;
    a*=.532;
  }
  return smooth((f-.022)*4.4)
}
const header=Buffer.from('#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y '+height+' +X '+width+'\n');
const stride=width+(width>>7),env=Buffer.alloc((stride*4+4)*height);
let out=0;
for(let j=0;j<height;j++){
  const lat=PI*(.5-(j+.5)/height),z=sin(lat),a=max(0,z);
  const haze=Math.exp(-a*5.38),bounce=1-.83*min(1,max(0,-z*3.71));
  env[out++]=2;env[out++]=2;env[out++]=width>>8;env[out++]=width&255;
  for(let i=0;i<width;i++){
    const az=2*PI*((i+.5)/width-.5),u=cos(lat)*sin(az),v=cos(lat)*cos(az);
    const sun=max(0,-.493*u-.679*v+.544*z),glow=.399*sun**7+1.84*sun**98;
    const x=1.4*u/(a+.05),y=2.42*v/(a+.05);
    const c=a>.013?cloud(x+.57*noise(x*2,y*2),y+.37*noise(x,y+3.5))*smooth(6.31*a)*(.64+.36*sun):0;
    const r=.249+.957*haze+c*.93+glow;
    const g=.639+.738*haze+c*.811+glow*.864;
    const b=1.358+.19*haze+c*.53+glow*.603;
    const e=floor(Math.log2(max(r,g,b)*bounce))+1,k=2**(8-e)*bounce;
    const t=out+i+(i>>7);
    if(!(i&127))for(let n=0;n<4;n++)env[t+stride*n]=128;
    env[t+1]=floor(k*r);env[t+1+stride]=floor(k*g);
    env[t+1+2*stride]=floor(k*b);env[t+1+3*stride]=e+128
  }
  out+=stride*4
}
fs.writeFileSync(path.resolve(__dirname,'../Materials/SignatureSky.hdr'),Buffer.concat([header,env]));
