# Pre-launch security checklist

Do not invite the public until these are completed and tested.

- [ ] Add Alembic migrations; stop relying on SQLAlchemy create_all for schema evolution.
- [ ] Add CSRF tokens for cookie-authenticated mutations.
- [ ] Enforce distributed rate limits on login, registration, invite creation, posts, comments and messages.
- [ ] Add email verification, password reset, session revocation and credential rotation.
- [ ] Add authorization tests for every private resource, especially direct-message conversations.
- [ ] Add user blocking, DM consent controls, report review states, appeals and audit logs.
- [ ] Add pagination and query limits to every list endpoint.
- [ ] Add strict request schemas; remove generic dictionary request bodies.
- [ ] Add security headers, TLS, trusted-host configuration and proxy-aware client IP handling.
- [ ] Add safe media storage with MIME sniffing, size limits, malware scanning and signed URLs before enabling uploads.
- [ ] Add encrypted off-host backups and perform a restore drill.
- [ ] Add dependency scanning, secret scanning and a tested rollback process.
- [ ] Review privacy policy, terms, community guidelines, retention/deletion policy and UK GDPR obligations before launch.
- [ ] Run an independent security review and load test.

The owner role is assigned only from the server-side OWNER_EMAIL bootstrap setting. Never expose a client-side owner flag as authorization. Owner endpoints enforce authorization server-side.
