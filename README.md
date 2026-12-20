# Socialytea

An invite-only biblical social community: grow in faith, encourage one another, share scripture and build trusted connections.

## Product scope
- Permanent invite-only registration with single-use invitation codes
- Profiles, posts, likes, comments, follows and direct-message API
- Personalized, explainable non-ML feed ranking
- Owner-only invite graph and growth analytics
- Reports and basic owner moderation
- FastAPI + PostgreSQL + React/Vite
- Docker Compose and GitHub Actions CI

No blockchain, payments, donations, tokens, or paid infrastructure.

## Quick start
```bash
cp .env.example .env
# Edit .env and use strong random secrets.
docker compose --env-file .env -f infra/docker-compose.yml up --build -d
```

See [build plan](docs/BUILD_PLAN.md) and [deployment guide](docs/DEPLOYMENT.md). This is an MVP prototype and needs the listed security, migration, test, and operational work before an unrestricted public launch.
