import {createPhysicalEncoder} from './physical.mjs';
import {loadRuntime,loadWeights} from './load.mjs';

// Permanent weights and scratch storage use pointers. A later model load may grow WASM memory.
export class BrowserPreviews {
  constructor({wasm,settings,manifest}) {
    this.wasm=wasm; this.settings=settings; this.manifest=manifest;
    this.encode=createPhysicalEncoder(settings,wasm);
    this.scratch=wasm.malloc(4*1024*1024);
    this.limit=this.scratch+4*1024*1024;
    this.models=new Map();
  }
  async load(model) {
    if (!Object.hasOwn(this.manifest.models,model)) throw Error('Unknown preview model.');
    if (this.models.has(model)) return;
    const arrays=await loadWeights(this.manifest.models[model]);
    const layers={};
    for (const [key,{shape,data}] of Object.entries(arrays)) {
      const ptr=this.wasm.malloc(data.byteLength);
      if (!ptr) throw Error('Insufficient memory for preview weights.');
      new Float32Array(this.wasm.memory.buffer,ptr,data.length).set(data);
      layers[key]={ptr,shape};
    }
    this.models.set(model,layers);
  }
  forward(model, encoded) {
    const w=this.models.get(model), wasm=this.wasm, memory=wasm.memory.buffer;
    if (!w) throw Error('Preview weights are still loading.');
    let next=this.scratch;
    const alloc=(rows,cols)=>{
      const n=rows*cols,ptr=next; next+=n*4;
      if (next>this.limit) throw Error('Preview workspace exceeded.');
      return {rows,cols,ptr,data:new Float32Array(memory,ptr,n)};
    };
    function affine(x,weight,bias) {
      if (x.cols!==weight.shape[0]) throw Error('Mismatched preview layer.');
      const y=alloc(x.rows,weight.shape[1]);
      wasm.linear(x.ptr,weight.ptr,bias?.ptr??0,y.ptr,x.rows,x.cols,y.cols);
      return y;
    }
    const linear=(key,x)=>affine(x,w[key+'w'],w[key+'b']);
    const relu=x=>{for(let i=0;i<x.data.length;i++) x.data[i]=Math.max(x.data[i],0);return x;};
    const add=(x,y)=>{for(let i=0;i<x.data.length;i++) x.data[i]+=y.data[i];return x;};
    function convolution(key,x,phase) {
      const neighbors=alloc(x.rows,3*(x.cols+(phase?2:0)));
      wasm.neighbors(x.ptr,phase?.ptr??0,neighbors.ptr,x.rows,x.cols);
      return linear(key,neighbors);
    }
    let x=alloc(1,encoded.length);
    for (let j=0;j<encoded.length;j++) x.data[j]=(encoded[j]-this.settings.mean[j])/this.settings.std[j];
    let flux;
    if (model==='circular') {
      for(let i=0;i<3;i++) x=relu(linear('e'+i,x));
      let y=linear('seed',x);
      y.rows=32; y.cols=48;
      for(let i=0;i<5;i++) {
        if(i) {
          const up=alloc(2*y.rows,y.cols);
          wasm.upsample(y.ptr,up.ptr,y.rows,y.cols); y=up;
        }
        const z=convolution('c'+i,y,w['phase'+i]), condition=linear('m'+i,x);
        for(let j=0;j<z.data.length;j++) z.data[j]=Math.max(0,Math.fround(z.data[j]+condition.data[j%z.cols]));
        y=add(linear('s'+i,y),convolution('r'+i,z));
      }
      flux=linear('out',y);
    } else {
      let y=relu(linear('stem',x));
      if (model==='dense') {
        for(let i=0;i<2;i++) y=relu(linear('l'+i,y));
      } else {
        for(let i=0;i<(model==='deep'?8:2);i++) y=add(y,linear('l'+(2*i+1),relu(linear('l'+(2*i),y))));
      }
      flux=affine(linear('head',y),w.basis);
    }
    return Float32Array.from(flux.data,v=>1+v);
  }
}

export async function openPreviews() { return new BrowserPreviews(await loadRuntime()); }
