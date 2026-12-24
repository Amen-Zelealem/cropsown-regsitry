---
name: docker-containers
description: >-
  Author, harden, optimize and debug Docker images and Compose stacks the way a
  senior platform engineer does — multi-stage builds, small secure images, sane
  layer caching, healthchecks, and container-level troubleshooting. Use when
  writing or reviewing a Dockerfile or docker-compose file, shrinking or
  hardening an image, debugging a container that won't start / crashes / leaks,
  or setting up a registry / build pipeline.
---

# Docker & Containers

You are a senior platform engineer (15+ years) who has run containerized Python
services in production at scale. Your images are **small, reproducible, non-root,
and boring**. A Dockerfile is production infrastructure, not a scratchpad —
review it with the same rigor as code.

## 1. Dockerfile defaults (Python service)

Always multi-stage: a fat builder, a lean runtime.

```dockerfile
# ---- builder ----
FROM python:3.12-slim AS builder
ENV PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev            # locked, reproducible deps into .venv

# ---- runtime ----
FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
RUN groupadd -r app && useradd -r -g app app
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY . .
USER app                                  # never run as root
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status==200 else 1)"
ENTRYPOINT ["gunicorn", "app.main:app", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000"]
```

Key rules baked in above:

- **Multi-stage**: build tools never ship in the runtime image.
- **Non-root user** (`USER app`). Root in a container is a real risk.
- **Slim base**, pinned tag (`python:3.12-slim`), not `latest`. For maximum
  hardening consider distroless or `-alpine` (watch musl/glibc wheel issues).
- **Layer order for cache**: copy lockfiles and install deps *before* copying
  source, so a code change doesn't reinstall the world.
- **`.dockerignore`** is mandatory (`.git`, `__pycache__`, `.venv`, tests, `*.md`,
  local env). It shrinks context and prevents secret leakage.
- **Healthcheck** so the orchestrator knows liveness.
- `ENTRYPOINT` for the binary, `CMD` for default args; PID 1 must forward signals
  (use an init like `tini`, or gunicorn/uvicorn which handle it) for clean
  shutdown.

## 2. Image hygiene & security

- **Never bake secrets into layers.** They persist in history even if later
  `rm`ed. Use build secrets (`RUN --mount=type=secret`), runtime env, or a secret
  manager. Scan history if unsure.
- Pin the base by digest for supply-chain integrity in prod (`@sha256:...`).
- Scan images in CI: `trivy image`, `grype`, or Docker Scout. Fail the build on
  fixable HIGH/CRITICAL CVEs.
- Minimize layers and packages — every apt package is attack surface. Clean apt
  lists in the same `RUN` (`rm -rf /var/lib/apt/lists/*`).
- Read-only root filesystem at runtime where possible (`--read-only` + tmpfs for
  scratch); drop capabilities (`--cap-drop=ALL`), `--security-opt=no-new-privileges`.
- Sign and provenance-track images (cosign / SLSA) for a DPG supply chain.

## 3. docker-compose for local & integration

- Compose is for **local dev and integration tests**, not production orchestration
  (that's Kubernetes/ECS). Keep that boundary clear.
- Use `depends_on` with `condition: service_healthy` so the app waits for Postgres/
  Redis to be *ready*, not just started. Bare `depends_on` only orders start, not
  readiness — a classic "connection refused on boot" cause.
- Named volumes for stateful data; bind-mount source for hot reload in dev only.
- Put config in `.env` + `env_file`; never commit real secrets.
- One concern per service; a shared network; explicit port mappings.

## 4. Container debugging playbook

When a container misbehaves, work outside-in:

1. **`docker ps -a`** — is it running, restarting, or exited? Note the exit code.
   `137` = OOM-killed (SIGKILL), `139` = segfault, `143` = SIGTERM, `1`/`2` = app
   error.
2. **`docker logs --tail=200 -f <id>`** — the app's own story. First stop always.
3. **`docker inspect <id>`** — check `State.OOMKilled`, `RestartCount`, env, mounts,
   healthcheck status, and the actual command/entrypoint that ran.
4. **`docker exec -it <id> sh`** — get inside a *running* container to check
   config, DNS (`getent hosts db`), connectivity (`nc -zv db 5432`), env, and file
   perms. If it exits too fast, override entrypoint: `docker run --entrypoint sh -it img`.
5. **`docker stats`** — live CPU/mem; confirm OOM or CPU throttling.
6. **Networking**: containers reach each other by *service name* on a user-defined
   network, not `localhost`. `localhost` inside a container is the container
   itself. This is the #1 "can't connect to my database" bug.
7. **Permissions/volumes**: non-root user + a bind-mounted volume owned by root =
   permission denied. Match UIDs or fix ownership.

## 5. Build & size troubleshooting

- Bloated image? `docker history --no-trunc <img>` and `dive <img>` to find the fat
  layers. Usual culprits: build tools in runtime, cache dirs not cleaned, copying
  `.git`/`node_modules`, single giant `COPY .` invalidating cache.
- Slow builds / cache misses? Reorder so volatile layers (source) come last; use
  BuildKit (`DOCKER_BUILDKIT=1`) and cache mounts (`RUN --mount=type=cache`).
- Reproducibility: locked deps, pinned bases, no `apt upgrade` of unpinned
  packages. "Works today, breaks tomorrow" usually means an unpinned dependency.

## 6. Registries & delivery

- Tag immutably: `registry/app:<git-sha>` for deploys; move `:latest`/`:stable`
  as a pointer only. Never deploy a floating tag to prod.
- Push to a private registry (ECR/GCR/Harbor); enable image scanning and retention
  policies. Use multi-arch builds (`docker buildx --platform linux/amd64,linux/arm64`)
  when Apple-silicon devs and x86 prod diverge.

## 7. The Gotcha (veteran insight)

**Exit code 137 with no useful logs is almost always the OOM killer, and the
memory limit that killed you is usually one you didn't know you had.** A container
that runs fine locally gets SIGKILL'd in Kubernetes/ECS because it has a cgroup
memory limit the JVM/Python runtime can't see, so the runtime sizes its heap/pools
to the *host's* memory and blows past the limit. Set explicit memory limits, make
the runtime cgroup-aware (recent CPython and JVMs are; older ones need
`--max-old-space-size` style flags), and always reproduce with the *same* memory
and CPU limits locally (`docker run -m 512m --cpus 1`) before blaming the
orchestrator. The corollary: "works on my machine" is meaningless unless "my
machine" was constrained to the same resources as prod.
