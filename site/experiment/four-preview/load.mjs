const folder = new URL('./', import.meta.url);
const decoder = new TextDecoder();

async function verifiedFile(name, expected) {
  const response = await fetch(new URL(name, folder));
  if (!response.ok) throw Error(`Could not load ${name} (${response.status}).`);
  const buffer = await response.arrayBuffer();
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', buffer));
  const hex = Array.from(hash, b => b.toString(16).padStart(2,'0')).join('');
  if (hex !== expected) throw Error(`Preview checksum failed for ${name}.`);
  return buffer;
}

// These pinned np.savez_compressed archives contain only little-endian float32 NPY v1 tensors.
async function unpackWeights(buffer) {
  const zip = new DataView(buffer);
  const end = buffer.byteLength-22;
  if (zip.getUint32(end,true)!==0x06054b50) throw Error('Invalid preview weight archive.');
  const entries = [];
  let pos = zip.getUint32(end+16,true);
  for (let i=0; i<zip.getUint16(end+10,true); i++) {
    if (zip.getUint32(pos,true)!==0x02014b50 || zip.getUint16(pos+10,true)!==8) throw Error('Unsupported preview weight archive.');
    const length=zip.getUint16(pos+28,true), size=zip.getUint32(pos+20,true), local=zip.getUint32(pos+42,true);
    const file=decoder.decode(new Uint8Array(buffer,pos+46,length));
    const offset=local+30+zip.getUint16(local+26,true)+zip.getUint16(local+28,true);
    entries.push([file, buffer.slice(offset,offset+size)]);
    pos += 46+length+zip.getUint16(pos+30,true)+zip.getUint16(pos+32,true);
  }
  const tensors=await Promise.all(entries.map(async ([file, compressed]) => {
    const stream=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
    const raw=await new Response(stream).arrayBuffer();
    const n=new DataView(raw).getUint16(8,true);
    const header=decoder.decode(new Uint8Array(raw,10,n));
    const shape=header.match(/'shape': \(([^)]*)\)/)?.[1].split(',').filter(v=>v.trim()).map(Number);
    if (decoder.decode(new Uint8Array(raw,1,5))!=='NUMPY' || !header.includes("'descr': '<f4'") || !shape?.length || shape.length>2)
      throw Error(`Unsupported tensor ${file}.`);
    const source=new Float32Array(raw,10+n);
    if (source.length!==shape.reduce((a,b)=>a*b)) throw Error(`Invalid shape for ${file}.`);
    let data=source;
    if (shape.length===2 && header.includes("'fortran_order': True")) {
      const [rows,cols]=shape;
      data=new Float32Array(source.length);
      for (let r=0;r<rows;r++) for (let c=0;c<cols;c++) data[r*cols+c]=source[c*rows+r];
    }
    return [file.slice(0,-4),{shape,data}];
  }));
  return Object.fromEntries(tensors);
}

export async function loadRuntime() {
  const response=await fetch(new URL('manifest.json',folder));
  if (!response.ok) throw Error('The four-model manifest is unavailable.');
  const manifest=await response.json();
  const [settingsBuffer, kernelBuffer]=await Promise.all([
    verifiedFile('browser-settings.json',manifest.browser.settings_sha256),
    verifiedFile('kernel.wasm',manifest.browser.kernel_sha256)
  ]);
  const settings=JSON.parse(decoder.decode(settingsBuffer));
  if (manifest.format!==1 || settings.features_sha256!==manifest.features_sha256 || settings.scaling_sha256!==manifest.scaling_sha256)
    throw Error('Incompatible preview feature settings.');
  const {instance}=await WebAssembly.instantiate(kernelBuffer,{});
  instance.exports.__wasm_call_ctors();
  return {settings, wasm:instance.exports, manifest};
}

export async function loadWeights(info) {
  return unpackWeights(await verifiedFile(info.file,info.sha256));
}
