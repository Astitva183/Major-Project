# Production release gates

The current target is a supervised local demonstration. Local student accounts,
owner checks, consent and deletion are implemented. No public deployment or
paid service has been provisioned. Before any public release, assign owners
and collect evidence for each item.

- Define audience, age restrictions, accessibility targets, jurisdictions,
  privacy notices, retention, withdrawal, backups and deletion propagation.
  Review O*NET attribution, third-party content, provider processing and
  institutional approval separately from research participation.
- Use HTTPS, secure cookies, explicit origins, trusted hosts and proxy settings,
  authenticated ownership and CSRF tests. Review account recovery, session
  revocation across devices, shared rate limits, abuse response and audit access.
  Keep secrets in a server secret store. Rotate them and exclude credentials,
  bodies, sensitive URLs and personal data from logs, traces and crash reports.
- Enforce body, time, concurrency and memory limits at ingress and worker level.
  Keep the loopback-only résumé feature disabled on public origins until an
  approved isolation design exists. Review parser patching, restricted filesystem
  and network access, sandboxing and cleanup under adversarial loads.
- Select storage and locking for expected concurrency. Exercise versioned migrations,
  rollback, encrypted backups, restore, expiry and deletion. Account for SQLite
  write contention and per-process caches before adding replicas.
- Pin and audit runtime dependencies and model artifacts. Verify reproducible
  builds, release manifests, atomic index updates, resource freshness, licence
  notices and rollback. Verify catalogue, encoder and Chroma readiness separately
  from process liveness. Load-test cold starts and failure recovery.
- Require independent security review, accessibility and assistive technology
  testing, cross-browser coverage, incident handling, uptime monitoring, redacted
  telemetry and a tested provider kill switch with quota and cost controls.
- Review relevance and grounding on permissioned independent data before making
  quality claims. Keep learned ranking disabled until its separate research gates
  pass. Obtain explicit authorization for deployment.
