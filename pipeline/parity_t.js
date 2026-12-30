const fs=require('fs'),L=require('./site/js/live.js'),py=JSON.parse(fs.readFileSync('py.json'));
const u16=f=>new Uint16Array(fs.readFileSync(f).buffer.slice(0)),f32=f=>{const b=fs.readFileSync(f);return new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};
const U=f=>{const b=fs.readFileSync(f);return new Uint16Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};
const t=Date.now(),r=L.compute(py.scene,{green:U('g.u16'),red:U('r.u16'),nir08:U('n.u16'),swir16:U('s.u16'),scl:new Uint8Array(fs.readFileSync('c.u8'))},{open:f32('open.f32'),built:f32('built.f32'),tree:f32('tree.f32'),water:f32('water.f32')});
console.log('js',JSON.stringify(r.rings.map(x=>[x.from,x.n,+x.d.toFixed(3)])),'mad',r.mad.toFixed(3),'ref',r.ref.toFixed(3),'area',r.homeArea.toFixed(2),'reliable',r.reliable,'ms',Date.now()-t);
const e=r.rings.map((x,i)=>Math.abs(x.d-py.rings[i][2]));console.log('max ring difference, percentage points:',Math.max(...e).toFixed(3));
fs.writeFileSync('../../sci/out/parity.json',JSON.stringify({scene:py.scene.id,rings:r.rings.map((x,i)=>({from:x.from,browser:+x.d.toFixed(3),python:py.rings[i][2]})),max_difference_points:+Math.max(...e).toFixed(3)},null,1));
