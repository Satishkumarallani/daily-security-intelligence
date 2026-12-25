# Troubleshooting and recovery

Start with the latest Actions run, its structured stage events and the seven-day diagnostic artifact. Keep raw provider responses, callback URLs, credentials and connection strings out of tickets. Treat uncertain publication as a possible success.

| Observation | Interpretation and response |
| --- | --- |
| No scheduled run | Confirm Actions is enabled, the workflow is on the default branch, environment approvals are satisfied and runner minutes remain. Scheduled events can be delayed or dropped. Dispatch **tick** on the default branch to resume today's due work. |
| NEW, COLLECTED, FILTERED, ANALYZED or READY | The next local time gate may be closed. READY is a draft. Check Central time before diagnosing a missed run. |
| One vendor returns an error type | Run `python -m src.main probe --vendor AWS` or substitute Windows, Azure, GCP, VMware or Nutanix. Check the official source for outages, changed fields or access rules. Other vendors can proceed. Do not disable robots or TLS checks. |
| All vendors unavailable | Collection fails before the next stage. Later polls can retry. Check network and outbound policies. |
| SKIP_PUBLICATION | No verified item remained, or release was too close to midnight. Check lookback, duplicate history, date precision and source changes. Do not fill the gap with unverified news. |
| OpenAI failure | Check the restricted project key, model entitlement, schema support, account balance and quotas. Repeated polls resume from FILTERED. Disable scheduling while investigating a persistent fault. A failed or interrupted model call may still incur charges. |
| MANUAL | Posting was disabled, credentials were missing, or the request was definitively rejected. Inspect the failure email. Check LinkedIn activity before manually publishing the included draft once. A later tick will not automatically retry it. |
| RESERVED or UNKNOWN | A reservation is committed before dispatch. After ten minutes an interrupted reservation becomes UNKNOWN on the next tick. A timeout, conflicting response, server error or missing confirmation header also yields UNKNOWN. Check member activity and timestamps. Never automatically replay. If the post exists, retain its URL with the incident record. If absence is certain, a designated operator can review the draft and publish once. |
| PUBLISHED without mail | Confirm EMAIL_ENABLED, use Verify Gmail sign-in and check the Gmail address and app password. Re-run tick after the five-minute mail lease. The worker allows up to four notification attempts during the same day. An SMTP timeout after acceptance can cause duplicate mail. This cannot trigger another LinkedIn request. |
| SMTP accepted but no delivery | Check Gmail Sent, All Mail and Spam. SMTP acceptance does not guarantee delivery. |
| No failure email | Dry mode suppresses email. Gmail failures, missing dependencies, early runner loss, no scheduled run or a job timeout can prevent notifications. Enable GitHub workflow notifications as an independent signal. Bootstrap alerting is best effort. |
| Database connection error | Use a direct PostgreSQL URI, percent-encode special characters, check the system CA chain, role rights, egress and idle-in-transaction timeout. SQLite is for local use. Never direct workers for the same profile to separate databases. |
| Repeated draft | Manual previews are persisted by date. Scheduled dry runs and live runs use separate state. The decision cache can reuse unchanged evidence. A manual email-only day stays MANUAL even if the auto flag changes later. |

## Budget and retention

The worker bounds model input, restricts the shortlist to 18 items, requests at most 1,800 output tokens per call, allows one SDK retry and reuses plans and per-item selections. Empty batches avoid the API. Per-call and cumulative cost estimates appear in structured logs. Estimates use configured prices on returned usage. They can differ from invoices due to retries, failed calls, cached pricing, rate changes or rolled-back database transactions. The cumulative warning threshold is an alert, **not a spending cap**. Monitor provider billing. Disable the workflow if costs exceed expectations.

The database stores normalized public evidence, plans, statuses, publication links and cost history. Restrict access and manage retention under your policy. Do not purge `seen` or active `days` records during normal operation. Check job artifacts for drafts before granting repository access. Review dependency pins, service documentation, website adapters and OAuth expiry regularly.

For read-only diagnosis, use a trusted database client with restricted access.

```sql
SELECT day, mode, status FROM days ORDER BY day DESC LIMIT 12;
SELECT day, vendor, advisory_id, processing, linkedin, last_published
FROM evidence WHERE mode = 'live' ORDER BY day DESC LIMIT 30;
SELECT SUM(tokens_in), SUM(tokens_out), SUM(cost) FROM billing;
```
