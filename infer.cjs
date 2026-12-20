// Local one-token decoding. Accept numeric token ids on stdin, never user text or files.
'use strict';
const {join} = require('node:path');
const {readFileSync} = require('node:fs');
const {createHash} = require('node:crypto');
const {createInterface} = require('node:readline');
const ort = require('onnxruntime-web/wasm');
ort.env.wasm.numThreads = 1;
ort.env.wasm.proxy = false;
ort.env.logLevel = 'error';
function longs(x){return new ort.Tensor('int64',BigInt64Array.from(x,BigInt),[1,x.length])}
async function main(){
 const w=readFileSync(join(__dirname,'.model','model_int8.onnx'));
 if(createHash('sha256').update(w).digest('hex')!=='0fab87142e3eb1fcacb881f8282e7473e62ad66920c347b81f088da6fda2da37')throw Error('model digest')
 const model=await ort.InferenceSession.create(w,{executionProviders:['wasm'],logSeverityLevel:3});
 const empty = new ort.Tensor('float32',new Float32Array(0),[1,3,0,64]);
 const cache = Object.fromEntries(model.inputNames.slice(3).map(s=>[s,empty]));
 if(Object.keys(cache).length!==60)throw Error('input schema')
 console.log('READY')
 for await(const s of createInterface({input:process.stdin,terminal:false,crlfDelay:Infinity})){
   const {ids,choices}=JSON.parse(s);
   if(!Array.isArray(choices)||choices.length<1||choices.length>8||!Array.isArray(ids)||ids.length<3||ids.length>384||
     ![...choices,...ids].every(t=>Number.isSafeInteger(t)&&t>=0&&t<49152))throw Error('input')
   const feeds={...cache,input_ids:longs(ids),attention_mask:longs(ids.map(()=>1)),position_ids:longs(ids.map((_,n)=>n))}
   const {logits}=await model.run(feeds,['logits']);
   const size=logits.dims.at(-1),start=logits.data.length-size;
   const scores=choices.map(t=>logits.data[start+t]);
   if(!scores.every(Number.isFinite))throw Error('output')
   const token=choices[scores.indexOf(Math.max(...scores))];
   logits.dispose();
   console.log(JSON.stringify({scores,token}));
 }
 await model.release()
}
main().catch(e=>{console.error('Offline inference failed',String(e.message).slice(0,170));process.exitCode=1})
