# Student dashboard and privacy

## Experimental recommendation history

Raw academic responses and computed domain means are excluded from stored profiles. Saving an experimental recommendation sends answers back to the local API to recompute that result. The owner-scoped snapshot includes the predicted interest and rank, model metadata and applicable semantic comparisons, which can contain text from the profile. Treat these snapshots as personal information. A saved prediction cannot restore the questionnaire. Storage consent, session ownership, CSRF protection, withdrawal and deletion apply as for other recommendations.

The optional [résumé review](resumes.md) does not access account storage.
Saving a validated profile includes any accepted qualifications, projects,
certifications and skill origins. Migration 3 preserves previous self-reports.
Review and remove private details before saving. Withdrawing storage consent
also removes these fields. Original documents never enter SQLite.

## Try it locally

Install the updated backend dependencies using the [setup guide](../README.md).
Set `PROFILE_DB_PATH` to a private, unsynced location before starting the API.
Relative paths resolve from the repository root. The development default is
`storage/profiles.sqlite3`. Use fictional data for local testing. Run both
servers on 127.0.0.1, with the frontend on port 5173 and API on port 8000.
Use the same hostname for both so the browser accepts the same-site cookie.

1. Open **Dashboard** and choose **Create a student account**. Use a unique
   pseudonym (3–40 ASCII letters, digits, hyphens or underscores) and a
   passphrase of 15–128 characters. Account names are case insensitive.
   Registration creates an account and session. There is no password recovery.
2. Read the storage disclosure and explicitly enable storage. To save a
   profile, validate it, review the normalized values and press **Save profile**.
   To replace the stored version, choose **View and edit profile**, validate
   and save again. Unreported skills stay unknown.
3. Bookmark a career or save an individual exploration result. Its history
   includes rank, matching inputs, occupational observations and source rows.
   These snapshots can contain personal details even after editing a profile.
   Open a learning plan, generate steps and choose **Save roadmap**.
4. In the dashboard, update the status of each activity and mark milestones
   separately. The total counts only completed activities. Neither activity
   nor milestone completion establishes skill proficiency or career readiness.
   Historical plans retain their progress. Rebuild them to see current links.
5. Feedback requires a separate opt-in for each submission. Rate a saved
   recommendation, its source-match explanation or a saved roadmap from
   1–5 for helpfulness. A new submission replaces the previous rating and
   comment for that target. Leave personal details out of comments. Generated
   Gemini text is outside this feedback flow. No dashboard action calls Gemini.
6. Remove an item to delete its progress and feedback. Under **Privacy and
   deletion**, withdraw evaluation consent to purge all feedback or storage
   consent to purge the profile, skills, preferences, saved items, progress and
   feedback. The latter retains the login and current consent decisions.
   Re-enabling storage starts empty. Account deletion requires the current
   passphrase and deletes the account, all sessions and associated rows.
   Sign out on shared devices.

## Contract and data boundaries

All paths below are relative to `/account`. Use JSON and `X-Student-Request: 1`.
Only configured frontend origins receive credentialed CORS. Browsers must
include cookies and use the current session's `X-CSRF-Token` for the dashboard
and authenticated POSTs. Keep the token in memory. The session cookie is
HttpOnly, SameSite Strict, scoped to /account and Secure on HTTPS. Plain HTTP
is allowed only for loopback hostnames in development.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | register, login | Create or verify credentials and issue a new opaque session |
| GET | session | Bootstrap username, storage choice, CSRF token and absolute expiry |
| POST | logout, delete | Revoke the current session or delete the account |
| POST | consent | Set an explicit boolean storage decision |
| GET | dashboard | Read the current student's saved profile, history and progress |
| POST | profile, bookmark, recommendation, roadmap | Explicitly save one validated record |
| POST | progress, remove | Update an existing resource activity or remove an owned item |
| POST | feedback, feedback/withdraw | Submit a consented evaluation or purge evaluations |

See FastAPI /docs for request fields. Public browsing, validation, ranking,
skill comparison, retrieval and plan generation require no account or
database. Gemini has its own [adult processing consent](gemini.md).
Feedback stores the server-derived strategy, method version, generation,
consent version and submission time. Standalone plans use `standalone` and
`roadmap-v1` because a career can be selected without ranking. Feedback,
clicks and progress never feed ranking or supply GCN/GMF relevance labels.

SQLite opens lazily. The student repository applies ordered migrations
under BEGIN IMMEDIATE using PRAGMA user_version. Connections enforce foreign
keys and secure_delete. Owner IDs come exclusively from sessions. Composite
foreign keys bind progress and feedback to the same owner's item. New files
request mode 0600. Protect the parent directory and any existing files.
The database is unencrypted. Saved data stays until removed or consent is
withdrawn. Logical deletion cannot purge copies, backups or synced folders.

Argon2id uses 64 MiB, three passes and parallelism two. Session cookies contain
32 random bytes encoded for transport. Only a digest identifies the token
in SQLite. Sessions expire after 30 minutes without private requests or
eight hours total. Login rotates the token. Registration, login and password
checks for deletion share a limit of 12 attempts per source per fixed minute.
The minute-specific address digest and expired sessions are cleaned on the
next authentication attempt. Address digests are pseudonymous. Duplicate
registration reveals username availability.

Security references include OWASP guidance on [password storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html),
[session management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
and [CSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).

## Before any real student rollout

Require HTTPS throughout, trusted host and proxy configuration, restrictive
CORS and CSP, request limits, coordinated abuse protection, reviewed recovery
and identity policies, dependency and security testing. Restrict database
access, encrypt storage and backups, test restores and deletion propagation,
and review logs for identifying metadata. Establish age and guardian rules,
purpose-specific privacy notices, retention deadlines, access/export rights,
incident response and research ethics approval. Evaluate SQLite contention
and paginate history before scaling. No data export or training permission
is implied by dashboard feedback.

## Repeat the browser check

Use a disposable database and the imported O*NET catalogue with current
reviewed resources for Writing. Start the API with a fresh absolute
`PROFILE_DB_PATH` and serve the built frontend at http://127.0.0.1:5173.
Install playwright-core 1.66.1 in a temporary directory. Set NODE_PATH to
its node_modules and CHROME_PATH to a local Chrome executable, then run
`node frontend/tests/accounts.cjs` from the repository root. The check creates
a random test account, exercises saving and withdrawal, and deletes the
account on success. Discard the temporary database after the test even if
interrupted. No real student records or Gemini credentials are needed.
