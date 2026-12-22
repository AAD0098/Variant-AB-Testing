"""Dashboard styles (bundled for FastAPI/Vercel)."""

CSS = r'''
/* Variant / signal console — no remote fonts, images, or animation libraries. */
:root {
  color-scheme: dark;
  font-family: Inter, "Segoe UI", system-ui, -apple-system, sans-serif;
  font-size: 14px; color: #edf0fa; background: #090b14;
  --bg: #090b14; --surface: #111421; --raised: #171b2b; --nav: #0d101b;
  --border: #282e42; --muted: #9ca6be; --text: #edf0fa;
  --brand: #a694ff; --violet: #927bff; --cyan: #55dce1;
  --green: #5ce1a9; --red: #ff93a2; --amber: #ffd28a;
  --ease: cubic-bezier(.2,.75,.25,1);
}
* { box-sizing: border-box; }
body { margin: 0; min-width: 280px; }
button,input,select,textarea { font: inherit; }
button,a,input,select,textarea { -webkit-tap-highlight-color: transparent; }
button { cursor: pointer; }
button:disabled { cursor: not-allowed; opacity: .48; }
a { color: inherit; text-decoration: none; }
button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible {
  outline: 2px solid var(--cyan); outline-offset: 3px;
}
::selection { color: #fff; background: #6250b4; }
.skip-link { position: fixed; z-index: 100; top: 8px; left: 8px; padding: 12px; border-radius: 8px; background: var(--surface); transform: translateY(-150%); }
.skip-link:focus { transform: none; }
.hidden { display: none !important; }
.muted,.fine { color: var(--muted); font-size: 12px; line-height: 1.65; }
.shell { display: grid; grid-template-columns: 248px minmax(0,1fr); min-height: 100vh; }
.sidebar {
  position: sticky; top: 0; height: 100vh; height: 100dvh; overflow-y: auto;
  display: flex; flex-direction: column; padding: 25px 16px 17px;
  background: linear-gradient(165deg,#141326 0%,var(--nav) 36%);
  border-right: 1px solid var(--border); color: var(--muted);
}
.brand,.auth-brand { display: flex; align-items: center; gap: 11px; color: #fff; font-weight: 760; font-size: 31px; letter-spacing: -1.8px; line-height: 1; }
.brand { padding: 0 8px; }
.brand small { display: block; color: #aca7cf; font-size: 9px; letter-spacing: 1.5px; font-weight: 650; margin-top: 7px; }
.brandmark { width: 42px; height: 42px; object-fit: contain; flex: none; border-radius: 10px; }
.branddot { color: var(--brand); }
.workspace { padding: 12px; margin: 29px 0 23px; border: 1px solid var(--border); border-radius: 12px; background: #19192c; display: flex; align-items: center; gap: 10px; }
.workspace-icon,.avatar { display: grid; place-items: center; flex: none; height: 34px; width: 34px; border-radius: 10px; color: #e5dcff; background: #382c66; border: 1px solid #51417d; font-weight: 750; }
.workspace-info,.profile>div,.system>div { min-width: 0; flex: 1; }
.workspace strong,.profile strong,.system strong { display: block; color: var(--text); font-size: 12px; overflow-wrap: anywhere; }
.workspace small,.profile small,.system small { display: block; font-size: 11px; color: var(--muted); margin-top: 4px; }
#workspace-switch { margin-top: 8px; padding: 5px; min-height: 32px; font-size: 11px; }
.navlabel { padding: 0 10px 7px; color: #959fb7; font: 650 10px/1.4 ui-monospace,SFMono-Regular,Consolas,monospace; letter-spacing: 1.2px; }
.navlabel.second { margin-top: 23px; }
.nav { position: relative; display: flex; align-items: center; gap: 11px; border: 1px solid transparent; background: transparent; margin: 2px 0; width: 100%; text-align: left; color: #aeb8ce; font-weight: 550; padding: 11px 10px; border-radius: 9px; transition: color .18s, background .18s, border-color .18s; }
.nav:hover { color: var(--text); background: #1c2033; }
.nav.active { color: #e6deff; background: linear-gradient(90deg,#312552,#211c3b); border-color: #493b72; }
.nav.active:before { content: ""; position: absolute; width: 3px; height: 20px; left: 0; border-radius: 3px; background: #b4a0ff; box-shadow: 0 0 12px #b4a0ff65; }
.navicon { display: grid; place-items: center; width: 22px; flex: none; color: #a59ccd; font-size: 18px; line-height: 1; }
.nav.active .navicon { color: #d5c9ff; }
.sidebar-bottom { margin-top: auto; padding-top: 26px; }
.system,.profile { display: flex; gap: 10px; align-items: center; padding: 12px 8px; }
.system { border-top: 1px solid var(--border); border-bottom: 1px solid var(--border); }
.health-dot,.dot { background: #8590ac; height: 8px; width: 8px; flex: none; border-radius: 50%; }
.health-dot.ok { background: var(--green); box-shadow: 0 0 0 4px #5ce1a918; }
.health-dot.bad { background: var(--red); box-shadow: 0 0 0 4px #ff93a218; }
.avatar { border-radius: 50%; }
.main { min-width: 0; background: radial-gradient(ellipse at 90% 0%,#19132c66 0%,transparent 42%); }
.topbar { position: sticky; top: 0; z-index: 11; min-height: 68px; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px clamp(18px,3vw,42px); border-bottom: 1px solid var(--border); background: #0d101bee; backdrop-filter: blur(18px); }
.crumb,.top-actions { display: flex; align-items: center; gap: 11px; font-size: 12px; color: var(--muted); }
.crumb strong { color: var(--text); font-weight: 650; }
.slash { color: #686f87; }
#mobile-menu { display:none; border: 1px solid var(--border); background: var(--surface); font-size: 18px; color: var(--text); width: 38px; height: 38px; border-radius: 9px; }
.menu-scrim { display: none; }
.chip { display: inline-flex; align-items: center; gap: 7px; border-radius: 999px; padding: 7px 10px; font-size: 11px; font-weight: 650; white-space: nowrap; border: 1px solid; }
.demo-chip { color: var(--amber); background: #30251b; border-color: #63482d; }
.live-chip { color: var(--green); background: #12302c; border-color: #235b4e; }
.dot { width: 6px; height: 6px; background: currentColor; }
.btn { display: inline-flex; align-items: center; justify-content: center; gap: 7px; border: 1px solid transparent; min-height: 40px; padding: 10px 15px; border-radius: 9px; font-size: 13px; line-height: 1.2; font-weight: 680; white-space: nowrap; transition: transform .2s var(--ease), background .2s, box-shadow .2s,border-color .2s; }
.btn:not(:disabled):active { transform: scale(.97); }
.btn.primary { background: linear-gradient(120deg,#c5b9ff,#a38dfd 60%,#9982f0); color: #1a1330; border-color: #c9bdff; box-shadow: 0 4px 20px #8e71fa30,inset 0 1px #ffffff40; }
.btn.primary:not(:disabled):hover { background: #d5caff; box-shadow: 0 6px 24px #a08cff55; transform: translateY(-2px); }
.btn.secondary { background: #1a1e30; color: #d7dff4; border-color: #343b52; }
.btn.secondary:not(:disabled):hover { border-color: #8476b6; background: #24273e; transform: translateY(-1px); }
.textbtn { border: 0; background: transparent; padding: 6px 3px; color: var(--brand); font-weight: 680; white-space: nowrap; }
.textbtn:hover { color: #e1d9ff; text-decoration: underline; }
main { max-width: 1536px; margin: 0 auto; padding: 25px clamp(18px,3vw,42px) 16px; }
.pagehead { position: relative; isolation: isolate; display: flex; align-items: flex-end; justify-content: space-between; gap: 15px; overflow: hidden; padding: 27px 27px 28px; margin-bottom: 19px; border: 1px solid #40365f; border-radius: 17px; background: linear-gradient(105deg,#17192d 10%,#211a39 70%,#131e33); }
.pagehead:before { content: ""; position: absolute; z-index: -1; inset: 0; background: linear-gradient(90deg,#17192d 12%,transparent 85%), repeating-linear-gradient(0deg,transparent,transparent 24px,#b5a5ff10 25px,#b5a5ff10 26px),repeating-linear-gradient(90deg,transparent,transparent 24px,#b5a5ff10 25px,#b5a5ff10 26px); }
.pagehead:after { content: ""; position: absolute; z-index: -1; right: -100px; top: -178px; width: 420px; height: 420px; border-radius: 50%; background: radial-gradient(circle,#77a9ff13 5%,#a48bff24 36%,transparent 69%); border: 1px solid #c5a9ff30; box-shadow: 0 0 0 30px #b5a5ff09,0 0 0 60px #b5a5ff08; animation: orbit-glow 4.5s ease-out both; pointer-events: none; }
@keyframes orbit-glow { from { transform: translate(35px,-20px); opacity: .45; } to { transform: none; opacity: 1; } }
.pagehead>div:first-child { min-width: 0; }
.eyebrow { color: #bdaeff; font: 650 10px/1.5 ui-monospace,SFMono-Regular,Consolas,monospace; letter-spacing: 1.4px; margin-bottom: 10px; }
h1 { margin: 0; font-size: clamp(27px,3vw,41px); line-height: 1.08; font-weight: 740; letter-spacing: -1.7px; }
h2 { margin: 0; font-size: 16px; font-weight: 680; letter-spacing: -.28px; }
p { margin: 7px 0 0; color: var(--muted); font-size: 13px; line-height: 1.6; }
.pagehead h1:focus:not(:focus-visible) { outline: none; }
.pagehead p { color: #bbc0dc; font-size: 14px; margin-top: 9px; }
.page-actions { display: flex; gap: 8px; padding-bottom: 2px; flex: none; }
.banner { display: flex; align-items: center; gap: 12px; color: #e1d9fb; font-size: 12px; padding: 11px 14px; margin-bottom: 19px; background: #19182d; border: 1px solid #393252; border-radius: 12px; line-height: 1.55; }
.banner div { flex: 1; }
.banner-icon { flex: none; color: var(--brand); font-size: 20px; }
.banner span:not(.banner-icon) { color: #b3b3ce; }
.banner.live { background: #10251f; border-color: #264d43; color: var(--green); }
.banner.live span:not(.banner-icon) { color: #b2d3c8; }
.selection { display: flex; align-items: flex-end; gap: 12px; margin: 0 0 18px; padding: 15px; background: #111421; border: 1px solid var(--border); border-radius: 13px; }
.selection>div:first-child { flex: 1; max-width: 450px; }
.selection-right { margin-left: auto; }
.selection label { color: #b3bdd2; font: 650 10px/1.5 ui-monospace,SFMono-Regular,Consolas,monospace; letter-spacing: 1px; }
label { display: block; color: #c8cfe1; font-weight: 600; font-size: 12px; margin-bottom: 6px; }
input,select,textarea { width: 100%; min-width: 0; color: var(--text); background: #0c0f1b; border: 1px solid #353d55; border-radius: 8px; padding: 10px 11px; transition: border-color .18s,box-shadow .18s; }
input::placeholder,textarea::placeholder { color: #838da3; }
input:not(:disabled):hover,select:not(:disabled):hover,textarea:not(:disabled):hover { border-color: #6e6598; }
input:focus,select:focus,textarea:focus { border-color: var(--brand); }
input:disabled,select:disabled { opacity: .65; }
input[type=file]::file-selector-button { color: var(--text); background: var(--raised); border: 1px solid var(--border); border-radius: 6px; padding: 5px 10px; margin-right: 10px; cursor: pointer; }
select { min-height: 40px; }
textarea { min-height: 84px; resize: vertical; }
.selection select { font-weight: 650; }
.selection #alpha { min-width: 145px; }
.panel,.kpi { background: linear-gradient(150deg,#171a29,#111421 70%); border: 1px solid var(--border); border-radius: 15px; box-shadow: 0 6px 25px #00000024; min-width: 0; }
.kpis { display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap: 13px; margin-bottom: 17px; }
.kpi { position: relative; padding: 16px; overflow: hidden; transition: border-color .2s,transform .2s var(--ease),box-shadow .2s; }
.kpi::before { content: ""; position: absolute; width: 90px; height: 1px; top: 0; left: 16px; background: linear-gradient(90deg,#c1b2ff,transparent); }
.kpi:nth-child(2)::before { background: linear-gradient(90deg,var(--cyan),transparent); }
.kpi:nth-child(3)::before { background: linear-gradient(90deg,var(--green),transparent); }
.kpi:hover { border-color: #66558d; transform: translateY(-3px); box-shadow: 0 12px 28px #07070b80; }
.kpi-title { display: flex; justify-content: space-between; align-items: center; gap: 6px; color: #b8c1d7; font-weight: 600; font-size: 12px; }
.mini-icon { display: grid; place-items: center; flex: none; width: 30px; height: 30px; border-radius: 8px; color: #c4b6ff; background: #2b2445; border: 1px solid #453767; font-size: 17px; }
.kpi:nth-child(2) .mini-icon { color: var(--cyan); background: #15313b; border-color: #285060; }
.kpi:nth-child(3) .mini-icon { color: var(--green); background: #15332c; border-color: #2a5548; }
.kpi-value { font-size: clamp(24px,2.5vw,34px); letter-spacing: -1.2px; font-weight: 740; line-height: 1.2; margin-top: 12px; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.kpi-sub { color: var(--muted); font-size: 11px; line-height: 1.5; margin-top: 7px; }
.positive { color: var(--green); } .negative { color: var(--red); }
.two-col { display: grid; grid-template-columns: minmax(0,1.55fr) minmax(0,1fr); gap: 16px; margin-bottom: 17px; }
.padded,.chart-panel,.decision-panel { padding: 21px; }
.panel-head { display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 18px 21px; border-bottom: 1px solid var(--border); }
.panel-head.plain { padding: 0 0 15px; border: none; }
.registry-filters { display: flex; flex-wrap: wrap; gap: 10px; min-width: 0; }
.registry-filters input { flex: 1 1 200px; }
.registry-filters select { flex: 1 1 140px; }
#registry-count { flex-basis: 100%; }
.chart-heading { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
.legend { display: flex; gap: 13px; flex-wrap: wrap; font-size: 11px; white-space: nowrap; color: var(--muted); margin-top: 3px; }
.legend i,.allocation-labels i { display:inline-block; width:8px;height:8px;border-radius:2px;margin-right:5px; }
.control-color { background: #58c8de; }
.treatment-color { background: #a58bff; }
.bar-group { margin-top: 22px; }
.bar-label { display: flex; justify-content: space-between; gap: 12px; font-size: 12px; font-weight: 620; margin-bottom: 8px; overflow-wrap: anywhere; }
.bar-label span { color: #bec6d9; }
.bar-label strong { font-variant-numeric: tabular-nums; }
.track { position: relative; height: 29px; overflow: hidden; border-radius: 6px; background: repeating-linear-gradient(90deg,#202538 0%,#202538 calc(25% - 1px),#354057 25%,#202538 25%); border: 1px solid #30384c; }
.bar { position: relative; height: 100%; border-radius: 5px; transform-origin: left; animation: bar-reveal .85s var(--ease) both; }
.bar.control-color { background: linear-gradient(90deg,#278baf,#61dce5); }
.bar.treatment-color { background: linear-gradient(90deg,#7358dc,#b9a3ff); animation-delay: 80ms; }
.bar:after { content:"";position:absolute;inset:0;background:linear-gradient(110deg,transparent 55%,#ffffff20 75%,transparent 95%); }
@keyframes bar-reveal { from { transform:scaleX(0); } to { transform:scaleX(1); } }
.scale { display: flex; justify-content: space-between; color: #a1aac0; font-size: 10px; margin-top: 8px; font-variant-numeric: tabular-nums; }
.bar-caption { margin-top: 15px; padding-top: 12px; border-top: 1px solid var(--border); display: flex; justify-content: space-between; gap: 10px; color: var(--muted); font-size: 11px; }
.allocation { padding-top: 17px; }
.allocation-title { display: flex; align-items: center; justify-content: space-between; gap: 10px; color: #c7cee3; font-size: 12px; font-weight: 600; }
.allocation-title span { color: var(--muted); font-weight: 400; }
.allocation-track { height: 8px; display: flex; overflow: hidden; border-radius: 999px; background: #282e42; margin-top: 10px; }
.allocation-track span { height: 100%; animation: bar-reveal .85s var(--ease) both; transform-origin: left; }
.allocation-labels { display: flex; justify-content: space-between; gap: 10px; font-size: 11px; color: var(--muted); margin-top: 8px; }
.decision-panel { display: flex; flex-direction: column; }
.decision-result { display: flex; align-items: center; gap: 11px; padding: 13px; margin: 19px 0 10px; color: var(--green); background: #10342b; border: 1px solid #28604d; border-radius: 10px; }
.decision-result.neutral { color: #c6bef1; background: #28243e; border-color: #50436e; }
.decision-result.warn { color: var(--amber); background: #35281c; border-color: #74502e; }
.decision-result strong { font-size: 15px; }
.decision-symbol { display: grid; place-items: center; flex:none; height: 30px; width: 30px; border: 1px solid currentColor; border-radius: 8px; font-size: 15px; }
.metricline { display: flex; justify-content: space-between; gap: 10px; padding: 12px 0; border-bottom: 1px solid var(--border); color: var(--muted); font-size: 12px; }
.metricline strong { color: var(--text); text-align: right; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.decision-panel .fine { margin-top: 13px; }
.table-wrap { overflow: auto; }
table { width: 100%; border-collapse: collapse; text-align: left; white-space: nowrap; font-size: 12px; font-variant-numeric: tabular-nums; }
th { padding: 12px 21px; color: #a9b2c8; background: #141827; font-size: 11px; font-weight: 650; border-bottom: 1px solid var(--border); }
td { padding: 15px 21px; color: #c5cfe3; border-bottom: 1px solid #252b40; }
td strong { color: var(--text); }
td small { display: block; color: var(--muted); margin-top: 5px; }
tbody tr:last-child td { border-bottom: none; }
tbody tr:hover { background: #1b2031; }
.state { display: inline-flex; align-items: center; gap: 6px; border: 1px solid #444b62; background: #262c3e; color: #c6cde0; padding: 5px 9px; border-radius: 999px; font-size: 11px; font-weight: 650; }
.state:before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.state.running { color: var(--green); background: #15342c; border-color: #2c614f; }
.state.completed { color: #c7baff; background: #2f2649; border-color: #514476; }
.state.paused { color: var(--amber); background: #362b20; border-color: #644e33; }
.empty { text-align: center; padding: 45px 18px; color: var(--muted); font-size: 14px; }
.empty strong { display: block; color: var(--text); margin-bottom: 9px; font-size: 16px; }
.empty .btn { margin-top: 16px; }
.notice { padding: 12px 15px; border-radius: 9px; background: #13322a; color: #8ef1c5; border: 1px solid #2f6854; margin-bottom: 16px; line-height: 1.5; }
.notice.bad { background: #3b202d; border-color: #78374b; color: #ffb0bd; }
.error { color: #ffb0bd; font-size: 12px; margin-top: 8px; }
.data-top { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 20px; margin-bottom: 16px; }
.data-top>div:last-child { min-width: 230px; }
.view form,dialog form { display: grid; gap: 9px; }
.view form { margin-top: 20px; }
.view form label,dialog form label { margin: 5px 0 0; }
.view form .btn { justify-self: start; margin-top: 8px; }
.form-row { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 12px; }
.form-row label { margin-bottom: 6px !important; }
.planner-grid { grid-template-columns: repeat(2,minmax(0,1fr)); }
.planner-result { margin-top: 20px; }
.planner-total { padding: 23px; background: linear-gradient(130deg,#2b2649,#172e3d); border: 1px solid #4b416d; color: #d7cbff; border-radius: 12px; animation: rise-in .4s var(--ease) both; }
.planner-total strong { display: block; margin-top: 6px; font-size: 42px; letter-spacing: -1.6px; font-variant-numeric: tabular-nums; }
.planner-total span { font-size: 12px; font-weight: 650; }
.dialog-head { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 12px; }
.dialog-head h2 { font-size: 24px; }
.close { align-self: flex-start; border: 1px solid var(--border); color: var(--text); background: var(--raised); width: 36px; height: 36px; border-radius: 8px; font-size: 22px; flex: none; }
.close:hover { border-color: var(--brand); }
.dialog-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 15px; }
dialog { border: 1px solid #4a405f; background: #151827; color: var(--text); width: min(530px,calc(100% - 28px)); max-height: 90vh; max-height: 90dvh; border-radius: 19px; padding: 25px; box-shadow: 0 25px 100px #0009,0 0 35px #a38dfd15; }
dialog[open] { animation: dialog-in .24s var(--ease) both; }
dialog::backdrop { background: #060711c9; backdrop-filter: blur(6px); }
@keyframes dialog-in { from { opacity: 0; transform:translateY(10px) scale(.98); } to { opacity:1;transform:none; } }
.auth-dialog { max-width: 450px; padding: 28px; }
.auth-brand { font-size: 27px; margin-bottom: 24px; }
.auth-tabs { display:flex; gap:4px; background:#0d101c; border:1px solid var(--border); padding:4px; border-radius:9px; margin:12px 0; }
.auth-tabs button { background:transparent; border:1px solid transparent; border-radius:6px; padding:9px; flex:1; color:var(--muted); font-weight:650; }
.auth-tabs button.active { background:#29243f; border-color:#493e67; color:#d8caff; }
.auth-submit { width:100%; margin-top:12px; }
/* Provider-branded sign-in: official Google artwork on a white surface. */
.btn.google-sign-in { width:100%; min-height:44px; gap:10px; padding:10px 12px; background:#fff; color:#1f1f1f; border-color:#747775; border-radius:8px; font:500 14px/20px "Google Sans", Arial, sans-serif; }
.btn.google-sign-in:not(:disabled):hover { background:#f2f2f2; border-color:#747775; }
.btn.google-sign-in .google-mark { display:block; flex:none; width:18px; height:18px; object-fit:contain; }
.auth-dialog input { min-height:43px; }
/* Footer keeps documentation and operational state within reach on every view. */
.app-footer { margin-top: 28px; color: var(--muted); font-size: 12px; border: 1px solid var(--border); border-radius: 15px; overflow: hidden; background: linear-gradient(120deg,#18172b,#111421 45%); }
.footer-main { display: grid; grid-template-columns:minmax(0,1.25fr) repeat(3,minmax(0,1fr)); gap: 22px; padding: 24px; }
.footer-brand { display: inline-flex; gap: 8px; align-items: center; font-size: 23px; font-weight: 760; letter-spacing: -1px; color: var(--text); }
.footer-brand img { object-fit: contain; width:30px; height:30px; border-radius:7px; }
.footer-identity p { font-size:12px; max-width: 220px; }
.footer-links,.footer-status { display:flex; flex-direction:column; align-items:flex-start; gap:9px; min-width:0; }
.footer-links strong,.footer-status strong { color:var(--text); font-size:12px; font-weight:680; }
.footer-links a,.footer-bottom a { color:#bbc6dd; transition:color .18s; }
.footer-links a:hover,.footer-bottom a:hover { color:var(--brand); text-decoration:underline; }
.footer-health { display:flex; gap:9px; align-items:center; color:#d9e3f4; overflow-wrap:anywhere; }
.footer-status small { font-size:11px; color: var(--muted); }
.footer-bottom { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; border-top:1px solid var(--border); padding:13px 24px; color:var(--muted); font-size:11px; }
@media(max-width:1100px) {
  .footer-main { grid-template-columns:repeat(2,minmax(0,1fr)); }
}
@media(max-width:460px) {
  .footer-main { padding:18px; gap:20px 12px; }
  .footer-identity { grid-column:1/-1; }
  .footer-status { grid-column:1/-1; border-top:1px solid var(--border); padding-top:15px; }
  .footer-bottom { padding:14px 18px; gap:10px; }
}
.view>.panel { margin-bottom:16px; }
.row-actions { display:flex; gap:6px; }
.row-actions .btn { padding:6px 9px; min-height:32px; font-size:11px; }
.inline-btn { display:inline-flex; margin-top:5px; }
.steps { padding-left:20px; color:#c1cadf; line-height:1.85; margin-bottom:18px; }
pre { padding:17px; border-radius:10px; background:#0b101b; border:1px solid #293a4d; color:#a5e5e9; overflow:auto; font-size:12px; line-height:1.65; white-space:pre-wrap; overflow-wrap:anywhere; }
.secret { padding:15px; background:#24203c; border:1px solid #554678; border-radius:10px; margin:16px 0; color:#e0d7ff; }
.secret code { display:block; overflow-wrap:anywhere; padding:10px 0; font-size:13px; }
.view form.compact-form { display:flex; align-items:flex-end; gap:12px; margin:14px 0; }
.compact-form>div { flex:1; min-width:0; }
.compact-form .btn { margin:0; }
#platform-summary .kpis { grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); }
#admin-counts { margin-top:18px; }
.view:not(.hidden) { animation: rise-in .32s var(--ease) backwards; }
#overview-content .kpi,#overview-content .panel { animation: rise-in .5s var(--ease) backwards; }
#overview-content .kpi:nth-child(2) { animation-delay:40ms; }
#overview-content .kpi:nth-child(3) { animation-delay:80ms; }
#overview-content .kpi:nth-child(4) { animation-delay:120ms; }
#overview-content .two-col>.panel { animation-delay:100ms; }
@keyframes rise-in { from { opacity:0; transform:translateY(8px); } to { opacity:1;transform:none; } }
.skeleton-report { position:relative; overflow:hidden; min-height:165px; padding:25px; }
.skeleton-line { height:15px; max-width:65%; border-radius:5px; background:#30364a; margin:15px 0; }
.skeleton-line.short { max-width:32%; height:10px; }
.skeleton-report::after { content:"";position:absolute;inset:0;background:linear-gradient(100deg,transparent 30%,#c3b6ff13 50%,transparent 70%);transform:translateX(-100%);animation:shimmer 1.5s infinite;pointer-events:none; }
@keyframes shimmer { to { transform:translateX(100%); } }

@media (max-width:1180px) {
  .shell { grid-template-columns:220px minmax(0,1fr); }
  .sidebar { padding-left:12px; padding-right:12px; }
  .pagehead { padding:23px; }
  .kpi { padding:13px; }
  .legend { gap:7px; }
}
@media (max-width:1000px) {
  .pagehead { align-items:flex-start; flex-direction:column; }
  .page-actions { padding-top:3px; }
  .kpis { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .two-col { grid-template-columns:1fr; }
}
@media (max-width:850px) {
  .shell { display:block; }
  .sidebar { display:none; position:fixed; z-index:20; width:min(285px,86vw); height:calc(100dvh - 68px); top:68px; box-shadow:16px 0 50px #0008; }
  .sidebar.open { display:flex; animation:menu-in .24s var(--ease) both; }
  .menu-scrim:not(.hidden) { display:block; position:fixed; z-index:19; inset:68px 0 0; border:none; background:#050610b5; }
  #mobile-menu { display:grid;place-items:center; }
  .pagehead { flex-direction:row; align-items:flex-end; }
  .planner-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
}
@keyframes menu-in { from { transform:translateX(-100%); } to { transform:translateX(0); } }
@media(max-width:620px) {
  .topbar { min-height:64px; padding:10px 12px; }
  .sidebar { top:64px;height:calc(100dvh - 64px); }
  .menu-scrim:not(.hidden) { top:64px; }
  .crumb>span,.crumb>strong { display:none; }
  .top-actions { gap:7px; }
  .top-actions #connect { max-width:180px; white-space:normal; text-align:center; }
  .btn { font-size:12px; padding:9px 12px; }
  .chip { font-size:10px; padding:6px 8px; }
  main { padding:16px 13px; }
  .banner { padding:12px; align-items:flex-start; gap:8px; flex-wrap:wrap; }
  .banner div { flex:1; }
  .banner .textbtn { margin-left:27px; }
  .pagehead { flex-direction:column; align-items:flex-start; padding:20px; }
  .pagehead h1 { font-size:32px; }
  .page-actions { width:100%; }
  .page-actions .btn { flex:1; }
  .selection { flex-wrap:wrap; gap:10px; padding:12px; }
  .selection>div:first-child { max-width:none; flex:1 0 100%; }
  .selection-right { margin-left:0; flex:1; min-width:0; }
  .selection #alpha { min-width:0; }
  .kpis { gap:9px; }
  .kpi { padding:12px; }
  .kpi-value { font-size:26px; }
  .kpi-title { font-size:11px; }
  .mini-icon { height:26px; width:26px; font-size:15px; }
  .panel-head { align-items:flex-start; flex-direction:column; padding:16px; }
  .registry-filters { width:100%; }
  .padded,.chart-panel,.decision-panel { padding:16px; }
  .chart-heading { flex-wrap:wrap; }
  .data-top { flex-direction:column; align-items:stretch; }
  .data-top>div:last-child { min-width:0; }
  .planner-grid { grid-template-columns:1fr; }
  .view form.compact-form { display:grid; }
  .auth-dialog { padding:22px; }
  .form-row { gap:8px; }

}
@media(max-width:350px) {
  .top-actions { gap:4px; }
  .top-actions #connect { max-width:125px; }
  .kpi-value { font-size:23px; }
  .mini-icon { display:none; }
}
@media(prefers-reduced-motion:reduce) {
  *,*::before,*::after { animation-duration:.01ms!important; animation-delay:0ms!important; animation-iteration-count:1!important; transition-duration:.01ms!important; scroll-behavior:auto!important; }
}
'''
