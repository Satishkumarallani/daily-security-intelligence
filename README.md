# Daily healthcare cybersecurity brief

One Python worker checks six public vendor sources, selects verified developments for healthcare IT leaders and prepares **one consolidated LinkedIn member post per Central day**. Optional Gmail notifications go only to the signed-in Gmail address. No Make.com, browser login automation or always-on server is required.

**Deployment status** — the private Actions deployment passed a live dry run with Neon PostgreSQL and OpenAI. The linked member identity passed a read-only check. Publication and notification delivery require separate verification. See [validation results](docs/VALIDATION.md).

## Try it without credentials

Use Python 3.12 in the project root. The example uses a POSIX shell.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m tests.demo
```

Open `out/brief.txt` and `out/status.json`. The [saved example](docs/DEMO.txt) uses invented training data, mocked publishers, a deterministic model stand-in and in-memory SQLite. **Never publish the demo.** The PostgreSQL concurrency test skips without a disposable local test database. See [test instructions](docs/VALIDATION.md).

| Command | What it does |
| --- | --- |
| `python -m src.main probe` | Queries public sources and KEV. No database, model, social post or email. Add `--vendor VMware` to isolate one source. |
| `python -m src.main preview` | Runs all stages immediately with real sources and the OpenAI SDK. Requires a key for eligible items. Forces dry mode and uses its own daily state. |
| `python -m src.main tick` | Executes only stages due now. Defaults to dry mode with no social post or email. |
| `python -m src.publishing.linkedin` | Starts local OAuth authorization. Run only on a trusted workstation. |

A live-source preview can incur OpenAI charges. Copy `.env.example` to `.env` for local settings, restrict its permissions and never commit it. An empty database setting selects local SQLite outside Actions. The manual preview reuses that day's result. For an independent local preview use a new **dry-only** SQLite path. Never change the live database to rerun a day.

## Operating model

| America/Chicago | Checkpoint | Result |
| --- | --- | --- |
| 07:00 | Collect | Parse and save recent public evidence, source health and matching KEV identifiers. |
| 07:15 | Normalize and deduplicate | Apply relevance, identity, freshness and ranking checks to normalized records. |
| 07:30 | Analyze | Request an evidence-based editorial plan from OpenAI for up to three candidates per vendor. |
| 07:45 | Verify | Fetch new vendor evidence and check links. Remove changed or unsupported items and assemble a draft. |
| 08:00 or later | Release | Revalidate, reserve the date atomically, attempt one post and notify through Gmail if enabled. |

GitHub Actions polls both seasonal UTC windows and makes later catch-up checks. Python's `ZoneInfo("America/Chicago")` decides which gates are open. A late execution can complete multiple stages. A run never publishes a previous day's brief. There is no exact-minute guarantee. See [deployment](DEPLOYMENT.md) for operational limits.

## Healthcare editorial calendar

The local Chicago date selects a lesson for both the verified brief and the quiet-day post. Monday, Wednesday and Friday lead with a practical decision and a fictional clinical workflow. The other days lead with verified updates when available. Each lesson includes a discussion question and one related control, regulatory provision or framework outcome. The examples are illustrative and make no claim about an employer, patient, customer, incident, audit result or certification.

| Day | Topic |
| --- | --- |
| Monday | Change leadership and decisions |
| Tuesday | Risk to electronic protected health information |
| Wednesday | Patch management and validation |
| Thursday | Supplier and cloud changes |
| Friday | Clinical workflow checks |
| Saturday | Interpreting evidence and metrics |
| Sunday | Role-specific training and incident exercises |

The [calendar](src/intelligence/education.py) pairs 49 lessons with eight fictional workflows. The same lesson returns after seven weeks with a different scenario. The full pairing repeats after 56 weeks. The [exclusion checks](src/intelligence/editorial.py) screen source fields, cached choices and finished copy. An excluded item never consumes the daily publishing slot on its own. If nothing qualifies, the worker uses the permitted educational post. A prohibited fallback stops the run before reservation.

### Reference maintenance

References belong to the example, not to vendor claims. The model cannot invent control numbers. Review the selected edition and wording against the sources below before revising the calendar or when a standard changes. Treat a control as context for the discussion. One check alone cannot establish compliance.

- [NIST CSF 2.0](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf) provides outcomes for risk decisions and improvement. [NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) provides the CM-3 and SI-2 controls.
- [HHS Security Rule overview](https://www.hhs.gov/hipaa/for-professionals/security/laws-regulations/index.html) and [45 CFR § 164.308(a)(1)(ii)(A) and (B)](https://www.law.cornell.edu/cfr/text/45/164.308) cover risk analysis and management for regulated entities.
- [ISO/IEC 27001:2022 Annex A](https://www.iso.org/standard/27001) supplies the control identifiers. [ISO/IEC 27002:2022](https://www.iso.org/standard/27002) gives implementation guidance.
- [CIS Controls v8.1](https://cas.docs.cisecurity.org/en/latest/) supplies the numbered safeguards on remediation, training and incident exercises.

### Private review

The result log and status file include the editorial theme and whether a post was educational. Compare weekly net audience growth and relevant reader discussions in LinkedIn analytics. For individual posts compare followers gained per 1,000 members reached at the same age. Account goals stay private. No automated engagement, follower scraping, invitations or outreach are part of this worker.

## Evidence and editorial controls

* Publisher records supply the facts. The model selects, orders and deduplicates evidence, chooses a source excerpt where appropriate, and picks operational checks and a leadership recommendation from bounded choices. Python renders one post. There is no free-form model text or model-provided URL in the output.
* The worker matches normalized field fingerprints against newly collected records, validates source-specific IDs, URL patterns, redirects and dates, and checks the linked content. A recently verified snapshot can be reused for less than 90 seconds during catch-up. If no news qualifies within 72 hours, the worker uses the scheduled healthcare lesson and a fictional exercise, rotating by Chicago date. It checks the same publication window and daily reservation for both formats.
* KEV matches and explicit vendor exploitation flags rank first, followed by high severity, security fixes, substantial cloud changes and relevant enterprise updates. Severity alone never implies active exploitation.
* Model inputs contain public fields only. XML entities are disabled. Text and response sizes are bounded. No tools are granted to the model. Suspicious text is filtered and instructions from articles cannot change destinations, credentials or publication gates.
* The brief normally focuses on one to three updates, with up to six if warranted. Quiet days use a shorter exercise. The renderer enforces length bounds and preserves source links. Generic review actions are editorial guidance. They do not assert a patch, outage or version that the vendor did not report.
* Only a LinkedIn 201 response with a recognized post URN counts as confirmation. An uncertain result locks the day for human review. A failed email never authorizes another post.

## Project map

| Area | Location |
| --- | --- |
| Public adapters and HTTP controls | [collectors](src/collectors), [network client](src/net.py), [source register](docs/SOURCES.md) |
| Normalization, ranking, model plan, verification | [intelligence](src/intelligence) |
| Calendar, state transitions and durable tracking | [worker](src/main.py), [database](src/storage/database.py) |
| Member OAuth, Posts API and Gmail | [publishing](src/publishing) |
| Scheduling and continuous integration | [daily workflow](.github/workflows/daily.yml), [test workflow](.github/workflows/test.yml) |
| Credentials, rollout and recovery | [deployment guide](DEPLOYMENT.md), [troubleshooting](docs/TROUBLESHOOTING.md) |
