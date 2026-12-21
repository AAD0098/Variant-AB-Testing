import assert from 'node:assert/strict';
import { VariantClient } from './variant-sdk.mjs';
const calls=[];
const fake=async (url,opts)=>{
  calls.push({url,opts});
  return {ok:true,json:async()=>({variant:"B"})};
};
const client=new VariantClient({baseUrl:"https://example.test",apiKey:"vsk_test-only",fetch:fake});
assert.equal((await client.assign("checkout","visitor")).variant,"B");
await client.track({experimentId:"checkout",userId:"visitor",eventId:"order1"});
assert.equal(calls[0].url,"https://example.test/api/v2/sdk/assign");
assert.equal(calls[0].opts.headers.Authorization,"Bearer vsk_test-only");
assert.equal(calls[0].opts.redirect,"error");
assert.equal(JSON.parse(calls[1].opts.body).event_id,"order1");
assert.throws(()=>client.track({experimentId:"checkout",userId:"visitor"}));
assert.throws(()=>new VariantClient({baseUrl:"http://example.test",apiKey:"vsk_test-only"}));
const revoked=new VariantClient({baseUrl:"https://example.test",apiKey:"vsk_test-only",fetch:async()=>({ok:false,status:401,json:async()=>({detail:"Revoked"})})});
await assert.rejects(()=>revoked.assign("checkout","visitor"),{status:401});

const invalidJson=new VariantClient({
  baseUrl:"https://example.test", apiKey:"vsk_test-only",
  fetch:async()=>({ok:true,status:200,json:async()=>{throw new SyntaxError("Unexpected token");}})
});
await assert.rejects(()=>invalidJson.assign("checkout","visitor"),{
  message:"Variant returned an invalid response"
});

const unavailable=new VariantClient({
  baseUrl:"https://example.test", apiKey:"vsk_test-only",
  fetch:async()=>({ok:false,status:503,json:async()=>({detail:{reason:"maintenance"}})})
});
await assert.rejects(()=>unavailable.assign("checkout","visitor"),{
  message:"Variant request failed (503)", status:503
});
const originalTimeout=AbortSignal.timeout;
const timeouts=[];
try {
  AbortSignal.timeout=(ms)=>{
    const signal=new AbortController().signal;
    timeouts.push({ms,signal});
    return signal;
  };
  const options={baseUrl:"https://example.test",apiKey:"vsk_test-only",fetch:fake};
  const custom=new VariantClient({...options,timeoutMs:750});
  const start=calls.length;
  for (const sdk of [client,custom]) {
    await sdk.assign("checkout","visitor");
    await sdk.track({experimentId:"checkout",userId:"visitor",eventId:"order2"});
  }
  assert.deepEqual(timeouts.map(({ms})=>ms),[10000,10000,750,750]);
  assert.equal(calls.length,start+4);
  timeouts.forEach(({signal},i)=>assert.equal(calls[start+i].opts.signal,signal));
  for (const timeoutMs of [0,-1,0.5,"100",null,true,NaN,Infinity,2147483648]) {
    assert.throws(()=>new VariantClient({...options,timeoutMs}),/timeoutMs/);
  }
} finally {
  AbortSignal.timeout=originalTimeout;
}
console.log("SDK contract PASS");
