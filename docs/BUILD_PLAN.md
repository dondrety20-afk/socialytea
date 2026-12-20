# Socialytea MVP — product and engineering notes

## Product decisions carried forward
- Biblical/Christian social community: encouragement, scripture, thoughtful conversation.
- Permanent invite-only membership. Every registration consumes one unused invitation.
- No blockchain, tokenomics, payments, donations, or paid platform dependencies.
- Lean monolith: FastAPI + SQLAlchemy + PostgreSQL + React/Vite.
- Owner analytics are private: server-side `is_owner` checks protect every owner endpoint. Hiding a menu item is not authorization.
- Feed ranking is deterministic and explainable, not machine learning.

## Included prototype capabilities
- Registration/login/logout with Argon2 password hashing and HttpOnly JWT cookie.
- Owner bootstrap by matching `OWNER_EMAIL` at API startup.
- Owner-generated single-use invite codes and personal invite list endpoint.
- Profiles, follows, posts, likes, comments, report submission.
- Direct-message API.
- Personalized feed heuristic: followed-author relationship, engagement, prior interactions, recency, and diversity cap.
- Owner overview, invite graph JSON, inviter leaderboard, reports, ban and post removal endpoints.
- Docker Compose with PostgreSQL and frontend/API containers; basic GitHub Actions CI.

## Important implementation caveats before public launch
This is a substantial working prototype scaffold, not a security-audited production release. The API uses `create_all` for first boot; add Alembic migrations before evolving schemas. Add CSRF protection for cookie-authenticated state-changing requests, login/register rate limiting, email verification, password reset, account deletion/export, pagination, DM authorization/blocking, moderation workflow, upload scanning/object storage, and comprehensive tests. Configure TLS at a trusted reverse proxy and set secure cookies. Add backups and test restores.

The owner graph currently returns all members and invitation edges; the prototype UI renders a node overview, not a force-directed geographic map. Do not expose this endpoint to admins or ordinary members.
