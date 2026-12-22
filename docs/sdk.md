# SDK and V2 API

[Repository overview](../README.md) · [Documentation index](README.md)

## Hosted dashboard and integration

1. Open the live dashboard and select **Sign in / Create account**, then **Create account**.
2. A personal workspace is created automatically. Create and launch an experiment.
3. Open **SDK & integrations** and create a server-side ingestion key; copy it
   once and place it in your server's secret environment variables.
4. Download [the JavaScript SDK](../sdk/variant-sdk.mjs) and integrate your own application.
5. Use **Workspace admin** to invite editors or viewers, remove members, and review an audit log.
6. Use **Account & settings** to create or join workspaces and change your password.

## JavaScript SDK (Node.js 18+)

### Try it locally

Start the [local server](../README.md#quickstart) and launch a fresh experiment with ID
`sdk-demo` and primary event `conversion`. In **SDK & integrations**, create a
server-side ingestion key for the same workspace. Set `VARIANT_KEY` in a
second terminal using your secret manager. From the repository root, run
[the example](../sdk/example.mjs) with Node.js 18+ (no npm install required).

```sh
node sdk/example.mjs sdk-demo
```

Replace `sdk-demo` with the ID of a running experiment whose primary event is
`conversion`. The example records a `conversion` event, so the report counts it
only when that event matches the experiment’s primary event. Run the command
twice and check **Overview**. The example reuses the same participant and event
IDs, so a fresh experiment still shows one participant and one conversion.

### Integrate with your server

Download `sdk/variant-sdk.mjs` or use the dashboard download action. The key is
only for a trusted server. Never put it in HTML, frontend bundles, a mobile app,
or a public Git repository. Use your own backend to serve browser variant
decisions and record validated conversions.

```js
import { VariantClient } from "./variant-sdk.mjs";
const variant = new VariantClient({
  baseUrl: "https://variant-ab-testing.vercel.app",
  apiKey: process.env.VARIANT_KEY
});
const { variant: group } = await variant.assign("checkout-v2", "visitor-42");
// Your application serves group A or B. After a real conversion:
await variant.track({
  experimentId: "checkout-v2",
  userId: "visitor-42",
  eventId: "order-42",
  eventType: "conversion"
});
```

Use a pseudonymous participant ID and a stable, unique event ID per experiment
for retries. The SDK uses HTTPS and rejects redirects. Both `assign()` and
`track()` time out after 10 seconds by default. To change the timeout, pass
`timeoutMs` to `new VariantClient`, for example `timeoutMs: 750` for 750 ms.
Use an integer from 1 to 2147483647 milliseconds. The SDK does not retry
automatically. If you retry a request, use the same identifiers.
Public SDK endpoints accept only ingestion credentials, not admin privileges.

## V2 API

| Method | Path | Access |
|---|---|---|
| GET | /api/v2/health | Public schema health |
| POST | /api/v2/auth/signup, /auth/login, /auth/logout | Same-origin auth |
| GET | /api/v2/me | Session |
| POST | /api/v2/auth/password | Session |
| POST | /api/v2/auth/email/resend, /api/v2/auth/email/verify | Session |
| POST | /api/v2/auth/forgot-password, /api/v2/auth/reset-password | Same-origin recovery |
| GET | /api/v2/auth/options | Public sign-in availability |
| POST | /api/v2/auth/google/start, /api/v2/auth/google/link | Same-origin sign-in / session and current password respectively |
| POST | /api/v2/workspaces, /workspaces/join | Session |
| GET/POST | /api/v2/experiments | Member / editor respectively |
| POST | /api/v2/experiments/{id}/status/{status} | Editor |
| POST | /api/v2/experiments/{id}/assign/{user_id} | Editor |
| POST | /api/v2/events, /experiments/{id}/import | Editor |
| GET | /api/v2/experiments/{id}/report | Member |
| GET/POST/DELETE | /api/v2/keys (DELETE uses /keys/{id}) | Owner |
| GET | /api/v2/members, /audit | Owner |
| POST | /api/v2/invites | Owner; optional email delivery requires verified address |
| DELETE | /api/v2/members/{id} | Owner |
| POST | /api/v2/sdk/assign, /sdk/track | Scoped bearer ingestion key |
| POST | /api/v2/admin/claim | Session + private one-time setup secret |
| GET | /api/v2/admin/summary | Platform administrator |

Session operations use an HttpOnly SameSite cookie (Secure on HTTPS), with
`X-Workspace-ID` for workspace routes and `X-Variant-Request: 1` for mutating
requests. No cross-origin session API is enabled. Passwords use salted PBKDF2
SHA-256 with 600,000 iterations. Session, invitation and ingestion credentials
are stored as hashes; keys are shown only once. A fixed-window database-backed
rate limit protects sign-up, login, sensitive actions and ingestion. Limits are
beta safeguards, not a replacement for infrastructure-level abuse protection.

**Platform operator setup:** Workspace owners automatically have the workspace
admin area. For global platform totals, configure a randomly generated
`VARIANT_ADMIN_SETUP_TOKEN` (32+ characters) as a private production environment
variable, redeploy, sign into your own account, and enter the token under
**Account & settings → Platform administration**. Only a single database-backed
claim is permitted; remove the token and redeploy after successful setup.
