# Deployment guide

Start with a private GitHub repository and keep delivery disabled through the preview. Use one durable database per LinkedIn profile. No secrets are included in this distribution.

## 1. Upload the project

Extract the ZIP. Open a terminal inside the directory that contains `README.md` and `.github`. Create an empty private GitHub repository. Include hidden workflow files when uploading. With Git and an authenticated GitHub CLI, an alternative to creating the empty remote by hand is to run these commands once.

```sh
git init -b main
git add .github .gitignore .env.example src tests docs README.md DEPLOYMENT.md pyproject.toml requirements.txt
git diff --cached --stat
git commit -m "Add daily cloud and cybersecurity intelligence worker"
gh repo create daily-security-intelligence --private --source=. --remote=origin --push
```

If the remote already exists, use `git remote add origin YOUR_REPOSITORY_URL` and `git push -u origin main` instead of `gh repo create`. Make sure your GitHub credentials can update workflows. Protect the default branch and review changes that touch credentials, workflows and dependencies.

In **Settings → Environments**, create `intelligence` and restrict deployments to the protected default branch. Required reviewers will pause unattended runs. The scheduled worker checks the default branch and uses read-only repository permissions. The offline test workflow has no production secrets. Configure Actions billing and alerts for the expected runner usage.

## 2. Provision state and OpenAI

1. Create a dedicated persistent PostgreSQL database on a managed service, with automated backups and a role restricted to this database and its application schema. Grant connect, schema usage, creation of application tables and read/write access to those tables. Use a direct or session-compatible connection with a published hostname, trusted TLS chain and network access from your runner. Prefer a private runner or controlled egress if network allowlisting is required.
2. Store the full percent-encoded PostgreSQL URI as `DATABASE_URL`. Use the `postgresql://` scheme and a hostname, for example `postgresql://ROLE:PERCENT_ENCODED_PASSWORD@HOST:5432/DATABASE`. The client requires hostname verification and system trust for remote connections. Do not disable TLS. Tables initialize on first run. Avoid a pool with aggressive idle-transaction timeouts during validation.
3. Create a dedicated OpenAI project, grant access to the Responses API and the configured model, and put a restricted project key in `OPENAI_API_KEY`. Start with a small budget alert in the provider dashboard. Never put any credential in a workflow YAML file or pasted chat message.

## 3. Configure the GitHub environment

Use **Settings → Environments → intelligence**. Put secrets under environment secrets and non-sensitive switches under environment variables. Keep local values only in a private `.env` copied from the template. On POSIX systems use `chmod 600 .env`.

| Secret | Required for | Value |
| --- | --- | --- |
| `DATABASE_URL` | Scheduled and manual processing | Durable PostgreSQL URI |
| `OPENAI_API_KEY` | Analysis | Project API key |
| `GMAIL_ADDRESS` | Notifications | Personal Gmail address that sends and receives notifications |
| `GMAIL_APP_PASSWORD` | Notifications | A dedicated Google app password. Keep the normal account password private. |
| `LINKEDIN_ACCESS_TOKEN` | Automatic posting | Authorized member access token |
| `LINKEDIN_PERSON_ID` | Automatic posting | Member ID from the same app and member, without the URN prefix |

| Variable | Default | Purpose |
| --- | --- | --- |
| `DRY_RUN` | `true` | Suppress LinkedIn and email even if automatic publishing is set |
| `AUTO_PUBLISH` | `false` | Permit one API attempt only when dry mode is also off |
| `FIRST_LIVE_DAY` | empty | Earliest live date in Chicago, YYYY-MM-DD. Set to tomorrow to prevent catch-up tonight. |
| `EXPECTED_LINKEDIN_NAME` | empty | Required for posting in Actions. Verify this name and the saved subject using the Verify LinkedIn identity workflow. |
| `EMAIL_ENABLED` | `false` in Actions | Turn on only once the mailbox is authorized. Disabled mail does not block publication. |
| `LOOKBACK_HOURS` | `72` | Set directly in daily.yml for Actions. Local range 1–72. |
| `USE_KEV` | `true` | Enable CISA ranking signal |
| `OPENAI_MODEL` | `gpt-5.4-mini` | Responses model with structured output and low reasoning effort |
| `INPUT_PER_MILLION`, `OUTPUT_PER_MILLION` | `0.75`, `4.50` | Estimated dollars per million tokens. Recheck provider pricing and set both for model changes. |
| `BUDGET_ALERT_USD` | `5` | Emit a workflow warning at this cumulative estimated spend |
| `LINKEDIN_VERSION` | `202611` | Version from the Posts API docs reviewed for this build. Check support for your app before enabling. |

For an initial check run **Actions → Daily intelligence → Run workflow → probe** on the default branch. Then choose **preview**. Download the seven-day artifact and review `brief.txt` with `status.json`. Quiet days produce an educational draft. Neither command can publish. Preview and scheduled dry runs use separate daily state and share the analysis cache.

## 4. Connect Gmail notifications

The Gmail adapter sends status messages to the authenticated address only. It uses SMTP over verified TLS on smtp.gmail.com port 465. It does not read inboxes or change mailbox settings. GitHub email delivery is independent of LinkedIn publishing. The original business Outlook transport is unused.

1. Sign in to your own Gmail account, enable [2-Step Verification](https://myaccount.google.com/signinoptions/two-step-verification) and open [App Passwords](https://myaccount.google.com/apppasswords). Create one called Daily Intelligence. App passwords can grant broader account access than this worker uses. Restrict repository administration, never reuse the password, and revoke it when retiring the worker. Some Google account policies disable app passwords.
2. Store GMAIL_ADDRESS and GMAIL_APP_PASSWORD under GitHub Actions secrets or the intelligence environment. If both scopes have the same key, the environment value wins. Do not enter your normal Google password. Use the 16-character app password. Spaces are stripped.
3. Run **Actions → Verify Gmail sign-in → Run workflow** on main. It authenticates without sending mail by default. Select Send one labeled test only when you want a delivery test. After success set the Actions variable EMAIL_ENABLED to true. The next live notification goes to your own mailbox. Confirm receipt. If Google revokes the password, create a replacement, update the secret and repeat the sign-in check.
4. Success notifications include a post link and topics. Definitive rejections include a draft for manual publication. Ambiguous attempts require checking LinkedIn before taking any action. A skipped publication also produces a notification. The email integration never creates a LinkedIn post. Switch EMAIL_ENABLED to false to stop email without stopping the LinkedIn schedule.

## 5. Authorize the LinkedIn member

1. Create an application in the [LinkedIn Developer Portal](https://www.linkedin.com/developers/apps). Complete the required LinkedIn Page association, app verification and product approvals. Request **Share on LinkedIn** and **Sign In with LinkedIn using OpenID Connect**. Check the app is eligible to post for the consenting member using the versioned Posts API. Product availability and API tier depend on LinkedIn. Ordinary account membership is insufficient.
2. Add an exact redirect URI under Auth. The helper accepts HTTPS without query or fragment, or a registered local loopback HTTP URL where permitted. Use a private callback under your control. For loopback ensure no other service occupies that port. Set `LINKEDIN_CLIENT_ID`, `LINKEDIN_CLIENT_SECRET` and `LINKEDIN_REDIRECT_URI` only on your trusted workstation. Do not grant the runner the app secret.
3. From the activated local environment run `python -m src.publishing.linkedin`. Open the displayed consent URL privately. The scopes are `openid profile w_member_social`. Copy the complete resulting callback URL from the address bar into the hidden terminal prompt. The loopback page can show a connection error because the helper does not start a server. Never share the URL.
4. The helper checks the callback and a single-use random state, exchanges the code, and reads `/v2/userinfo`. It writes a private, ignored `.linkedin-*.json` with the token response and `person_id`. On Windows also enforce a private directory ACL. Transfer `access_token` and `person_id` to the matching environment secrets via a secure interface and remove the temporary file after secure storage. Verify the subject identifies the intended app member.
5. Check `expires_in` and schedule renewal well before expiry. Access tokens commonly last 60 days. Programmatic refresh is restricted to eligible apps. If LinkedIn actually issues a refresh token, keep it in a local secret manager, set `LINKEDIN_REFRESH_TOKEN` locally and use `python -m src.publishing.linkedin --refresh`. Update the deployed access token and retain any rotated refresh token. Refresh authorization often expires after 365 days. Otherwise repeat consent. Revocation can require earlier reauthorization.

The application sends a public text post via `POST https://api.linkedin.com/rest/posts` using `urn:li:person:{id}`, `LinkedIn-Version` and Rest.li protocol 2.0. The member-sharing guide also describes `/v2/ugcPosts`. The newer Posts API supersedes it. The worker never automatically tries a second endpoint. A 201 and a valid `x-restli-id` supply the confirmation and a constructed LinkedIn feed URL. Confirm link accessibility during the first supervised post. No restricted read scope is assumed.

The self-service sharing guide lists daily quotas of 150 member and 100,000 application requests. Do not assume these limits for the versioned endpoint. Inspect **Analytics** in the developer portal for actual app and member quotas, usually reset at midnight UTC. On a 429 the worker records the suggested wait and falls back to email without a second post attempt.

## 6. Schedule and launch

Scheduled jobs stay paused until you set the **repository** variable `SCHEDULE_ENABLED=true` in Settings → Secrets and variables → Actions → Variables. This is evaluated before the intelligence environment loads. Keep it false for manual testing.

The daily workflow polls at minutes 00, 15, 30 and 45 during UTC hours 12–15, plus minute 07 during hours 16–23 and 00–04. Extra runners at 12:57 and 13:57 UTC allow warm-up before 08:00 Central. Catch-up runs at 13:05 and 14:05 UTC supplement the quarter-hour checks. The local gate handles CST and CDT. A delayed 08:25 start executes missed stages in order. A pre-07:00 start does nothing. The worker declines release at or after 23:50 Central and never backfills yesterday. A day with no runner execution can be missed. If precise triggering is essential, use a managed scheduler with America/Chicago support and monitoring to invoke the same worker. No scheduler guarantees exact publication time.

GitHub's concurrency group reduces collisions. PostgreSQL advisory transaction locks and a unique mode/day key enforce state transitions across runners. A durable live reservation precedes every HTTP creation request. IDs, canonical URLs, normalized titles and CVEs are deduplicated within a vendor across days. A manual or uncertain release also reserves those identities. This conservative design can suppress later revisions. Use only one live database per profile. Keep backups consistent and reconcile LinkedIn activity before resuming from an older backup.

### Readiness checklist

- [ ] Protected repository and environment, test workflow passing, source probe reviewed.
- [ ] Durable PostgreSQL operational with backups, verified TLS and adequate timeouts.
- [ ] OpenAI access, model support, pricing and billing notifications checked.
- [ ] Live-source preview reviewed for dates, CVEs, tone, length, links and unsupported claims.
- [ ] Gmail sign-in verified and first notification delivery checked.
- [ ] LinkedIn product approval, member, token expiry, endpoint entitlement and API version confirmed.
- [ ] Failure alerts monitored, runner minutes available and manual fallback owner designated.
- [ ] Set `DRY_RUN=false` and `AUTO_PUBLISH=true` only when ready for public posting. Observe the first eligible cycle, verify one member post and check the confirmation email.

For immediate suspension set `DRY_RUN=true` and disable the daily workflow. An already running job may have received its old settings. Check LinkedIn before making any manual post. Never delete reservations as a retry mechanism.

## Checking a LinkedIn token

Run **Actions → Verify LinkedIn identity** on the default branch. Enter the full expected display name. This calls the member userinfo endpoint and compares the subject with the saved member ID, without printing either value. The same check runs before an automatic post. A name or subject mismatch blocks posting. The check cannot prove posting permission or future token validity. When an access token expires, authorize again with the original member and app, update GitHub Secrets and repeat this check.

While email is disabled, inspect the daily workflow result and its private artifact for publication status, a confirmed post link or a manual draft. No confirmation or fallback emails are sent. Leave GitHub workflow failure alerts enabled.

## Chicago morning release

The external ChatGPT task "Chicago LinkedIn morning post" dispatches daily.yml on main with operation=tick at 7:54 AM America/Chicago. It requires a connected GitHub account with Actions write access. The existing GitHub schedules provide preparation and backup coverage. Pause the external task as well as disabling SCHEDULE_ENABLED to stop both triggers. Set AUTO_PUBLISH=false to disable automatic posting.

A ready worker starting within eight minutes of 8 AM Chicago time releases its database connection, waits until 8 AM, then reconnects and rechecks the shared daily state before publication. Late starts catch up within the existing window. Runner queues, source verification and LinkedIn latency can delay delivery.
