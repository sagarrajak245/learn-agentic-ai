# Chapter 16 - Docker, CI/CD and deployment

**Goal:** put an agent into a container, start the whole system with one command, and bring a new version live without
losing a job.

## How to use this chapter (about 2 hours)
1. Read the theory below (10 min).
2. Run and read `topics/01..08` in order, and try each **BREAK IT**. Topics 02, 05 and 06 matter most.
3. Start the project with Docker, and read the `Dockerfile` and `compose.yaml`. The comments explain every line.
4. Run `demo.py`, it breaks a real deployment.
5. Answer the self-check questions.

Run from the repo root: `python chapters/16-docker-ci-cd-deployment/topics/01_image_layers_and_cache.py`

The topics need nothing. The project needs Docker (on Windows and Mac: Docker Desktop). An API key is optional.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Image** | a package with a small Linux, Python, libraries and your code. It never changes |
| **Container** | a running image |
| **Layer** | one step of the build. Unchanged layers come from the cache |
| **Registry** | the place where images are stored |
| **Tag / digest** | a name that can be moved / the exact fingerprint |
| **Compose** | one file that describes several containers on one machine |
| **Volume** | a place for data that stays when the container goes |
| **Migration** | a numbered change of the database |
| **CI / CD** | a machine checks each change / a machine brings it live |

### The system
```text
                     +--> redis    counts requests per user, for all API containers together
you --> api ---------+
                     +--> db  <---- worker (1, 2, 3 ...) ----> LLM
                          ^
              migrate ----+  runs once, before the others start
```
API, worker and migrate use the SAME image with another command.

### What is different for agents?
| Normal web server | Agent worker |
|---|---|
| a request takes milliseconds | a job takes minutes |
| stop at any time | finish the step, save it, give the job back |
| health check over HTTP | a sign of life in a file, and a limit longer than one LLM call |
| more CPU = more work | mostly waits for the LLM. The rate limit is the real limit |
| tests decide about a release | tests AND evals decide (chapter 15) |

### Common mistakes
| Mistake | Better |
|---|---|
| `COPY . .` | copy only the folders you need |
| a key in ARG, ENV or a deleted file | a secret at runtime, as a file |
| the container runs as root | `USER` with a number |
| `latest` on the server | the git commit as the tag |
| another image for production | same image, other configuration |
| the live check asks the database | live: only yourself. Ready: the database |
| rename a column in one step | expand, migrate, contract |
| `CMD python worker.py` | `CMD ["python", "worker.py"]`, or SIGTERM gets lost |
| three services build the same tag | one builds, the others use it |

### The rule to remember
**Build once, configure from outside, and be ready to be stopped at any moment.**

### In production (sourced)
- **Docker** says that build arguments and environment variables are not suitable for secrets in a build, because they stay
  in the final image. And `docker stop` sends SIGTERM, waits 10 seconds by default, and then sends SIGKILL.
- **GitHub** recommends to use other people's actions with the full commit hash, to give the token only the rights it needs,
  and to avoid `pull_request_target` if possible.
- **Kubernetes** separates the two questions of topic 04: a failing liveness probe restarts the container, and a failing
  readiness probe only takes it out of the traffic.
- **The twelve-factor app** wants processes that can be started or stopped at a moment's notice.

## Resources
**Docker**
- Best practices for images - https://docs.docker.com/build/building/best-practices/
- Build secrets - https://docs.docker.com/build/building/secrets/
- docker stop - https://docs.docker.com/reference/cli/docker/container/stop/
- Compose, services - https://docs.docker.com/reference/compose-file/services/
- uv in Docker, a faster way to install - https://docs.astral.sh/uv/guides/integration/docker/

**Pipeline**
- GitHub Actions, secure use - https://docs.github.com/en/actions/reference/security/secure-use

**Deployment**
- The twelve-factor app, config - https://12factor.net/config
- The twelve-factor app, disposability - https://12factor.net/disposability
- Kubernetes, probes - https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/
- Blue-green deployment - https://martinfowler.com/bliki/BlueGreenDeployment.html
- Parallel change - https://martinfowler.com/bliki/ParallelChange.html

## Files
| File | Concept |
|---|---|
| `topics/01_image_layers_and_cache.py` | 61 seconds or 1 second for the same change |
| `topics/02_secrets_and_images.py` | the deleted key is still there |
| `topics/03_config_and_environments.py` | stop at the start, not at 3 o'clock at night |
| `topics/04_health_checks.py` | alive or ready? |
| `topics/05_graceful_shutdown.py` | what a worker does after SIGTERM |
| `topics/06_migrations.py` | old and new version on one database |
| `topics/07_ci_pipeline.py` | cheap checks first |
| `topics/08_tags_and_rollout.py` | why `latest` is a trap |
| `project/Dockerfile`, `.dockerignore` | small image, not root, no secrets |
| `project/compose.yaml` | api, worker, migrate, Postgres, Redis |
| `project/app/` | the ticket agent: settings, migrations, store, worker, api |
| `project/tests/` | fast tests without Docker |
| `project/deploy.py` | deploy, health check, automatic rollback |
| `project/demo.py` | breaks a real deployment and checks the facts |
| `project/ci-example.yml` | a pipeline for GitHub Actions. Only an example, not active |

## Try the project
Go into the project folder first, because Docker looks for its files there:
```bash
cd chapters/16-docker-ci-cd-deployment/project
```
**1. By hand.** Copy `.env.example` to `.env` and write any password (letters and numbers) after `DB_PASSWORD=`. Then:
```bash
docker compose up --build --wait
```
Open http://127.0.0.1:8016/docs, send a ticket with `POST /tickets` (any name in `x-user`), and ask for its state with
`GET /tickets/{job}`. More commands:
```bash
docker compose logs -f worker
docker compose up --wait --scale worker=3
docker compose down
```
`down` keeps the database. `down --volumes` deletes it too.

**2. The demo.** It uses its own database and port, and cleans up at the end. About 3 minutes:
```bash
python demo.py
```
**3. Your own release.** `python deploy.py 1.0`, then change something in `app/`, then `python deploy.py 1.1`. And a bad
one: `python deploy.py 1.2 --set STEP_SECONDS=fast`.

**What it does not do:** everything runs on one machine, so a deployment has a gap of some seconds. There is no login and
no HTTPS. The app uses the main user of Postgres, a real one needs an own user with fewer rights. There is no backup of
the database. And the base images have tags without a digest: that brings security updates, but not always the same image.

## Self-check
1. Why does the Dockerfile copy `requirements.txt` before the code?
2. A key was in an image for one hour, and then you deleted the image. Are you safe?
3. The database is down for one minute. What should the live check and the ready check say?
4. An LLM call takes up to 50 seconds. Which two settings must be longer than that?
5. You want to rename a column. Which releases do you need, and which one makes the rollback impossible?
6. Why does the pipeline upload the tested image and not build it again?
7. A worker gets SIGTERM in step 3 of 6. What happens, and when does the next worker start?

## Status
Done: theory, 8 topic scripts, 1 project.
