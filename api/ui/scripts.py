"""Dashboard scripts (bundled for FastAPI/Vercel)."""

JS = r'''
"use strict";
const $=id=>document.getElementById(id);
const escapeHTML=value=>String(value??"").replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
const e=escapeHTML, enc=encodeURIComponent;
const num=v=>Number.isFinite(v)?v.toLocaleString("en-US"):"—";
const pct=v=>Number.isFinite(v)?(v*100).toFixed(2)+"%":"—";
const pp=v=>Number.isFinite(v)?(v*100).toFixed(2)+" pp":"—";
const pval=v=>Number.isFinite(v)?(v<0.0001?"<0.0001":v.toFixed(4)):"—";
const nice=s=>String(s??"").replaceAll("_"," ").replace(/^./,c=>c.toUpperCase());
const demo={experiment_id:"DEMO",name:"Homepage CTA",description:"Synthetic example",control:"original",treatment:"new_cta",primary_metric:"conversion",status:"running",treatment_allocation:.5};
let account=null,workspaces=[],role="",authMode="login",key="",experiments=[demo],selected="DEMO",report=null,view="overview",version=0;
let accountEmailEnabled=false, reopenVerificationAfterLogin=false, googleEnabled=false;
let registryMessage="";
const dataForms=["assign-form","event-form","import-form"], pendingDataForms=new Set();
const googleMessages={
 "linked":"Google account linked. You can now sign in with Google.",
 "signed-in":"Signed in with Google.",
 "existing":"A Variant account already uses this email. Sign in with your password, then link Google in Account & settings.",
 "link-conflict":"This Google account could not be linked. It may already be connected to another Variant account.",
 "invalid":"Google sign-in could not be completed. Start again from Variant.",
 "cancelled":"Google sign-in was cancelled.",
 "unavailable":"Google sign-in is temporarily unavailable."
};
const googleResult=new URLSearchParams(location.hash.slice(1)).get("google");
if(Object.hasOwn(googleMessages,googleResult))history.replaceState(null,"",location.pathname+location.search);
function readAccountLink(){
 const params=new URLSearchParams(location.hash.slice(1));
 const purpose=params.get("account_action");
 if(purpose!=="verify"&&purpose!=="reset")return null;
 history.replaceState(null,"",location.pathname+location.search);
 return {purpose,token:params.get("token")??""};
}
let accountLink=readAccountLink();
const titles={integrations:["SDK & integrations","Connect Variant to your application with workspace-scoped keys.","DEVELOPER TOOLS"],admin:["Workspace admin","Manage access and review important changes.","WORKSPACE GOVERNANCE"],settings:["Account & settings","Manage your profile, workspaces and security.","ACCOUNT MANAGEMENT"],overview:["Experiment overview","Measure what matters. Make decisions with confidence.","EXPERIMENT INTELLIGENCE"],experiments:["Experiments","Create, launch, pause and review your tests.","EXPERIMENT MANAGEMENT"],data:["Data ingestion","Assign participants and capture conversion events.","EVENT COLLECTION"],planner:["Sample size planner","Design a test before collecting data.","EXPERIMENT DESIGN"]};
async function api(path,{method="GET",body,credential=key}={}){
 const headers={"Accept":"application/json","X-Variant-Request":"1"};if(credential)headers["X-Workspace-ID"]=credential;if(body!==undefined)headers["Content-Type"]="application/json";
 if(path==="/experiments"||path.startsWith("/experiments/")||path==="/events")path="/api/v2"+path;
 const response=await fetch(path,{method,headers,body:body===undefined?undefined:JSON.stringify(body),cache:"no-store",credentials:"same-origin"});
 let data;try{data=await response.json()}catch{throw Error("The server returned an unexpected response.")}
 if(!response.ok){let detail=data.detail; if(Array.isArray(detail))detail=detail.map(x=>x.msg).join("; ");throw Error(typeof detail==="string"?detail:"Request failed ("+response.status+")")}
 return data;
}
function notice(message="",bad=false){const el=$("status");el.textContent=message;el.classList.toggle("hidden",!message);el.classList.toggle("bad",bad)}
function mode(){
 const live=!!key;const editable=live&&role!=="viewer";$("mode-pill").className="chip "+(live?"live-chip":"demo-chip");$("mode-pill").innerHTML='<span class="dot"></span> '+(live?"Private workspace":"Demo mode");
 $("connect").textContent=live?"Sign out":"Sign in / Create account";$("mode-label").textContent=live?role+" · private workspace":"Demo workspace";
 $("banner").classList.toggle("live",live);$("banner").querySelector("strong").textContent=live?"Connected to your private workspace":"Explore with sample data";
 $("banner-copy").textContent=live?(editable?" Changes are saved to your configured database.":" You have read-only access to this workspace."):" This read-only demo uses synthetic experiment results. Create an account to manage your own tests.";
 $("banner-connect").classList.toggle("hidden",live);
 for(const form of dataForms){for(const input of $(form).querySelectorAll("input"))input.disabled=!editable;}
 $("new-experiment").disabled=live&&!editable; $("admin-nav").classList.toggle("hidden",!live||role!=="owner");$("settings-nav").classList.toggle("hidden",!live);
 $("workspace-switch").classList.toggle("hidden",!live);$("workspace-label").textContent=workspaces.find(w=>w.id===key)?.name??"Demo workspace";$("workspace-role").textContent=live?nice(role):"Read-only preview";$("profile-name").textContent=account?.name??"Guest explorer";$("profile-avatar").textContent=(account?.name??"V").slice(0,1).toUpperCase();
}
function setMobileMenu(open){document.querySelector(".sidebar").classList.toggle("open",open);$("mobile-menu").setAttribute("aria-expanded",String(open));$("menu-scrim").classList.toggle("hidden",!open)}
function navigate(next){
 clearSecrets(); if(next==="admin"&&role!=="owner")next="overview";if(next==="settings"&&!key)next="overview";view=next;for(const v of Object.keys(titles))$(v).classList.toggle("hidden",v!==view);
 document.querySelectorAll("[data-view]").forEach(x=>{x.classList.toggle("active",x.dataset.view===view);if(x.dataset.view===view)x.setAttribute("aria-current","page");else x.removeAttribute("aria-current")});
 $("crumb").textContent=nice(view==="data"?"Data ingestion":view==="planner"?"Sample size planner":view);
 [$("page-title").textContent,$("page-subtitle").textContent,$("section-label").textContent]=titles[view];
 $("refresh").classList.toggle("hidden",view==="planner");
 const menuWasOpen=document.querySelector(".sidebar").classList.contains("open");setMobileMenu(false);if(menuWasOpen)$("page-title").focus();notice();
 if(next==="overview")loadReport();
 if(next==="experiments")renderRegistry();
 if(next==="data")updateDataOptions();if(next==="integrations")loadKeys();if(next==="admin")loadAdmin();if(next==="settings")loadSettings();
}
function syncSelects(){
 if(!experiments.some(x=>x.experiment_id===selected))selected=experiments[0]?.experiment_id??"";
 $("experiment-select").replaceChildren(...experiments.map(x=>new Option(x.name+" · "+x.experiment_id,x.experiment_id)));
 $("experiment-select").value=selected;
 $("experiment-select").disabled=!experiments.length;
 updateDataOptions();renderRegistry();
}
function updateDataOptions(){
 const old=$("data-select").value;
 $("data-select").replaceChildren(...experiments.filter(x=>x.status==="running").map(x=>new Option(x.name,x.experiment_id)));
 if([...$("data-select").options].some(x=>x.value===old))$("data-select").value=old;
 const hasRunning=$("data-select").options.length>0;
 $("data-select").disabled=!key||!hasRunning;
 $("data-empty").classList.toggle("hidden",!key||hasRunning);
 syncDataButtons(hasRunning);
}
function syncDataButtons(hasRunning=$("data-select").options.length>0){
 const canSubmit=!!key&&role!=="viewer"&&hasRunning;
 for(const id of dataForms)$(id).querySelector("button").disabled=!canSubmit||pendingDataForms.has(id);
}
function renderRegistry(){
 const count=$("registry-count");
 if(registryMessage){
  if(count.textContent!==registryMessage)count.textContent=registryMessage;
  $("experiment-table").replaceChildren();
  return;
 }
 const query=$("search").value.toLowerCase(),status=$("status-filter").value;
 const rows=experiments.filter(x=>
  (!status||x.status===status)&&(x.name+" "+x.experiment_id).toLowerCase().includes(query)
 );
 const summary=rows.length+" matching experiment"+(rows.length===1?"":"s");
 if(count.textContent!==summary)count.textContent=summary;
 $("experiment-table").innerHTML=rows.length?rows.map(x=>{
  const buttons=key&&role!=="viewer"?({draft:["running"],running:["paused","completed"],paused:["running","completed"],completed:[]}[x.status]??[]).map(s=>'<button class="btn secondary" data-transition="'+e(s)+'" data-id="'+e(x.experiment_id)+'">'+({running:x.status==="paused"?"Resume":"Launch",paused:"Pause",completed:"Complete"}[s])+'</button>').join(""):"";
  return '<tr><td><strong>'+e(x.name)+'</strong><small>'+e(x.experiment_id)+'</small></td><td>'+e(x.primary_metric)+'</td><td>'+pct(x.treatment_allocation)+'</td><td><span class="state '+e(x.status)+'">'+e(nice(x.status))+'</span></td><td><div class="row-actions"><button class="btn secondary" data-report="'+e(x.experiment_id)+'">Report</button>'+buttons+'</div></td></tr>'
 }).join(""):'<tr><td colspan="5"><div class="empty">No matching experiments.</div></td></tr>';
}
async function reload(){
 const token=++version;try{
  const rows=key?await api("/experiments"):[demo];if(token!==version)return;
  registryMessage="";experiments=rows;syncSelects();if(view==="overview")await loadReport();else if(view==="admin")await loadAdmin();else if(view==="integrations")await loadKeys();else if(view==="settings")await loadSettings();else notice("Workspace refreshed.");
 }catch(err){
  if(token!==version)return;
  if(registryMessage){registryMessage="Experiment list unavailable.";renderRegistry();}
  notice(err.message,true);
 }
}
function stat(label,value,sub,icon,tone=""){return '<div class="kpi"><div class="kpi-title">'+e(label)+'<span class="mini-icon" aria-hidden="true">'+e(icon)+'</span></div><div class="kpi-value '+e(tone)+'">'+e(value)+'</div><div class="kpi-sub">'+e(sub)+'</div></div>'}
function line(a,b){return '<div class="metricline"><span>'+e(a)+'</span><strong>'+e(b)+'</strong></div>'}
function bar(name,side,rate){return '<div class="bar-group"><div class="bar-label"><span>'+e(side+' · '+name)+'</span><strong>'+pct(rate)+'</strong></div><div class="track" role="meter" aria-label="'+e(side+' conversion rate')+'" aria-valuemin="0" aria-valuemax="100" aria-valuenow="'+(rate*100)+'"><div class="bar '+(side==="Control"?"control-color":"treatment-color")+'"></div></div></div>'}
function renderReport(r,x){
 const c=r.metrics[x.control],t=r.metrics[x.treatment];if(!c||!t)throw Error("Report is missing a variant.");
 const a=r.decision.analysis,q=r.quality??{},verdict=r.decision.verdict;
 const labels={treatment_wins:"Treatment leads",control_wins:"Control leads",inconclusive:"No clear winner",collect_more_data:"Collect more data",investigate_allocation:"Investigate allocation"};
 const tone=verdict==="investigate_allocation"?"warn":verdict.endsWith("_wins")?"":"neutral";
 const all=c.assigned_users+t.assigned_users,conv=c.conversions+t.conversions,rel=a.relative_lift;
 const delta=a.absolute_lift,ci=a.confidence_interval, ciText=ci?pp(ci[0])+" to "+pp(ci[1]):"—";
 const scale=Math.min(100,Math.max(5,Math.ceil(Math.max(c.conversion_rate,t.conversion_rate)*100/5)*5));
 const controlShare=all?c.assigned_users/all:0,treatmentShare=all?t.assigned_users/all:0;
 const sr=q.status==="pass"?"No mismatch detected":q.status==="mismatch"?"Potential mismatch":"Insufficient data";
 const rows=[[c,"Control"],[t,"Treatment"]].map(([m,side])=>'<tr><td><strong>'+e(side)+'</strong><small>'+e(m.variant)+'</small></td><td>'+num(m.assigned_users)+'</td><td>'+num(m.conversions)+'</td><td><strong>'+pct(m.conversion_rate)+'</strong></td><td>'+num(m.event_count)+'</td></tr>').join("");
 const html='<div class="kpis">'+stat("Total participants",num(all),"Unique assigned users","◎")+stat("Conversions",num(conv),all?pct(conv/all)+" overall conversion":"No assigned users","↗")+stat("Relative lift",pct(rel),Number.isFinite(delta)?pp(delta)+" absolute difference":"Awaiting both groups","↗",rel>0?"positive":rel<0?"negative":"")+stat("p-value",pval(a.p_value),"Threshold α = "+Number($("alpha").value),"∿")+'</div>'
 +'<div class="two-col"><article class="panel chart-panel"><div class="chart-heading"><div><h2>Conversion rate by variant</h2><p>Share of assigned users who converted</p></div><div class="legend"><span><i class="control-color"></i>Control</span><span><i class="treatment-color"></i>Treatment</span></div></div>'+bar(x.control,"Control",c.conversion_rate)+bar(x.treatment,"Treatment",t.conversion_rate)
 +'<div class="scale"><span>0%</span><span>'+scale/2+'%</span><span>'+scale+'%</span></div><div class="bar-caption"><span>'+num(all)+' participants across both groups</span><span>Observed rates</span></div>'
 +'<div class="allocation"><div class="allocation-title">Observed traffic split <span>'+num(all)+' assigned</span></div><div class="allocation-track" aria-hidden="true"><span class="control-color"></span><span class="treatment-color"></span></div><div class="allocation-labels"><span><i class="control-color"></i>Control '+(all?pct(controlShare):"—")+'</span><span><i class="treatment-color"></i>Treatment '+(all?pct(treatmentShare):"—")+'</span></div></div></article>'
 +'<article class="panel decision-panel"><h2>Statistical decision</h2><p>Two-sided two-proportion z-test</p><div class="decision-result '+tone+'"><span class="decision-symbol">'+(tone?"◈":"✓")+'</span><strong>'+e(labels[verdict]??nice(verdict))+'</strong></div>'
 +line("Confidence interval",ciText)+line("Sample ratio check",sr)+line("Allocation p-value",pval(q.p_value))+'<p class="fine">'+e(a.warning??a.reason??r.decision.note)+'</p></article></div>'
 +'<article class="panel"><div class="panel-head"><div><h2>Variant performance</h2><p>'+e(x.name)+' · '+e(x.primary_metric)+' · '+e(r.synthetic?"Synthetic data":"Saved experiment")+'</p></div><span class="state '+e(r.status)+'">'+e(nice(r.status))+'</span></div><div class="table-wrap"><table><thead><tr><th>Variant</th><th>Participants</th><th>Conversions</th><th>Conversion rate</th><th>Events</th></tr></thead><tbody>'+rows+'</tbody></table></div></article>';
 $("overview-content").innerHTML=html;
 [...$("overview-content").querySelectorAll(".bar")].forEach((el,i)=>el.style.width=Math.max(0,Math.min(100,[c,t][i].conversion_rate*10000/scale))+"%");
 [...$("overview-content").querySelectorAll(".allocation-track span")].forEach((el,i)=>el.style.width=([controlShare,treatmentShare][i]*100)+"%");
 $("export").disabled=false;
}
async function loadReport(){
 const token=++version;report=null;$("export").disabled=true;$("overview-content").setAttribute("aria-busy","true");
 const x=experiments.find(x=>x.experiment_id===selected);
 if(!x){$("overview-content").setAttribute("aria-busy","false");$("overview-content").innerHTML='<div class="panel empty"><strong>No experiments yet</strong>Create your first experiment to begin collecting results.<br><button id="empty-create" class="btn primary">Create experiment</button></div>';$("empty-create").addEventListener("click",openCreate);return}
 $("overview-content").innerHTML='<div class="panel skeleton-report"><div role="status">Loading report…</div><div class="skeleton-line"></div><div class="skeleton-line short"></div></div>';
 try{const suffix="?alpha="+enc($("alpha").value);const r=await api(key?"/experiments/"+enc(selected)+"/report"+suffix:"/demo"+suffix,{credential:key});if(token!==version)return;renderReport(r,x);report=r;}
 catch(err){if(token===version){$("overview-content").innerHTML='<div class="panel empty"><strong>Report unavailable</strong>'+e(err.message)+'</div>';notice(err.message,true)}}
 finally{if(token===version)$("overview-content").setAttribute("aria-busy","false")}
}
function clearPrivate(){clearSecrets();for(const id of ["key-table","member-table","audit-table","admin-counts","platform-summary"]){$(id).replaceChildren()}for(const id of ["current-password","new-password","google-link-password","admin-code","join-code"]){$(id).value=""}}
function clearSecrets(){$("invite-email").value="";for(const id of ["key-secret","invite-secret"]){$(id).classList.add("hidden")}for(const id of ["key-value","invite-value"]){$(id).textContent=""}}
async function applyIdentity(wanted){
 const r=await api("/api/v2/me",{credential:""});account=r.user;workspaces=r.workspaces;accountEmailEnabled=r.account_email_enabled;
 $("workspace-switch").replaceChildren(...workspaces.map(w=>new Option(w.name,w.id)));
 key=(workspaces.find(w=>w.id===wanted)||workspaces[0])?.id??"";role=workspaces.find(w=>w.id===key)?.role??"";
 $("workspace-switch").value=key;registryMessage="Loading experiments…";experiments=[];selected="";report=null;version++;clearPrivate();mode();syncSelects();
 await reload();
}
function resetGuest(){registryMessage="";account=null;accountEmailEnabled=false;workspaces=[];role="";key="";experiments=[demo];selected="DEMO";report=null;version++;clearPrivate();document.querySelectorAll("form").forEach(f=>f.reset());$("file-preview").textContent="No file selected";mode();syncSelects();navigate("overview")}
function authTab(modeName){authMode=modeName;const signup=modeName==="signup";$("auth-login").classList.toggle("active",!signup);$("auth-signup").classList.toggle("active",signup);$("auth-name-wrap").classList.toggle("hidden",!signup);$("auth-name").required=signup;$("forgot-password").classList.toggle("hidden",signup);$("auth-title").textContent=signup?"Create your workspace":"Welcome back";$("auth-subtitle").textContent=signup?"Start running experiments with your own workspace.":"Sign in to your private experimentation workspace.";$("auth-submit").textContent=signup?"Create account":"Sign in";$("auth-password").minLength=signup?12:1;$("auth-password").autocomplete=signup?"new-password":"current-password";$("auth-note").textContent=signup?"Use a unique password of at least 12 characters.":"Your workspace is isolated from other users. Use a unique password.";$("connect-error").textContent=""}
async function openConnect(){if(key){try{await api("/api/v2/auth/logout",{method:"POST",credential:""});resetGuest();notice("Signed out.")}catch(err){notice(err.message,true)}return}authTab("login");$("connect-dialog").showModal();$("auth-email").focus()}
function showAccountLink(){
 if(!accountLink)return;
 const reset=accountLink.purpose==="reset";
 $("account-link-form").reset();
 $("account-link-title").textContent=reset?"Reset your password":"Verify your email";
 $("account-link-description").textContent=reset?"Choose a new password for your Variant account.":account?"Confirm the email address for "+account.email+".":"Sign in to the account that requested this verification.";
 $("reset-fields").classList.toggle("hidden",!reset);
 $("reset-password").required=reset;
 $("reset-confirmation").required=reset;
 $("verification-sign-in").classList.toggle("hidden",reset||!!account);
 $("account-link-submit").classList.toggle("hidden",!reset&&!account);
 $("account-link-submit").textContent=reset?"Reset password":"Verify email";
 $("account-link-error").textContent="";
 for(const id of ["connect-dialog","forgot-dialog"]){if($(id).open)$(id).close()}
 if(!$("account-link-dialog").open)$("account-link-dialog").showModal();
}
window.addEventListener("hashchange",()=>{
 const link=readAccountLink();
 if(link){accountLink=link;showAccountLink()}
});
async function beginGoogle(path,body){
 const data=await api(path,{method:"POST",credential:"",body});
 const destination=new URL(data.authorization_url);
 if(destination.origin!=="https://accounts.google.com")throw Error("Google sign-in returned an unexpected destination.");
 location.assign(destination.href);
}
function renderAccountSecurity(){
 if(!account)return;
 $("password-form").classList.toggle("hidden",!account.password_enabled);
 $("email-verification-status").classList.toggle("hidden",!account.password_enabled);
 $("email-verification-status").textContent=account.email_verified?"Email verified":accountEmailEnabled?"Verify your email to enable password reset.":"Email verification is unavailable on this installation.";
 $("email-verification-form").classList.toggle("hidden",!account.password_enabled||account.email_verified||!accountEmailEnabled);
 $("google-link-status").classList.toggle("hidden",!account.google_linked);
 $("google-link-status").textContent=account.password_enabled?"Google account linked.":"You sign in with Google.";
 $("google-link-form").classList.toggle("hidden",!googleEnabled||account.google_linked||!account.password_enabled);
}
function openCreate(){if(!key){openConnect();return}if(role==="viewer"){notice("Editor access required.",true);return}$("create-error").textContent="";$("create-dialog").showModal();}
async function busy(form,fn,errorEl=null){
 const b=form.querySelector('button:not([type="button"])');if(b.disabled)return;
 const isDataForm=dataForms.includes(form.id);
 if(isDataForm)pendingDataForms.add(form.id);
 b.disabled=true;
 try{await fn()}catch(err){if(errorEl)errorEl.textContent=err.message;else notice(err.message,true)}
 finally{
  if(isDataForm){pendingDataForms.delete(form.id);syncDataButtons()}
  else b.disabled=false;
 }
}
function download(name,text,type="text/csv"){const a=document.createElement("a"),url=URL.createObjectURL(new Blob([text],{type}));a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function cell(v){let s=String(v??"");if(/^[\s]*[=+@-]/.test(s)&&typeof v!=="number")s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
function exportReport(){if(!report)return;const r=report, a=r.decision.analysis, x=experiments.find(x=>x.experiment_id===selected);if(!x)return;const headers=["experiment_id","source","variant","role","assigned_users","conversions","conversion_rate","events","p_value","absolute_lift","relative_lift","confidence_low","confidence_high","verdict","sample_ratio_status"];const rows=[[x.control,"control"],[x.treatment,"treatment"]].map(([variant,role])=>{const m=r.metrics[variant];return [r.experiment_id,r.synthetic?"synthetic":"workspace",variant,role,m.assigned_users,m.conversions,m.conversion_rate,m.event_count,a.p_value,a.absolute_lift,a.relative_lift,a.confidence_interval?.[0],a.confidence_interval?.[1],r.decision.verdict,r.quality?.status]});
 download("variant-"+r.experiment_id.replace(/[^a-zA-Z0-9_-]/g,"_")+".csv",[headers,...rows].map(row=>row.map(cell).join(",")).join("\r\n"));
}
function dataExperiment(){if(!key)throw Error("Connect your private workspace first.");const id=$("data-select").value;if(!id)throw Error("Launch an experiment first.");return id;}
document.querySelectorAll("[data-view]").forEach(b=>b.addEventListener("click",()=>navigate(b.dataset.view)));
document.querySelectorAll("[data-close]").forEach(b=>b.addEventListener("click",()=>$(b.dataset.close).close()));
$("mobile-menu").addEventListener("click",()=>setMobileMenu(!document.querySelector(".sidebar").classList.contains("open")));
$("menu-scrim").addEventListener("click",()=>{setMobileMenu(false);$("mobile-menu").focus()});
document.addEventListener("keydown",ev=>{if(ev.key==="Escape"&&document.querySelector(".sidebar").classList.contains("open")){setMobileMenu(false);$("mobile-menu").focus()}});
matchMedia("(max-width:850px)").addEventListener("change",()=>setMobileMenu(false));
$("connect").addEventListener("click",openConnect);$("banner-connect").addEventListener("click",openConnect);$("new-experiment").addEventListener("click",openCreate);$("refresh").addEventListener("click",()=>{reload();health()});
$("status-filter").addEventListener("change",renderRegistry);
$("search").addEventListener("input",renderRegistry);$("export").addEventListener("click",exportReport);
$("experiment-select").addEventListener("change",()=>{selected=$("experiment-select").value;loadReport()});$("alpha").addEventListener("change",loadReport);
$("connect-dialog").addEventListener("close",()=>{$("auth-password").value="";$("connect-error").textContent=""});
$("auth-login").addEventListener("click",()=>authTab("login"));$("auth-signup").addEventListener("click",()=>authTab("signup"));
$("connect-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{
 $("connect-error").textContent="";const payload={email:$("auth-email").value,password:$("auth-password").value};if(authMode==="signup")payload.name=$("auth-name").value;
 await api("/api/v2/auth/"+authMode,{method:"POST",credential:"",body:payload});$("auth-password").value="";await applyIdentity();$("connect-dialog").close();navigate("overview");notice(authMode==="signup"&&accountEmailEnabled?"Check your inbox to verify your email and enable password reset.":"Your private workspace is ready.");
 if(reopenVerificationAfterLogin){reopenVerificationAfterLogin=false;showAccountLink()}
 },$("connect-error"))});
$("google-sign-in").addEventListener("click",async ev=>{
 const button=ev.currentTarget;
 button.disabled=true;
 $("connect-error").textContent="";
 try{await beginGoogle("/api/v2/auth/google/start")}
 catch(err){$("connect-error").textContent=err.message}
 finally{button.disabled=false}
});
$("forgot-password").addEventListener("click",()=>{
 $("forgot-form").reset();
 $("forgot-email").value=$("auth-email").value;
 $("forgot-status").textContent="";
 $("forgot-error").textContent="";
 $("connect-dialog").close();
 $("forgot-dialog").showModal();
});
$("forgot-form").addEventListener("submit",ev=>{
 ev.preventDefault();
 busy(ev.currentTarget,async()=>{
  $("forgot-error").textContent="";
  $("forgot-status").textContent="";
  await api("/api/v2/auth/forgot-password",{method:"POST",credential:"",body:{email:$("forgot-email").value}});
  $("forgot-status").textContent="If a verified account matches that email, you’ll receive a reset link.";
 },$("forgot-error"));
});
$("verification-sign-in").addEventListener("click",()=>{
 reopenVerificationAfterLogin=true;
 $("account-link-dialog").close();
 openConnect();
});
$("account-link-dialog").addEventListener("close",()=>$("account-link-form").reset());
$("account-link-form").addEventListener("submit",ev=>{
 ev.preventDefault();
 if(!accountLink)return;
 busy(ev.currentTarget,async()=>{
  const reset=accountLink.purpose==="reset";
  $("account-link-error").textContent="";
  const body={token:accountLink.token};
  if(reset){
   body.password=$("reset-password").value;
   if(body.password!==$("reset-confirmation").value)throw Error("The passwords must match.");
  }
  await api(reset?"/api/v2/auth/reset-password":"/api/v2/auth/email/verify",{method:"POST",credential:"",body});
  accountLink=null;
  $("account-link-dialog").close();
  if(reset){
   if(account){try{await applyIdentity(key)}catch{resetGuest()}}
   notice("Password reset. Sign in with your new password.");
  }else{
   await applyIdentity(key);
   navigate("settings");
   notice("Email verified. Password reset is now available for this account.");
  }
 },$("account-link-error"));
});
$("create-form").addEventListener("submit",ev=>{ev.preventDefault();const form=ev.currentTarget;busy(form,async()=>{
 $("create-error").textContent="";if(!key)throw Error("Connect first.");const credential=key;
 const row=await api("/experiments",{method:"POST",body:{experiment_id:$("exp-id").value.trim(),name:$("exp-name").value.trim(),description:$("exp-desc").value,control:$("exp-control").value.trim(),treatment:$("exp-treatment").value.trim(),primary_metric:$("exp-metric").value.trim(),treatment_allocation:Number($("exp-allocation").value)/100}});if(credential!==key)return;experiments.push(row);selected=row.experiment_id;form.reset();$("create-dialog").close();syncSelects();navigate("experiments");notice("Draft created. Launch it from the registry when ready.");
 },$("create-error"))});
$("experiment-table").addEventListener("click",async ev=>{
 const b=ev.target.closest("button");if(!b)return;
 if(b.dataset.report!==undefined){selected=b.dataset.report;$("experiment-select").value=selected;navigate("overview");return}
 if(!key||!b.dataset.transition)return;
 const status=b.dataset.transition, credential=key;if(status==="completed"&&!confirm("Complete this experiment? New data can no longer be recorded."))return;
 b.disabled=true;try{const row=await api("/experiments/"+enc(b.dataset.id)+"/status/"+enc(status),{method:"POST"});if(key!==credential)return;experiments=experiments.map(x=>x.experiment_id===row.experiment_id?row:x);syncSelects();notice("Experiment is now "+row.status+".")}catch(err){notice(err.message,true)}finally{b.disabled=false}
});
$("assign-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{const id=dataExperiment(),credential=key;const r=await api("/experiments/"+enc(id)+"/assign/"+enc($("assign-user").value.trim()),{method:"POST"});if(key!==credential)return;$("event-user").value=r.user_id;notice("Participant assigned to "+r.variant+".");})});
$("event-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{const id=dataExperiment(),credential=key;const r=await api("/events",{method:"POST",body:{event_id:$("event-id").value.trim(),experiment_id:id,user_id:$("event-user").value.trim(),event_type:$("event-type").value.trim(),value:Number($("event-value").value)}});if(key!==credential)return;notice("Event "+r.event_id+" saved (matching retries are idempotent).");$("event-id").value="";})});
$("csv-template").addEventListener("click",()=>download("variant-import-template.csv","user_id,event_id,event_type,value\r\nuser-001,event-001,conversion,1\r\nuser-002,,,\r\n"));
$("csv-file").addEventListener("change",()=>{const f=$("csv-file").files[0];$("file-preview").textContent=f?f.name+" · "+num(f.size)+" bytes":"No file selected"});
$("import-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{const id=dataExperiment(),credential=key,f=$("csv-file").files[0];if(!f||f.size>180000)throw Error("Choose a CSV file of at most 180 KB.");const csv=await f.text();if(key!==credential)return;const r=await api("/experiments/"+enc(id)+"/import",{method:"POST",body:{csv}});if(key!==credential)return;notice(num(r.rows)+" rows processed: "+num(r.assigned)+" new assignments, "+num(r.events)+" new events, "+num(r.duplicates)+" matching retries.");ev.target.reset();$("file-preview").textContent="No file selected";})});
$("planner-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{const r=await api("/planner",{method:"POST",credential:"",body:{baseline:Number($("base-rate").value)/100,mde:Number($("mde").value)/100,alpha:Number($("plan-confidence").value),power:Number($("power").value),allocation:Number($("allocation").value)/100}});$("planner-result").innerHTML='<div class="planner-total"><span>Total participants required</span><strong>'+num(r.total)+'</strong></div>'+line("Control participants",num(r.control))+line("Treatment participants",num(r.treatment))+line("Target conversion rate",pct(r.target))+line("Statistical power",pct(r.power))+'<p class="fine">Approximate fixed-horizon estimate. Predefine your hypothesis, analysis horizon and stopping rule; do not repeatedly test and stop on significance.</p>';
 $("planner-summary").textContent="Estimated participants: "+num(r.total)+" total, "+num(r.control)+" control, "+num(r.treatment)+" treatment.";
})});
function showStorageHealth(ok,title,detail){
 const state="health-dot "+(ok?"ok":"bad");
 $("health-dot").className=state;$("footer-health-dot").className=state;
 $("health-title").textContent=title;$("footer-health-title").textContent=title;$("health-detail").textContent=detail;
}
async function health(){try{const r=await api("/api/v2/health",{credential:""});showStorageHealth(true,r.storage==="postgresql"?"PostgreSQL online":r.storage==="sqlite"?"SQLite online":"Local demo online",r.schema_ready?"Schema verified":"Storage ready");}catch(err){showStorageHealth(false,"Storage unavailable","Check deployment settings");}}

function date(s){return s?new Date(s*1000).toLocaleString():"—"}
async function copyText(value){try{await navigator.clipboard.writeText(value);notice("Copied to clipboard.")}catch{notice("Copy the displayed value manually.",true)}}
const sampleCode="import { VariantClient } from './variant-sdk.mjs';\n\nconst variant = new VariantClient({\n  baseUrl: '"+location.origin+"',\n  apiKey: process.env.VARIANT_KEY\n});\n\nconst { variant: group } = await variant.assign('checkout-v2', 'visitor-42');\n\n// Serve the assigned experience, then record a real conversion.\nawait variant.track({ experimentId: 'checkout-v2', userId: 'visitor-42', eventId: 'order-42', eventType: 'conversion' });";
$("sdk-code").textContent=sampleCode;
$("copy-sdk").addEventListener("click",()=>copyText(sampleCode));$("copy-key").addEventListener("click",()=>copyText($("key-value").textContent));$("copy-invite").addEventListener("click",()=>copyText($("invite-value").textContent));$("hide-key").addEventListener("click",clearSecrets);
async function loadKeys(){const owner=key&&role==="owner";$("key-owner").classList.toggle("hidden",!owner);$("key-restricted").classList.toggle("hidden",!!owner);$("key-table").replaceChildren();if(!owner)return;const scope=key;
 try{const rows=await api("/api/v2/keys");if(scope!==key||view!=="integrations")return;$("key-table").innerHTML=rows.map(x=>'<tr><td>'+e(x.name)+'</td><td><code>'+e(x.prefix)+'…</code></td><td>'+e(x.revoked_at?"Revoked":"Active")+'</td><td>'+(x.revoked_at?"—":'<button class="btn secondary" data-revoke="'+e(x.id)+'">Revoke</button>')+'</td></tr>').join("")||'<tr><td colspan="4">No keys yet.</td></tr>'}catch(err){notice(err.message,true)}}
$("key-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{clearSecrets();const scope=key;const r=await api("/api/v2/keys",{method:"POST",body:{name:$("key-name").value}});if(scope!==key||view!=="integrations")return;$("key-value").textContent=r.key;$("key-secret").classList.remove("hidden");ev.target.reset();await loadKeys()})});
$("key-table").addEventListener("click",async ev=>{const b=ev.target.closest("[data-revoke]");if(!b||!confirm("Revoke this ingestion key? Requests using it will stop working."))return;try{await api("/api/v2/keys/"+enc(b.dataset.revoke),{method:"DELETE"});clearSecrets();await loadKeys();notice("Key revoked.")}catch(err){notice(err.message,true)}});
async function loadAdmin(){if(role!=="owner")return;const canEmail=accountEmailEnabled&&!!account?.email_verified;$("invite-email-field").classList.toggle("hidden",!canEmail);$("invite-email").disabled=!canEmail;if(!canEmail)$("invite-email").value="";const scope=key;try{const rows=await api("/api/v2/members"),logs=await api("/api/v2/audit");if(scope!==key||view!=="admin")return;$("member-table").innerHTML=rows.map(x=>'<tr><td>'+e(x.name)+'</td><td>'+e(x.email)+'</td><td>'+e(nice(x.role))+'</td><td>'+(x.role==="owner"?"—":'<button class="btn secondary" data-remove="'+e(x.id)+'">Remove</button>')+'</td></tr>').join("");$("admin-counts").innerHTML=line("Members",num(rows.length))+line("Editors",num(rows.filter(x=>x.role==="editor").length))+line("Viewers",num(rows.filter(x=>x.role==="viewer").length));$("audit-table").innerHTML=logs.map(x=>'<tr><td>'+e(x.action)+'</td><td>'+e(x.detail||"—")+'</td><td>'+e(date(x.created_at))+'</td></tr>').join("")||'<tr><td colspan="3">No changes yet.</td></tr>'}catch(err){notice(err.message,true)}}
$("invite-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{const email=$("invite-email").disabled?"":$("invite-email").value.trim();clearSecrets();const scope=key;const body={role:$("invite-role").value};if(email)body.email=email;const r=await api("/api/v2/invites",{method:"POST",body});if(scope!==key||view!=="admin")return;$("invite-value").textContent=r.code;$("invite-secret").classList.remove("hidden");$("invite-email").value="";if(email)notice("Invitation created. Email delivery requested; copy the code if needed.");await loadAdmin()})});
$("member-table").addEventListener("click",async ev=>{const b=ev.target.closest("[data-remove]");if(!b||!confirm("Remove this member from the workspace?"))return;try{await api("/api/v2/members/"+enc(b.dataset.remove),{method:"DELETE"});await loadAdmin();notice("Member removed.")}catch(err){notice(err.message,true)}});
async function loadSettings(){if(!account)return;$("account-email").textContent=account.name+" · "+account.email;
 renderAccountSecurity();$("platform-locked").classList.toggle("hidden",!!account.platform_admin);$("platform-summary").classList.toggle("hidden",!account.platform_admin);$("platform-summary").replaceChildren();if(account.platform_admin){try{const r=await api("/api/v2/admin/summary");if(!account?.platform_admin||view!=="settings")return;$("platform-summary").innerHTML='<div class="kpis">'+Object.entries(r).map(([k,v])=>stat(nice(k),num(v),"All workspaces","◎")).join("")+'</div>'}catch(err){notice(err.message,true)}}}
$("workspace-switch").addEventListener("change",async()=>{try{const wanted=$("workspace-switch").value;clearPrivate();await applyIdentity(wanted);navigate("overview");notice("Workspace switched.")}catch(err){notice(err.message,true)}});
$("workspace-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{const r=await api("/api/v2/workspaces",{method:"POST",body:{name:$("new-workspace-name").value}});ev.target.reset();await applyIdentity(r.id);navigate("overview");notice("Workspace created.")})});
$("join-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{const r=await api("/api/v2/workspaces/join",{method:"POST",body:{code:$("join-code").value}});ev.target.reset();await applyIdentity(r.workspace_id);navigate("overview");notice("Workspace joined.")})});
$("google-link-form").addEventListener("submit",ev=>{
 ev.preventDefault();
 busy(ev.currentTarget,async()=>{
  const password=$("google-link-password").value;
  $("google-link-password").value="";
  await beginGoogle("/api/v2/auth/google/link",{password});
 });
});
$("email-verification-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{
 await api("/api/v2/auth/email/resend",{method:"POST",credential:""});
 notice("Check your inbox for a verification link.");
})});
$("password-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{await api("/api/v2/auth/password",{method:"POST",body:{current:$("current-password").value,new:$("new-password").value}});ev.target.reset();notice("Password updated. Other sessions signed out.")})});
$("admin-claim-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{const code=$("admin-code").value;$("admin-code").value="";await api("/api/v2/admin/claim",{method:"POST",body:{code}});await applyIdentity(key);navigate("settings");notice("Platform administrator claimed.")})});
mode();syncSelects();loadReport();health();
api("/api/v2/auth/options",{credential:""}).then(options=>{
 googleEnabled=options.google_enabled;
 $("google-sign-in").classList.toggle("hidden",!googleEnabled);
 if(view==="settings")renderAccountSecurity();
}).catch(()=>{});
(async()=>{
 try{await applyIdentity();navigate(googleResult==="linked"?"settings":"overview")}catch{/* an anonymous visitor remains in demo mode */}
 if(Object.hasOwn(googleMessages,googleResult))notice(googleMessages[googleResult],!["signed-in","linked"].includes(googleResult));
 if(accountLink)showAccountLink();
})();

'''
