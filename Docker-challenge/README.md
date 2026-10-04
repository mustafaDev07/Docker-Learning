# Dockerized Flask + Redis Visit Counter

![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Python-000000?logo=flask&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![Nginx](https://img.shields.io/badge/Nginx-Load%20Balancer-009639?logo=nginx&logoColor=white)

A small Flask web app that counts page visits using Redis, containerised and orchestrated with Docker Compose. This project completes the **CoderCo Containers Challenge** and its full bonus section: persistent storage, environment-based configuration, and horizontal scaling behind an Nginx load balancer.

> ⭐ **ADD IMAGE:** Home page in the browser (`http://localhost:5002`) → `screenshots/01-welcome.png`

---

## Table of Contents

- [Architecture](#architecture)
- [Features](#features)
- [Project Structure](#project-structure)
- [The Challenge](#the-challenge)
- [Building the Flask App](#building-the-flask-app)
- [The Dockerfile](#the-dockerfile)
- [Docker Compose](#docker-compose)
- [The Bonus Challenge](#the-bonus-challenge)
- [Challenges Overcome](#challenges-overcome)
- [Key Takeaway](#key-takeaway-service-names-not-addresses)
- [Running the Project](#running-the-project)
- [Docker Commands Used](#docker-commands-used)
- [Possible Improvements](#possible-improvements)

---

## Architecture

```
Browser
   |
   v
Nginx            (only public service, host port 5002)
   |
   v
Flask replicas   (web x3, internal port 5000)
   |
   v
Redis            (shared visit counter)
   |
   v
Named volume     (redis-data)
```

- **Nginx** is the only service published to the host.
- **Flask replicas** are stateless. They keep nothing in memory, so any replica can serve any request.
- **Redis** holds the counter, so every replica shares the same count.
- **A named volume** keeps Redis data alive when containers are removed.

---

## Features

- Flask app with two routes (`/` and `/count`)
- Redis-backed visit counter using the atomic `INCR` command
- Dockerfile optimised for layer caching
- Docker Compose managing all services
- Named Redis volume with append-only persistence
- Redis connection details read from environment variables (`.env`)
- Nginx reverse proxy load balancing across multiple Flask replicas
- Each page shows which container served the request
- HTML templates and CSS served by Flask

---

## Project Structure

```
Docker-challenge/
├── app.py                 # Flask application
├── Dockerfile             # Builds the Flask (web) image
├── requirements.txt       # Python dependencies
├── docker-compose.yml     # Orchestrates web, nginx and redis
├── nginx.conf             # Nginx reverse proxy / load balancer config
├── .env.example           # Template for environment variables (committed)
├── .env                   # Local values (excluded from Git)
├── .dockerignore          # Keeps junk out of the image
├── .gitignore
├── templates/
│   ├── index.html         # Home page
│   └── count.html         # Visit counter page
├── static/
│   └── style.css          # Styling
├── screenshots/           # Images used in this README
└── README.md
```

> ⭐ **ADD IMAGE:** VS Code file explorer showing this folder structure → `screenshots/02-project-structure.png`

---

## The Challenge

The brief was to build a multi-container application: a Flask app with two routes (`/` for a welcome message and `/count` for a visit counter), a Redis database holding the count, and Docker Compose managing the services.

| Requirement | Status |
|---|---|
| Flask app with `/` and `/count` | Done |
| Redis as a key-value store for the count | Done |
| Dockerfile for the Flask app | Done |
| Docker Compose managing the application | Done |
| Bonus: persistent storage for Redis | Done |
| Bonus: environment variables for Redis connection | Done |
| Bonus: scaling with load balancing | Done |

The idea throughout was that the containers talk to each other over Docker's internal network, with nothing hardcoded to a specific machine or IP address.

---

## Building the Flask App

`app.py` has two routes:

- `/` renders a welcome page.
- `/count` increments a counter stored in Redis (`cache.incr("visits")`) and displays the new value.

```python
import os
import socket

import redis
from flask import Flask, render_template

app = Flask(__name__)

# Connection details come from environment variables (see .env)
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

cache = redis.Redis(host=REDIS_HOST, port=REDIS_PORT)


@app.route("/")
def home():
    return render_template("index.html", hostname=socket.gethostname())


@app.route("/count")
def count():
    visits = cache.incr("visits")   # atomic increment in Redis
    return render_template("count.html", visits=visits, hostname=socket.gethostname())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
```

Key points:

- **`cache.incr("visits")`** adds 1 to the key (creating it at 0 if it doesn't exist) and returns the new value. It is atomic, so even if several Flask containers increment at the same moment, no visit is lost or counted twice.
- **`host="0.0.0.0"`** makes Flask listen on every network interface. With Flask's default of `127.0.0.1`, the app only accepts connections from inside its own container, so neither the browser nor Nginx could reach it.
- **`socket.gethostname()`** returns the container ID inside a container. Displaying it makes it visible which replica handled each request once the app is scaled.
- **`REDIS_HOST` defaults to `redis`**, the Compose service name, not `localhost`.

The routes render HTML templates from `templates/`, styled by `static/style.css`. Flask finds both folders automatically next to `app.py`.

> ⭐ **ADD IMAGE:** `/count` page showing a number above 1 → `screenshots/03-count.png`

> ⭐ **ADD IMAGE:** `app.py` open in VS Code → `screenshots/04-app-py.png`

---

## The Dockerfile

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Copy requirements first so the pip install layer is cached
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["python", "app.py"]
```

- It starts from `python:3.12-slim`, a small Debian-based Python image.
- It copies `requirements.txt` **first** and installs dependencies, then copies the rest of the code. Docker caches each step as a layer, so as long as `requirements.txt` hasn't changed, a rebuild reuses the cached install layer instead of downloading packages again. Editing `app.py` rebuilds in seconds.
- `.dockerignore` excludes `venv/`, `__pycache__/`, `.git` and `.env` from the build context. This keeps the image small and stops secrets being baked into it.

Redis needs no custom build. It uses the official `redis:7-alpine` image, a minimal Alpine-based image that keeps the container lightweight.

### Testing the Flask image on its own

Before adding Redis, I ran the image by itself:

```bash
docker build -t flask-redis-app .
docker run --rm -p 5002:5000 flask-redis-app
```

The welcome page loaded, but `/count` returned `500 Internal Server Error` with a `redis.exceptions.ConnectionError`. That was expected: the app was looking for a host called `redis` that didn't exist yet.

> ⭐ **ADD IMAGE:** Browser showing the `500 Internal Server Error` on `/count` → `screenshots/05-error-no-redis.png`

> ⭐ **ADD IMAGE:** Terminal showing the `redis.exceptions.ConnectionError` traceback → `screenshots/06-connection-error-terminal.png`

---

## Docker Compose

The final `docker-compose.yml`:

```yaml
services:
  web:
    build: .
    expose:
      - "5000"
    env_file:
      - .env
    depends_on:
      - redis

  nginx:
    image: nginx:alpine
    ports:
      - "5002:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
    depends_on:
      - web

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis-data:/data

volumes:
  redis-data:
```

| Service | Role |
|---|---|
| `web` | The Flask app. Uses `expose`, not `ports`, so many replicas can share port 5000 inside the network |
| `nginx` | The only service published to the host. Host port `5002` maps to port `80` in the container |
| `redis` | Shared counter, with its data stored in the `redis-data` volume |

- `web` builds from the Dockerfile in this folder, depends on `redis` so Redis starts first, and reaches it using the service name `redis` as the hostname. Compose runs an internal DNS server, so service names resolve automatically with no IP addresses to know or hardcode.
- `redis` has no `ports` section. Nothing outside the Docker network needs to talk to Redis directly, so it is left unreachable from the host, which is the safer default.

### The first working version

My first Compose file had only `web` and `redis`, which made `/count` work for the first time. The counter incremented on every refresh, and I confirmed the value was stored in Redis, not in Flask:

```bash
docker compose exec redis redis-cli GET visits
```

The number matched what the page showed.

> ⭐ **ADD IMAGE:** Output of `docker compose ps` showing the services running → `screenshots/07-compose-ps.png`

> ⭐ **ADD IMAGE:** Output of `docker compose exec redis redis-cli GET visits` → `screenshots/08-redis-cli.png`

---

## The Bonus Challenge

### 1. Persistent Storage for Redis

**Goal:** stop Redis's data being wiped whenever the containers are removed.

Anything written inside a container's filesystem is lost when the container is deleted, so the counter went back to 1 after every `docker compose down`. To fix it, I declared a named volume and mounted it at Redis's data directory:

```yaml
redis:
  image: redis:7-alpine
  command: redis-server --appendonly yes
  volumes:
    - redis-data:/data

volumes:
  redis-data:
```

`/data` is where the official Redis image writes its data. The named volume lives outside any individual container's lifecycle, in Docker-managed storage on the host, so it survives container removal and recreation. `--appendonly yes` makes Redis log every write to disk, so the count is safe even if the container is stopped abruptly.

**Verification:** I visited `/count` a few times and noted the number, ran `docker compose down` then `docker compose up -d`, and checked the counter again. It continued from where it left off instead of resetting to 1.

```bash
docker compose exec redis redis-cli GET visits   # before
docker compose down
docker compose up -d
docker compose exec redis redis-cli GET visits   # after
docker volume ls
```

> ⭐ **ADD IMAGE:** Terminal showing the same counter value before and after `docker compose down` / `up` → `screenshots/09-persistence.png`

> ⭐ **ADD IMAGE:** `docker volume ls` showing the `redis-data` volume → `screenshots/10-volume.png`

### 2. Environment Variables

**Goal:** stop hardcoding the Redis connection details, so configuration can change without editing code.

The original connection line baked both values into the code:

```python
cache = redis.Redis(host="redis", port=6379)
```

That only works in an environment matching those exact assumptions. I replaced it with values read from the environment at runtime:

```python
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
cache = redis.Redis(host=REDIS_HOST, port=REDIS_PORT)
```

`os.getenv()` reads a named variable and falls back to a default if it isn't set. The values are supplied from outside the code through a `.env` file, which Compose passes into the container:

```
REDIS_HOST=redis
REDIS_PORT=6379
```

```yaml
web:
  env_file:
    - .env
```

The flow is:

```
.env -> Docker Compose -> web container environment -> os.getenv() -> Redis client
```

`.env` is listed in `.gitignore`, so real settings never reach Git, while `.env.example` is committed as a template showing which variables are needed. This separates **configuration** (values that change per environment) from **code** (logic that stays the same everywhere).

**Verification:** I rebuilt with `docker compose up -d --build` and confirmed the app still connected to Redis, now driven entirely by configuration. I also checked what the running container actually received:

```bash
docker compose exec web env | grep REDIS
```

> ⭐ **ADD IMAGE:** `.env` and `.env.example` open in VS Code → `screenshots/11-env-files.png`

> ⭐ **ADD IMAGE:** Output of `docker compose exec web env | grep REDIS` → `screenshots/12-env-vars.png`

### 3. Scaling the Application (Load Balancing with Nginx)

**Goal:** run several copies of the Flask app and spread traffic between them.

Running multiple replicas meant the fixed host port mapping on `web` had to go, because several containers cannot all bind the same host port. In its place, `web` now uses `expose`, which opens port 5000 only inside the Docker network, where every replica can use it without clashing.

Nginx was added as a reverse proxy in front of the replicas. It publishes host port `5002` and forwards requests to the `web` service. `nginx.conf` defines an `upstream` block naming `web` as the pool of backends:

```nginx
events {}

http {
    upstream flask_app {
        server web:5000;
    }

    server {
        listen 80;

        location / {
            proxy_pass http://flask_app;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
    }
}
```

When Nginx looks up `web`, Docker's DNS returns the address of every replica, and Nginx distributes requests across them. The traffic flow is:

```
localhost:5002 -> Nginx (port 80) -> web replicas (port 5000) -> Redis (port 6379)
```

The stack is started with three replicas:

```bash
docker compose up -d --build --scale web=3
```

> ⭐ **ADD IMAGE:** `docker compose ps` showing 3 `web` containers, 1 `nginx` and 1 `redis` → `screenshots/13-scaled-ps.png`

**Verification:** I sent a batch of requests to `/count` and read the container hostname shown on each response:

```bash
for i in 1 2 3 4 5 6; do curl -s localhost:5002/count | grep "Served by"; done
```

Different container IDs appeared across the responses, confirming Nginx was distributing traffic across the pool rather than sending everything to one instance. The counter kept increasing correctly across all of them, because every replica shares the same Redis.

> ⭐ **ADD IMAGE:** Terminal output showing different container IDs from the `curl` loop → `screenshots/14-load-balancing.png`

> ⭐ **ADD IMAGE:** Browser `/count` page showing "Served by container: ..." → `screenshots/15-served-by.png`

> ⭐ **ADD IMAGE:** `docker compose logs web` showing requests handled by different `web-1`, `web-2`, `web-3` containers → `screenshots/16-web-logs.png`

---

## Challenges Overcome

| Challenge | Cause | Resolution |
|---|---|---|
| `/count` returned a 500 error on the first run | No Redis container existed yet, so the hostname `redis` could not be resolved | Expected at that stage. Adding Redis as a Compose service made its service name resolve |
| Port 5000 unavailable on macOS | The AirPlay Receiver service already listens on port 5000 | Moved Nginx's published host port to `5002` (`"5002:80"`) and left the internal ports unchanged |
| Project files created in the wrong folder | `cd` failed because the new folder only existed on GitHub, so the following `mkdir` and `touch` commands ran in the parent directory | Pulled the repo, removed the empty stray files after checking their size was 0, and recreated the structure using `cd ... && pwd` before creating anything |
| Empty stray files committed to Git | `git add -A` picked up files created in the wrong place | Removed them, committed the cleanup, and started running `git status` before every commit |
| Folder rename confusion | Linux, macOS and GitHub can treat `Challenge` and `Docker-challenge` differently, and Compose names containers and networks after the folder | Ran `docker compose down` before renaming, used `git mv`, and verified with `ls` |
| `docker` not found inside WSL 2 (earlier Windows setup) | Docker Desktop's WSL integration wasn't active for the Ubuntu distro | Installed Docker Engine directly in Ubuntu, added my user to the `docker` group, and used `docker compose` (with a space) |

> ⭐ **ADD IMAGE (optional):** Any error screenshot you want to show, such as the AirPlay port conflict or the "port is already allocated" message → `screenshots/17-troubleshooting.png`

---

## Key Takeaway: Service Names, Not Addresses

The most useful lesson from this project was how containers find each other. At first I treated `localhost` as "the machine", but inside a container `localhost` means that container itself. Flask can only reach Redis because Compose puts both on a private network with built-in DNS, where the service name `redis` resolves to the right container. Container IP addresses change every time a container is recreated, so nothing in the code ever depends on one.

The same idea made scaling possible. Because the Flask containers are stateless (all state lives in Redis), any replica can serve any request. Adding more replicas needed no code changes, only a different `--scale` value and a proxy in front.

Environment variables completed the picture. Hardcoding `redis:6379` worked only because my setup happened to match it. Reading the values from the environment means the same code and image can run on a teammate's machine or a cloud server with different settings, which is the real answer to "it works on my machine".

---

## Running the Project

### Prerequisites

- Git
- Docker (Docker Desktop must be running on macOS and Windows)
- Docker Compose

```bash
docker --version
docker compose version
```

### Steps

```bash
# 1. Clone and enter the project
git clone https://github.com/mustafaDev07/Docker-Learning-.git
cd Docker-Learning-/Docker-challenge

# 2. Create the local environment file
cp .env.example .env

# 3. Start with 3 Flask replicas behind Nginx
docker compose up -d --build --scale web=3

# 4. Check the running containers
docker compose ps
```

### Open the app

- Home: <http://localhost:5002>
- Counter: <http://localhost:5002/count>

Refresh `/count` and watch the number rise while the container name shown on the page changes between replicas.

### Logs and shutdown

```bash
docker compose logs -f          # follow all services
docker compose logs web         # Flask replicas only
docker compose down             # stop, keeps the Redis volume
docker compose down -v          # stop and delete the saved data
```

> ⭐ **ADD IMAGE:** Final screenshot of the full stack running, showing the browser and terminal together → `screenshots/18-final-result.png`

---

## Docker Commands Used

| Command | Purpose |
|---|---|
| `docker build -t name .` | Build an image from the Dockerfile |
| `docker run --rm -p 5002:5000 name` | Run a container and publish a port |
| `docker compose config` | Validate and print the resolved Compose file |
| `docker compose up -d --build --scale web=3` | Build and start in the background with 3 Flask replicas |
| `docker compose ps` | List the project's containers |
| `docker compose logs -f web` | Follow one service's logs |
| `docker compose exec redis redis-cli GET visits` | Read the counter from inside Redis |
| `docker compose exec web env` | Check environment variables inside a container |
| `docker compose restart nginx` | Make Nginx re-resolve the replicas after scaling |
| `docker compose down` | Remove containers and network (volumes kept) |
| `docker compose down -v` | Also delete volumes (data lost) |
| `docker volume ls` | List volumes |

---

## Possible Improvements

- Use a multi-stage build and a production WSGI server such as Gunicorn instead of Flask's development server.
- Add a Compose `healthcheck` for Redis, and make `web` wait for it with `condition: service_healthy`.
- Pin exact image versions instead of floating tags.
- Push the image to Docker Hub or Amazon ECR and reference it with `image:` instead of `build:`.
- Configure Nginx with Docker's resolver so it picks up new replicas without a restart.