"""Variant 2.0 dashboard, bundled for FastAPI serverless deployment."""

HTML = r'''<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Experiment management and statistical analysis for A/B tests.">
<meta name="theme-color" content="#090b14"><title>Variant 2.0 · Experimentation Platform</title>
<link rel="icon" type="image/png" sizes="480x480" href="/variant-logo.png">
<link rel="stylesheet" href="/dashboard.css"><script src="/dashboard.js" defer></script></head>
<body><a class="skip-link" href="#main-content">Skip to content</a><div class="shell">
<aside class="sidebar" id="sidebar">
<a href="/" class="brand"><img class="brandmark" src="/variant-logo.png" alt="" width="48" height="48"><span>variant<span class="branddot">.</span><small>EXPERIMENTATION LAB</small></span></a>
<div class="workspace"><span class="workspace-icon">V</span><div class="workspace-info"><strong id="workspace-label">Demo workspace</strong><small id="workspace-role">Read-only preview</small><select id="workspace-switch" class="hidden" aria-label="Switch workspace"></select></div></div>
<nav aria-label="Main navigation">
<div class="navlabel">WORKSPACE</div>
<button data-view="overview" class="nav active" aria-current="page"><span class="navicon" aria-hidden="true">◫</span>Overview</button>
<button data-view="experiments" class="nav"><span class="navicon" aria-hidden="true">◈</span>Experiments</button>
<button data-view="data" class="nav"><span class="navicon" aria-hidden="true">↥</span>Data ingestion</button>
<button data-view="planner" class="nav"><span class="navicon" aria-hidden="true">▦</span>Sample size planner</button>
<div class="navlabel second">DEVELOPER &amp; TEAM</div>
<button data-view="integrations" class="nav"><span class="navicon" aria-hidden="true">⌘</span>SDK &amp; integrations</button>
<button data-view="admin" id="admin-nav" class="nav hidden"><span class="navicon" aria-hidden="true">◈</span>Workspace admin</button>
<button data-view="settings" id="settings-nav" class="nav hidden"><span class="navicon" aria-hidden="true">⚙</span>Account &amp; settings</button>
<div class="navlabel second">RESOURCES</div>
<a class="nav" href="/docs" target="_blank" rel="noopener"><span class="navicon" aria-hidden="true">↗</span>API documentation</a>
<a class="nav" href="https://github.com/Arghyadevs/Variant-AB-Testing" target="_blank" rel="noopener"><span class="navicon" aria-hidden="true">⌘</span>Source repository</a>
</nav>
<div class="sidebar-bottom"><div class="system"><span id="health-dot" class="health-dot"></span><div><strong id="health-title">Checking storage</strong><small id="health-detail">Connecting to API</small></div></div>
<div class="profile"><span class="avatar" id="profile-avatar">V</span><div><strong id="profile-name">Guest explorer</strong><small id="mode-label">Demo workspace</small></div></div></div>
</aside>
<button id="menu-scrim" class="menu-scrim hidden" aria-label="Close navigation" tabindex="-1"></button>
<div class="main">
<header class="topbar"><div class="crumb"><button id="mobile-menu" aria-label="Toggle menu" aria-controls="sidebar" aria-expanded="false">☰</button><span>Workspace</span><span class="slash">/</span><strong id="crumb">Overview</strong></div><div class="top-actions"><span id="mode-pill" class="chip demo-chip"><span class="dot"></span> Demo mode</span><button class="btn secondary" id="connect">Sign in / Create account</button></div></header>
<main id="main-content">
<div id="banner" class="banner"><span class="banner-icon">ⓘ</span><div><strong>Explore with sample data</strong><span id="banner-copy"> This read-only demo uses synthetic experiment results. Create a free account to run your own experiments.</span></div><button id="banner-connect" class="textbtn">Get started ↗</button></div>
<div class="pagehead"><div><div id="section-label" class="eyebrow">EXPERIMENT INTELLIGENCE</div><h1 id="page-title" tabindex="-1">Experiment overview</h1><p id="page-subtitle">Measure what matters. Make decisions with confidence.</p></div><div class="page-actions"><button class="btn secondary" id="refresh">↻ Refresh</button><button class="btn primary" id="new-experiment">＋ New experiment</button></div></div>
<div id="status" class="notice hidden" role="status" aria-live="polite"></div>
<section id="overview" class="view">
<div class="selection"><div><label for="experiment-select">EXPERIMENT</label><select id="experiment-select" aria-label="Choose experiment"></select></div><div class="selection-right"><label for="alpha">CONFIDENCE</label><select id="alpha"><option value=".05">95% confidence</option><option value=".01">99% confidence</option><option value=".1">90% confidence</option></select></div><button id="export" class="btn secondary" disabled>↓ Export CSV</button></div>
<div id="overview-content" aria-busy="true"><div class="panel skeleton-report"><div role="status">Loading experiment results…</div><div class="skeleton-line"></div><div class="skeleton-line short"></div></div></div>
</section>
<section id="experiments" class="view hidden">
<div class="panel"><div class="panel-head"><div><h2>Experiment registry</h2><p>Review configurations and manage the experiment lifecycle.</p></div>
<div class="registry-filters"><input id="search" type="search" aria-label="Search experiments" placeholder="Search experiments…">
<select id="status-filter" aria-label="Filter experiments by status">
<option value="">All statuses</option><option value="draft">Draft</option>
<option value="running">Running</option><option value="paused">Paused</option>
<option value="completed">Completed</option>
</select><span id="registry-count" class="muted" role="status" aria-live="polite"></span></div></div><div class="table-wrap"><table><thead><tr><th>Experiment</th><th>Primary metric</th><th>Traffic to B</th><th>Status</th><th>Action</th></tr></thead><tbody id="experiment-table"></tbody></table></div></div>
</section>
<section id="data" class="view hidden">
<div class="panel data-top"><div><h2>Collect experiment data</h2><p>Choose a running experiment. Assignment is deterministic and events are deduplicated.</p>
<p id="data-empty" class="hidden" role="status">No running experiments. Launch a draft or resume a paused experiment in <strong>Experiments</strong>.</p></div><div><label for="data-select">Experiment</label><select id="data-select"></select></div></div>
<div class="two-col"><div class="panel padded"><h2>Assign a participant</h2><p>Use a pseudonymous user ID, not personal information.</p><form id="assign-form"><label for="assign-user">User ID</label><input id="assign-user" required maxlength="200" placeholder="user-001"><button class="btn primary" disabled>Assign user</button></form></div>
<div class="panel padded"><h2>Record an event</h2><p>Record an event for an assigned participant.</p><form id="event-form"><label for="event-user">User ID</label><input id="event-user" required maxlength="200" placeholder="user-001"><label for="event-id">Event ID (unique)</label><input id="event-id" required maxlength="200" placeholder="event-001"><label for="event-type">Event type</label><input id="event-type" required maxlength="200" value="conversion"><label for="event-value">Value</label><input id="event-value" type="number" min="0" step="any" value="1" required><button class="btn primary" disabled>Record event</button></form></div></div>
<div class="panel padded"><div class="panel-head plain"><div><h2>Import CSV batch</h2><p>Up to 500 rows per upload. Blank event ID and event type create assignment-only rows. Conflicts roll back the entire batch.</p></div><button id="csv-template" class="btn secondary">↓ CSV template</button></div><form id="import-form"><label for="csv-file">Choose CSV file (max 180 KB)</label><input id="csv-file" type="file" accept=".csv,text/csv" required><div id="file-preview" class="muted">No file selected</div><button class="btn primary" disabled>Import and assign</button></form></div>
</section>
<section id="planner" class="view hidden"><div class="two-col planner-grid"><div class="panel padded"><h2>Plan your experiment</h2><p>Estimate the minimum sample for a fixed-horizon, two-sided conversion test.</p><form id="planner-form"><label for="base-rate">Baseline conversion rate (%)</label><input id="base-rate" type="number" min=".01" max="99.99" step=".01" value="10" required><label for="mde">Minimum detectable absolute lift (percentage points)</label><input id="mde" type="number" min=".01" max="99" step=".01" value="2" required><div class="form-row"><div><label for="plan-confidence">Confidence</label><select id="plan-confidence"><option value=".05">95%</option><option value=".01">99%</option><option value=".1">90%</option></select></div><div><label for="power">Statistical power</label><select id="power"><option value=".8">80%</option><option value=".9">90%</option><option value=".95">95%</option></select></div></div><label for="allocation">Treatment traffic (%)</label><input id="allocation" type="number" value="50" min="5" max="95" required><button class="btn primary">Calculate sample size</button></form></div>
<div class="panel padded"><h2>Required sample</h2><p>Approximation based on your planning inputs.</p><div id="planner-result" class="planner-result"><div class="empty">Set your inputs and calculate.</div></div></div></div></section>
<section id="integrations" class="view hidden">
<div class="two-col"><article class="panel padded"><div class="eyebrow">SERVER-SIDE SDK</div><h2>Connect your product</h2><p>Install the JavaScript module on a trusted server. Keep the ingestion key out of browser code.</p><ol class="steps"><li>Create a workspace and launch an experiment.</li><li>Generate a workspace-scoped ingestion key below.</li><li>Use the same pseudonymous participant ID for assignment and conversion events.</li></ol><a class="btn primary inline-btn" href="/variant-sdk.mjs" download>↓ Download JavaScript SDK</a> <a class="btn secondary inline-btn" href="/docs" target="_blank" rel="noopener">API reference ↗</a></article>
<article class="panel padded"><h2>Quick start</h2><p>Node.js 18+ or another server runtime with fetch.</p><pre id="sdk-code"></pre><button class="btn secondary" id="copy-sdk">Copy example</button></article></div>
<article class="panel padded" id="key-panel"><h2>Ingestion keys</h2><p>Workspace owners can issue and revoke keys. Keys can only assign participants and record events in this workspace.</p><div id="key-restricted" class="empty">Sign in as a workspace owner to manage keys.</div><div id="key-owner" class="hidden"><form id="key-form" class="compact-form"><div><label for="key-name">Key name</label><input id="key-name" required maxlength="80" placeholder="Production server"></div><button class="btn primary">Create key</button></form><div id="key-secret" class="secret hidden"><strong>Copy this key now. It will not be shown again.</strong><code id="key-value"></code><button id="copy-key" type="button" class="btn secondary">Copy key</button><button id="hide-key" type="button" class="btn secondary">Hide</button></div><div class="table-wrap"><table><thead><tr><th>Name</th><th>Prefix</th><th>Status</th><th>Action</th></tr></thead><tbody id="key-table"></tbody></table></div></div></article>
</section>
<section id="admin" class="view hidden">
<div class="two-col"><article class="panel padded"><h2>Invite a teammate</h2><p>Generate a single-use invite code valid for 24 hours. Share privately, or optionally send it by email.</p><form id="invite-form"><label for="invite-role">Role</label><select id="invite-role"><option value="editor">Editor — manage experiments</option><option value="viewer">Viewer — read reports</option></select><div id="invite-email-field" class="hidden"><label for="invite-email">Recipient email (optional)</label><input id="invite-email" type="email" maxlength="254" placeholder="teammate@example.com"><p class="fine">Leave blank to generate a code to share privately.</p></div><button class="btn primary">Generate invitation</button></form><div class="secret hidden" id="invite-secret"><strong>Share this one-time code</strong><code id="invite-value"></code><button type="button" class="btn secondary" id="copy-invite">Copy code</button></div></article><article class="panel padded"><h2>Workspace access</h2><p>Owners administer workspace members and integration keys. Editors manage experiments; viewers can read results.</p><div id="admin-counts"></div></article></div>
<article class="panel"><div class="panel-head"><div><h2>Team members</h2><p>Review access and remove members when needed.</p></div></div><div class="table-wrap"><table><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Action</th></tr></thead><tbody id="member-table"></tbody></table></div></article>
<article class="panel"><div class="panel-head"><div><h2>Recent audit activity</h2><p>Workspace changes, invitations, key rotation and imports.</p></div></div><div class="table-wrap"><table><thead><tr><th>Action</th><th>Detail</th><th>Time</th></tr></thead><tbody id="audit-table"></tbody></table></div></article>
</section>
<section id="settings" class="view hidden">
<div class="two-col"><article class="panel padded"><h2>Account</h2><p id="account-email"></p><p id="email-verification-status" class="fine"></p>
<form id="email-verification-form" class="hidden"><button class="btn">Send verification email</button></form>
<form id="password-form"><label for="current-password">Current password</label><input type="password" autocomplete="current-password" id="current-password" required maxlength="256"><label for="new-password">New password (12+ characters)</label><input type="password" autocomplete="new-password" id="new-password" minlength="12" maxlength="256" required><button class="btn primary">Change password</button></form>
<p id="google-link-status" class="fine hidden"></p>
<form id="google-link-form" class="hidden">
<label for="google-link-password">Current password to link Google</label>
<input type="password" autocomplete="current-password" id="google-link-password" maxlength="256" required>
<button class="btn">Link Google account</button>
</form></article>
<article class="panel padded"><h2>Workspaces</h2><p>Create a separate workspace or join a team with an invitation.</p><form id="workspace-form"><label for="new-workspace-name">New workspace name</label><input id="new-workspace-name" maxlength="80" required placeholder="Product analytics"><button class="btn primary">Create workspace</button></form><form id="join-form"><label for="join-code">Invitation code</label><input id="join-code" autocomplete="off" required maxlength="150"><button class="btn secondary">Join workspace</button></form></article></div>
<article class="panel padded"><h2>Platform administration</h2><div id="platform-locked"><p>Reserved for the deployment owner. Set a private <code>VARIANT_ADMIN_SETUP_TOKEN</code> in Vercel and redeploy before claiming the one-time platform role.</p><form id="admin-claim-form" class="compact-form"><div><label for="admin-code">Private setup code</label><input id="admin-code" type="password" autocomplete="off" required minlength="32" maxlength="150"></div><button class="btn secondary">Claim administrator</button></form></div><div id="platform-summary" class="hidden"></div></article>
</section>
<footer class="app-footer" aria-label="Variant footer">
<div class="footer-main">
<div class="footer-identity"><a href="/" class="footer-brand"><img src="/variant-logo.png" alt="" width="30" height="30"><span>variant<span class="branddot">.</span></span></a><p>Open-source A/B experimentation.</p></div>
<div class="footer-links"><strong>Developers</strong><a href="/docs" target="_blank" rel="noopener">API documentation ↗</a><a href="/variant-sdk.mjs" download>Download SDK ↓</a></div>
<div class="footer-links"><strong>Project</strong><a href="https://github.com/Arghyadevs/Variant-AB-Testing" target="_blank" rel="noopener">GitHub repository ↗</a><a href="https://github.com/Arghyadevs/Variant-AB-Testing/blob/main/SECURITY.md" target="_blank" rel="noopener">Security policy ↗</a></div>
<div class="footer-status"><strong>Storage status</strong><span class="footer-health"><span id="footer-health-dot" class="health-dot" aria-hidden="true"></span><span id="footer-health-title">Checking storage</span></span><small>Variant 2.0</small></div>
</div>
<div class="footer-bottom"><span>© 2026 <a href="https://github.com/Arghyadevs" target="_blank" rel="noopener">Arghyadip Pakhira</a></span><a href="https://github.com/Arghyadevs/Variant-AB-Testing/blob/main/LICENSE" target="_blank" rel="noopener">MIT License</a><span>Fixed-horizon analysis</span></div>
</footer>
</main></div></div>
<dialog id="connect-dialog" class="auth-dialog"><div class="auth-brand"><img class="brandmark" src="/variant-logo.png" alt="" width="48" height="48"><span>variant<span class="branddot">.</span></span></div><form id="connect-form"><div class="dialog-head"><div><h2 id="auth-title">Welcome back</h2><p id="auth-subtitle">Sign in to your private experimentation workspace.</p></div><button type="button" class="close" data-close="connect-dialog" aria-label="Close">×</button></div><div class="auth-tabs"><button type="button" id="auth-login" class="active">Sign in</button><button type="button" id="auth-signup">Create account</button></div><div id="auth-name-wrap" class="hidden"><label for="auth-name">Your name</label><input id="auth-name" autocomplete="name" maxlength="80"></div><label for="auth-email">Email address</label><input type="email" id="auth-email" autocomplete="email" maxlength="254" required placeholder="you@example.com"><label for="auth-password">Password</label><input type="password" id="auth-password" autocomplete="current-password" maxlength="256" required><p class="fine" id="auth-note">Your workspace is isolated from other users. Use a unique password.</p><button class="btn primary auth-submit" id="auth-submit">Sign in</button><button type="button" id="forgot-password" class="btn">Forgot password?</button><button type="button" id="google-sign-in" class="btn google-sign-in hidden"><img src="/google-g.png" class="google-mark" alt="" width="18" height="18"><span>Sign in with Google</span></button><div id="connect-error" role="alert" class="error"></div></form></dialog>
<dialog id="forgot-dialog" class="auth-dialog" aria-labelledby="forgot-title">
<form id="forgot-form">
<div class="dialog-head"><div><h2 id="forgot-title">Forgot your password?</h2><p>Enter the email address for your Variant account.</p></div><button type="button" class="close" data-close="forgot-dialog" aria-label="Close">×</button></div>
<label for="forgot-email">Email address</label><input type="email" id="forgot-email" autocomplete="email" maxlength="254" required>
<button class="btn primary">Send reset link</button><div id="forgot-status" role="status"></div><div id="forgot-error" class="error" role="alert"></div>
</form></dialog>
<dialog id="account-link-dialog" class="auth-dialog" aria-labelledby="account-link-title">
<form id="account-link-form">
<div class="dialog-head"><div><h2 id="account-link-title"></h2><p id="account-link-description"></p></div><button type="button" class="close" data-close="account-link-dialog" aria-label="Close">×</button></div>
<div id="reset-fields" class="hidden">
<label for="reset-password">New password (12+ characters)</label><input type="password" autocomplete="new-password" id="reset-password" minlength="12" maxlength="256">
<label for="reset-confirmation">Confirm new password</label><input type="password" autocomplete="new-password" id="reset-confirmation" minlength="12" maxlength="256">
</div>
<button type="button" class="btn primary hidden" id="verification-sign-in">Sign in</button>
<button class="btn primary" id="account-link-submit"></button>
<div id="account-link-error" class="error" role="alert"></div>
</form></dialog>
<dialog id="create-dialog"><form id="create-form"><div class="dialog-head"><div><h2>New experiment</h2><p>Start with a draft. Launch when your setup is ready.</p></div><button type="button" class="close" data-close="create-dialog" aria-label="Close">×</button></div><label for="exp-name">Experiment name</label><input id="exp-name" maxlength="250" required placeholder="Checkout button redesign"><label for="exp-id">Experiment ID</label><input id="exp-id" maxlength="96" pattern="[A-Za-z0-9_\-]+" required placeholder="checkout-v2"><label for="exp-desc">Hypothesis / description</label><textarea id="exp-desc" maxlength="2000" placeholder="What do you expect to improve?"></textarea><div class="form-row"><div><label for="exp-control">Control (A)</label><input id="exp-control" maxlength="200" required value="control"></div><div><label for="exp-treatment">Treatment (B)</label><input id="exp-treatment" maxlength="200" required value="treatment"></div></div><div class="form-row"><div><label for="exp-metric">Primary event</label><input id="exp-metric" required maxlength="200" value="conversion"></div><div><label for="exp-allocation">Treatment traffic (%)</label><input id="exp-allocation" type="number" min="1" max="99" required value="50"></div></div><div class="dialog-actions"><button type="button" class="btn secondary" data-close="create-dialog">Cancel</button><button class="btn primary">Create draft</button></div><div id="create-error" role="alert" class="error"></div></form></dialog>
</body></html>'''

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
$("planner-form").addEventListener("submit",ev=>{ev.preventDefault();busy(ev.currentTarget,async()=>{const r=await api("/planner",{method:"POST",credential:"",body:{baseline:Number($("base-rate").value)/100,mde:Number($("mde").value)/100,alpha:Number($("plan-confidence").value),power:Number($("power").value),allocation:Number($("allocation").value)/100}});$("planner-result").innerHTML='<div class="planner-total"><span>Total participants required</span><strong>'+num(r.total)+'</strong></div>'+line("Control participants",num(r.control))+line("Treatment participants",num(r.treatment))+line("Target conversion rate",pct(r.target))+line("Statistical power",pct(r.power))+'<p class="fine">Approximate fixed-horizon estimate. Predefine your hypothesis, analysis horizon and stopping rule; do not repeatedly test and stop on significance.</p>';})});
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

