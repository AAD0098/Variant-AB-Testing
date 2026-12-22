"""Bundled SDK source for serverless download."""
SDK = r'''
/**
 * Variant 2.1, server-side JavaScript SDK. Node.js 18+ or compatible runtime.
 * Never embed a vsk_ key in a browser bundle, mobile app or public repository.
 */
export class VariantClient {
  #base;
  #key;
  #fetch;
  #timeoutMs;
  constructor({baseUrl, apiKey, fetch: fetchImpl=globalThis.fetch, timeoutMs=10000}) {
    const url = new URL(baseUrl);
    if (url.protocol !== "https:" && !(url.protocol === "http:" && ["localhost","127.0.0.1","[::1]"].includes(url.hostname)))
      throw new Error("Variant requires HTTPS outside local development");
    if (url.username || url.password || url.search || url.hash || (url.pathname !== "/" && url.pathname !== ""))
      throw new Error("baseUrl must be the deployment origin, without credentials or a path");
    if (typeof apiKey !== "string" || !apiKey.startsWith("vsk_"))
      throw new Error("A workspace ingestion key is required");
    if (typeof fetchImpl !== "function") throw new Error("A fetch implementation is required");
    if (!Number.isInteger(timeoutMs) || timeoutMs < 1 || timeoutMs > 2147483647)
      throw new Error("timeoutMs must be an integer from 1 to 2147483647");
    this.#timeoutMs=timeoutMs;
    this.#base=url.origin;
    this.#key=apiKey;
    this.#fetch=fetchImpl;
  }
  async #post(path, payload) {
    const response=await this.#fetch(this.#base+"/api/v2/sdk/"+path,{
      method:"POST", headers:{"Content-Type":"application/json","Authorization":"Bearer "+this.#key},
      body:JSON.stringify(payload), credentials:"omit", redirect:"error",
      signal:AbortSignal.timeout(this.#timeoutMs)
    });
    let data;
    try { data=await response.json(); } catch { throw new Error("Variant returned an invalid response"); }
    if(!response.ok) {
      const error=new Error(typeof data.detail==="string"?data.detail:"Variant request failed ("+response.status+")");
      error.status=response.status; throw error;
    }
    return data;
  }
  assign(experimentId,userId) {
    return this.#post("assign",{experiment_id:experimentId,user_id:userId});
  }
  track({experimentId,userId,eventId,eventType="conversion",value=1}) {
    if(typeof eventId!=="string"||!eventId.trim()) throw new Error("Provide a stable eventId for safe retries");
    return this.#post("track",{experiment_id:experimentId,user_id:userId,event_id:eventId,event_type:eventType,value});
  }
}
'''
