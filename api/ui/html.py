"""Dashboard html (bundled for FastAPI/Vercel)."""

HTML = r'''<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Experiment management and statistical analysis for A/B tests.">
<meta name="theme-color" content="#090b14"><title>Variant 2.1 · Experimentation Platform</title>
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
<div class="panel padded"><h2>Required sample</h2><p id="planner-summary" role="status" aria-live="polite" aria-atomic="true">Approximation based on your planning inputs.</p><div id="planner-result" class="planner-result"><div class="empty">Set your inputs and calculate.</div></div></div></div></section>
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
<div class="footer-status"><strong>Storage status</strong><span class="footer-health"><span id="footer-health-dot" class="health-dot" aria-hidden="true"></span><span id="footer-health-title">Checking storage</span></span><small>Variant 2.1</small></div>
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
