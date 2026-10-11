# Deployment: later milestone

No application is deployed, no paid service is provisioned, and no GitHub push is part of the foundation. The documented servers bind to loopback for local development. No authentication or production storage guarantees exist yet.

A deployment milestone must first decide hosting, secrets delivery, HTTPS, explicit public CORS origins, authentication/authorization, request/upload limits, abuse controls, privacy/consent, retention/deletion, database migrations and backups. Disable unnecessary public docs and ensure proxy/access logs exclude sensitive bodies or query parameters. Separate build-time public frontend configuration from backend secrets.

Plan Neo4j, Chroma, model artifacts and SQLite storage lifecycle only once those modules work locally. Persisted paths must be deliberately configured for the hosting filesystem. Assess SQLite concurrency/backup requirements before choosing a multi-instance topology. Establish health/readiness semantics, migration/rollback procedures, dependency updates, monitoring and cost limits.

Deploy only after independent validation and a separate explicit deployment request. Current `/health` reports process liveness for the foundation, not availability of unimplemented integrations.
