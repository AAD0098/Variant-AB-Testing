# Authentication and transactional email

[Repository overview](../README.md) · [Documentation index](README.md)

## Email verification and password reset

Set `VARIANT_PUBLIC_URL` to your dashboard’s HTTPS origin and `VARIANT_EMAIL_FROM`
to a sender authorized by your mail provider, for example
`accounts@example.com` (automatically displayed as Variant) or
`Variant <accounts@example.com>`. HTTP is allowed for local loopback
testing. Choose one delivery method.

- Set `VARIANT_RESEND_API_KEY` to use Resend over HTTPS. On Vercel, add the
  values as private environment variables and redeploy.
- For self-hosted SMTP, set `VARIANT_SMTP_HOST` and, if necessary,
  `VARIANT_SMTP_PORT` (defaults to 465). The relay must support implicit TLS.
  Set both `VARIANT_SMTP_USER` and `VARIANT_SMTP_PASSWORD` if it requires login.
  Docker Compose reads these settings from the project's `.env`.

Variant renders version-controlled, responsive HTML emails using its own
`/variant-logo.png` asset and a plain-text alternative on both transports.
See the real rendered password-reset email in
[desktop](screenshots/email-reset-desktop.png) and
[mobile](screenshots/email-reset-mobile.png) previews (synthetic test data).
No external font or tracking pixel is included by the application. In Resend,
verify your sending domain, use a sending-enabled API key, and **turn off both
open and click tracking** for transactional mail. Do not enable link rewriting
on any other mail relay; account links contain private, single-use credentials.
The configured public origin determines every logo and action URL, not request
headers. The logo may be hidden by recipients' image-blocking settings, but the
email still contains readable brand text and usable actions.

| Email | Trigger |
|---|---|
| Verify email | Password signup or manual verification resend |
| Welcome | First successful email verification or new Google sign-up |
| Reset password | Forgot password for a verified password account |
| Password changed | Successful reset or authenticated password change for a verified address |
| Workspace invitation | Verified workspace owner explicitly enters a recipient when creating an invite |

Under **Workspace admin → Invite a teammate**, verified owners with a
configured mail provider can optionally enter one recipient email address.
The existing 24-hour, one-use code is still returned for private manual sharing;
it is a bearer credential, not bound to an email address. The code is included
in the email rather than a URL and must be kept private. Email invitations
are limited to five requests per owner and three requests per recipient
per hour. Blank recipient fields preserve the non-email invitation workflow.

Delivery is best-effort and performed after the account action. An accepted
reset request or created invitation does not guarantee inbox delivery. Check
Resend's delivery logs and the recipient's inbox/spam folder. Background
failures are logged without recipient addresses, recovery tokens, or API keys.

New accounts
receive a verification link when mail is configured. Existing users can sign
in and choose **Send verification email** under **Account & settings**. Open
the verification link and confirm it while signed in to the same account.
Existing workspaces and local email/password sign-in continue to work on
installations without a mail provider.

**Forgot password?** sends a link only for a verified address. Links expire
after 30 minutes for password reset and 24 hours for verification. Variant
stores only link token digests. Completing a reset invalidates outstanding
reset links and signs that account out of all existing sessions.

Do not send personal or sensitive information as event identifiers.

## Sign in with Google

Create a Google OAuth client with application type **Web application** and
add your exact redirect URI as shown below. Configure the consent screen
and add test users if the Google OAuth app is in testing mode.

Set `VARIANT_GOOGLE_CLIENT_ID` and `VARIANT_GOOGLE_CLIENT_SECRET` privately on
Vercel and redeploy, or place them in the local `.env` for Docker Compose.
Keep separate credentials and redirect URIs for different deployment origins.
For development you can register a loopback HTTP callback such as
`http://127.0.0.1:8000/api/v2/auth/google/callback`. Start sign-in from the
same origin that you registered. Email/password sign-in works without Google
configuration.

- New Google users can select **Sign in with Google** to create a workspace.
  Google-only accounts sign in through Google and recover access there.
- Existing users sign in with their Variant password and open
  **Account & settings → Link Google account**. They confirm their current
  password and choose the Google account to link. This preserves their
  Variant account, workspace memberships and password sign-in.
- Variant uses Google’s stable account identifier and never links identities
  just because the email addresses match. Requests use a one-time browser-bound
  state, PKCE and an OpenID Connect nonce. Variant does not store Google access
  or refresh tokens.

#### Troubleshoot sign-in on a custom domain

For a dashboard at `https://variant.example.com`, check these two settings:

| Where | Value |
| --- | --- |
| Vercel project → Settings → Environment Variables → Production → `VARIANT_PUBLIC_URL` | `https://variant.example.com` (origin only) |
| Google OAuth web client → Authorized redirect URIs | `https://variant.example.com/api/v2/auth/google/callback` |

Set `VARIANT_GOOGLE_CLIENT_ID` and `VARIANT_GOOGLE_CLIENT_SECRET` for the same
client in Production. Redeploy Production after changing any of the three
variables.

Open `https://variant.example.com/api/v2/auth/options` in your browser
(`GET /api/v2/auth/options`). A response of `{"google_enabled": true}` means
Variant accepted the origin and found both client settings. To verify Google
accepts them, complete a sign-in from the custom domain.

- **Button missing** — If the request returns `false` for `google_enabled`,
  check for missing or blank client settings and a public URL with a path
  such as `/dashboard`. If the request fails, check that the domain serves
  the deployed API.
- **“Start Google sign-in from the configured dashboard URL”** — Compare the
  browser's scheme, host and port with `VARIANT_PUBLIC_URL`. Open the custom
  domain directly if you still have the old hosting URL bookmarked.
- **Google reports `redirect_uri_mismatch`** — Find the web client matching
  the deployed client ID. Check its full callback against the table, including
  the scheme, host and path, with no trailing slash.
