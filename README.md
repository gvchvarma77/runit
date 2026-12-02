# runit: a small service that is easy to run and hard to break

A tiny Python HTTP service (standard library only) packaged with Docker Compose.
Everything runs locally: no cloud account, no card.

| Endpoint | What it does |
|---|---|
| `GET /healthz` | Returns `{"status":"ok"}`. Used by the health check |
| `GET /greet?name=Veda` | Returns `{"message":"hello, Veda"}` |
| `GET /crash` | **Demo only.** Kills the process (enabled by `ENABLE_CRASH=1` in compose) |

## Requirements

- Docker with Compose v2 (`docker compose version` should work)
- `make`
- Python 3 (only for running tests outside Docker)

## 1. Start it (one command)

```bash
make up
```

This runs `docker compose up -d --build --wait`: it builds the image, starts the
container, and waits until the health check passes.

## 2. Check it is healthy

```bash
make health
```

Or by hand:

```bash
curl localhost:8080/healthz        # expect: {"status":"ok"}
curl "localhost:8080/greet?name=Veda"   # expect: {"message":"hello, Veda"}
docker compose ps                  # STATUS should show "(healthy)"
```

## 3. Check it recovers by itself after a crash

```bash
make crash
```

This calls `/crash` (the process exits), waits 8 seconds, then shows
`docker compose ps`. Expected: the container is `Up` for only a few seconds
and `healthy` again. `restart: unless-stopped` brought it back.

## 4. Run the tests

```bash
make test
```

Expected: `Ran 5 tests ... OK`. No Docker needed.

## 5. Logs and stop

```bash
make logs      # follow the logs
make down      # stop and remove the container
```

## What is in the repo

| File | Purpose |
|---|---|
| `app.py` | The HTTP service. On SIGTERM it stops accepting connections, finishes in-flight requests, then exits |
| `tests/test_app.py` | 5 unit tests (health, greet, 404, crash endpoint disabled by default) |
| `Dockerfile` | Slim Python image, non-root user, exec-form `CMD` so the app receives SIGTERM |
| `docker-compose.yml` | Health check, `restart: unless-stopped`, 15s drain period, read-only filesystem, all capabilities dropped |
| `Makefile` | `up`, `down`, `test`, `logs`, `health`, `crash` |

## Troubleshooting

| Symptom | Fix |
|---|---|
| `unknown shorthand flag: 'd'` | The Compose v2 plugin is missing: `sudo apt-get install -y docker-compose-v2` (or `docker-compose-plugin`) |
| `container ... is unhealthy` right after `make up` | Run `docker compose logs --tail=50 web` to see why the app exited |
| `python: can't open file '/srv/app.py': Permission denied` | Host file mode: `chmod 644 app.py` (the Dockerfile also sets `--chmod=644`), then `make down && docker compose build --no-cache && make up` |
| `port is already allocated` | Something else uses 8080: `ss -ltnp \| grep 8080`, or change the port mapping to `"8081:8080"` |
| `Makefile: missing separator` | Makefile command lines must start with a Tab, not spaces |

## Alert and runbook (stretch)

**What I would alert on:** the health check failing for more than about 1 minute,
or the container restarting more than 3 times in 10 minutes. One crash that
heals itself is fine. Repeated restarts are a crash loop that auto-restart is
hiding, and users see errors without anyone being told.

**Runbook: service unhealthy**

1. `docker compose ps -a`: is it `unhealthy`, restarting, or exited?
2. `docker compose logs --tail=100 web`: find the last request or traceback before it stopped.
3. `curl -v localhost:8080/healthz` from the host: a failure here while the check inside passes means a port or network problem.
4. Bad release? Check out the previous commit and run `make up`.
5. Still down? `make down && make up`, and write down what you saw.

## What I verified, and where I stopped

- Unit tests pass (`make test`).
- Ran `app.py` directly: both endpoints respond, SIGTERM drains and exits cleanly, `/crash` exits the process.
- Ran in Docker on a local Ubuntu machine and hit two problems: the Compose v2 plugin was missing, and the non-root user could not read `app.py` because of its host file mode. The `COPY --chmod=644` line in the Dockerfile fixes the second one.
- Not done: kind/Minikube/Terraform, and a true zero-downtime update. Plain Compose stops the old container before the new one is ready, so a short gap is possible. The graceful drain only avoids cutting in-flight requests.

## One thing I would change

Put a small reverse proxy (Caddy or nginx) in front and run two replicas, so a
rolling update drops no requests. I would also remove the `/crash` endpoint
from the shipped image and use `docker kill` to demo crashes instead.

## Note on tooling

I built this with Claude (Anthropic's assistant) rather than Codex. I ran the code and the container myself, hit two problems (missing Compose v2 plugin, file permission for the non-root user) and fixed them.
