# Ch 16 - Docker, CI/CD and deployment

## Sub-topics
- [ ] Dockerfile for an agent service: slim base, layer caching, non-root user, healthcheck
- [ ] .dockerignore and keeping secrets out of images
- [ ] docker compose: API + worker + Postgres + Redis, env files, volumes
- [ ] Config per environment (local / staging / prod) via environment variables
- [ ] CI pipeline (GitHub Actions): lint, tests, build image, eval gate
- [ ] Image registry, tagging and versioning
- [ ] CD: deploy, health checks, rollback, zero-downtime basics
- [ ] Secrets management in deployment
- [ ] Running DB migrations safely during deploy
- [ ] Agent-specific: long-running workers, graceful shutdown, resume after restart

## Layout
- `topics/`  one small, heavily commented file per sub-topic
- `project/` containerise the level-2 style backend and wire a CI/CD pipeline for it

## Status
Planned. The sub-topics above are the outline; code and theory are not written yet.
