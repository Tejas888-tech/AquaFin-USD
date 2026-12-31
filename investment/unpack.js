// Lossless resort mesh transport. Triples predict from the last XYZ vertex.
// Zero escapes to a little-endian double for values off the 0.1 mm grid.
globalThis.AquaFinUnpack=async function([layout,encoded]){
 const bytes=Uint8Array.fromBase64?Uint8Array.fromBase64(encoded):Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
 const buffer=await new Response(stream).arrayBuffer();
 const data=new Uint8Array(buffer),view=new DataView(buffer);
 let p=0;
 function read(length,index){
  const out=new Array(length),prev=[0,0,0],scale=index?1:10000;
  for(let i=0;i<length;i++){
   const j=index?0:i%3;
   let b=data[p++];
   if(b===0){out[i]=view.getFloat64(p,true);p+=8;continue}
   let n=b&127,shift=7;
   while(b&128){b=data[p++];n|=(b&127)<<shift;shift+=7}
   n--;prev[j]+=(n>>>1)^-(n&1);out[i]=prev[j]/scale;
  }
  return out;
 }
 for(const model of Object.values(layout)){
  for(const [key,[nv,ni]] of Object.entries(model))model[key]=[read(nv,false),read(ni,true)];
 }
 if(p!==data.length)throw Error('Incomplete geometry pack');
 return layout;
};
