# Load-testing template (Locust: HTTP, gRPC, Kafka)

[![CI](https://github.com/Clorhexidinum/performance_tests/actions/workflows/ci.yml/badge.svg)](https://github.com/Clorhexidinum/performance_tests/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB.svg)

A starting point for load tests that you fork and adapt to your service. It ships with:

- one **scenario per protocol** (`scenarios/http/smoke`, `scenarios/grpc/echo`, `scenarios/kafka/example`) built on small, typed client layers that report every request to Locust the same way;
- reusable **load profiles** (`profiles/*.conf`): smoke, constant RPS, ramp, spike, step;
- **mock services** to run everything locally, a **Docker Compose** stack with Locust master/workers, Kafka, Prometheus and Grafana;
- a **GitLab CI** pipeline (lint, types, tests, load jobs), `ruff`, `ty`, `pytest` and `pre-commit`.

## Stack

Python 3.12, [uv](https://docs.astral.sh/uv/), Locust 2.43, httpx, grpcio + protobuf (generated stubs), confluent-kafka, FastAPI/uvicorn (mocks), pydantic-settings, Faker, ruff, ty, pytest, pre-commit, Prometheus + [locust_exporter](https://github.com/ContainerSolutions/locust_exporter) + Grafana.

## Quickstart

```bash
uv sync                                   # creates .venv with all dependencies
uv run python scripts/bootstrap.py        # .env from the example, reports/, proto stubs, pre-commit hook
```

Then, in two terminals:

```bash
uv run uvicorn mock_service.http_app:app --port 8000
uv run locust -f scenarios/http/smoke/scenario.py --config profiles/smoke.conf
```

The run is headless (see `locust.conf`), lasts one minute and writes `reports/http-smoke.smoke.html`. Add `--headful` for the web UI at <http://localhost:8089>, `--csv reports/http-smoke` for CSV files.

The other two scenarios:

```bash
# gRPC
uv run python -m mock_service.grpc_server
GRPC__TARGET=localhost:50051 uv run locust -f scenarios/grpc/echo/scenario.py --config profiles/smoke.conf

# Kafka (needs a broker; the compose one listens on localhost:9092)
docker compose --profile kafka up -d kafka
KAFKA__BOOTSTRAP_SERVERS=localhost:9092 KAFKA__ENSURE_TOPICS=true \
  uv run locust -f scenarios/kafka/example/scenario.py --config profiles/constant_100rps_5m.conf
```

On Windows PowerShell set variables with `$env:GRPC__TARGET="localhost:50051"` or put them in `.env`.

## Scenarios and profiles

Every run is `locust -f <scenario> --config <profile>`. Scenarios describe *what* to do, profiles describe *how much*.

| Scenario | User class | Talks to | Needs |
|---|---|---|---|
| `scenarios/http/smoke/scenario.py` | `HttpSmokeUser` | `GET /`, `POST /api/v1/items`, `GET /api/v1/items/{id}` | `--host` (default `http://127.0.0.1:8000` in `locust.conf`) |
| `scenarios/grpc/echo/scenario.py` | `GrpcEchoUser` | `example.v1.EchoService/Ping` | `GRPC__TARGET` |
| `scenarios/kafka/example/scenario.py` | `KafkaExampleUser` | topic `example-service.events.inbox` | `KAFKA__BOOTSTRAP_SERVERS` |

| Profile | Users | Pacing per user | Duration | Shape |
|---|---|---|---|---|
| `smoke` | 2 | random 0.5–1.5 s between tasks | 1 min | none |
| `constant_100rps_5m` | 10 | 10 iterations/s → 100 RPS total | 5 min | none |
| `ramp` | 0 → 100 at 0.5 users/s | 1 iteration/s | 10 min | native ramp (low spawn rate) |
| `spike` | 10, then 100 from 60 s for 30 s | 1 iteration/s | 3 min | `--load-shape spike` |
| `step` | +10 every 60 s up to 50 | 1 iteration/s | 5 min | `--load-shape step` |

Profiles are plain Locust config files, so every key is also a command-line flag and a `LOCUST_*` variable. Precedence: command line > environment > `--config` profile > `locust.conf` > defaults. Template-specific options (registered in `tools/locust/options.py`):

| Option | Meaning |
|---|---|
| `--user-rps` | target iterations per second **per user** (`constant_throughput`); `0` disables it |
| `--wait-min` / `--wait-max` | random think time between tasks when `--user-rps` is 0 |
| `--load-shape none|step|spike` | custom shape; `step-users`, `step-duration`, `spike-users`, `spike-start`, `spike-duration` configure it |
| `--profile` | label written into report names |

Overriding on the fly: `uv run locust -f ... --config profiles/step.conf --run-time 2m --step-duration 20`.

Reports: HTML goes to `reports/<protocol>-<scenario>.<profile>.html` unless `--html` is given; CSV needs `--csv <prefix>` (Locust creates the CSV writer before our defaults can run).

## Configuration

Settings come from environment variables or `.env` (see `.env.example`). Nested keys use a double underscore. Only the sections a scenario uses have to be set; a missing section fails at startup with the variable name.

| Variable | Default | Used by |
|---|---|---|
| `LOCUST_HOST` (or `--host`, `host =` in `locust.conf`) | `http://127.0.0.1:8000` | HTTP base URL |
| `HTTP__TIMEOUT` | `10` | httpx timeout, seconds |
| `HTTP__VERIFY_SSL` | `true` | TLS verification |
| `GRPC__TARGET` | – (required by gRPC scenarios) | `host:port` |
| `GRPC__TIMEOUT` | `5` | per-RPC deadline, seconds |
| `GRPC__USE_TLS` | `false` | TLS channel with system roots |
| `KAFKA__BOOTSTRAP_SERVERS` | – (required by Kafka scenarios) | comma-separated `host:port` |
| `KAFKA__SECURITY_PROTOCOL` | `PLAINTEXT` | `PLAINTEXT`, `SSL`, `SASL_PLAINTEXT`, `SASL_SSL` |
| `KAFKA__SASL_MECHANISM`, `KAFKA__SASL_USERNAME`, `KAFKA__SASL_PASSWORD` | – | SASL credentials |
| `KAFKA__LINGER_MS` / `KAFKA__DELIVERY_TIMEOUT_MS` | `5` / `30000` | batching delay / `message.timeout.ms` |
| `KAFKA__ENSURE_TOPICS` | `false` | create the scenario's topics on test start (local brokers) |
| `LOCUST_LOGLEVEL`, `LOCUST_USER_RPS`, `LOCUST_LOAD_SHAPE`, ... | – | any Locust or template option as a variable |

Load parameters (users, spawn rate, run time) live in profiles, not in `.env`.

## Docker Compose

```bash
docker compose up --build                                   # mocks, Locust master + worker, Prometheus, Grafana
SCENARIO=grpc/echo PROFILE=ramp WORKERS=2 docker compose up --build
LOCUST_AUTOSTART=true LOCUST_AUTOQUIT=30 docker compose up   # start immediately, keep the UI, exit after run-time
docker compose --profile kafka up -d kafka                   # local Kafka (kafka:29092 inside, localhost:9092 outside)
SCENARIO=kafka/example docker compose --profile kafka up --build
docker compose run --rm locust-headless                      # one-shot headless run, reports in ./reports
docker compose down -v                                       # also drops Prometheus/Grafana data
```

| Service | URL |
|---|---|
| Locust web UI | <http://localhost:8089> (start form pre-filled from the profile) |
| Grafana | <http://localhost:3000> (anonymous viewer; admin/admin to edit), dashboard "Locust overview" |
| Prometheus | <http://localhost:9090> |
| locust_exporter metrics | <http://localhost:9646/metrics> |
| mock HTTP / mock gRPC | <http://localhost:8000> / `localhost:50051` |

Containers reach the mocks by service name (`LOCUST_HOST=http://mock-http:8000`, `GRPC__TARGET=mock-grpc:50051`, `KAFKA__BOOTSTRAP_SERVERS=kafka:29092`). Your local `.env` is **not** passed into containers; to load-test a real system from compose, add a `docker-compose.override.yaml` that overrides those variables. On Linux, make `./reports` writable for uid 10001 (`chmod 777 reports`) or run with `user: "${UID}:${GID}"`.

## CI

Two pipelines ship with the template:

- **GitHub Actions** (`.github/workflows/ci.yml`): on every push and pull request runs ruff, ty, pytest and the stub freshness check, then a 20-second Locust smoke run of the HTTP and gRPC scenarios against the mocks. This is what the badge above reports.
- **GitLab CI** (`.gitlab-ci.yml`) for teams that run GitLab: the same checks plus real load jobs.

GitLab pipeline in detail:

- **check** stage on every branch and merge request: `ruff check` (with a code-quality report), `ruff format --check`, `ty check`, `pytest` (JUnit report), protobuf stubs up to date.
- **load** stage: `load_http`, `load_grpc` (against the mocks, with a readiness wait) and `load_kafka` (single-node Kafka as a service container). They run automatically on scheduled and web-triggered pipelines and manually on the default branch. `PROFILE` selects the profile; each job uploads `reports/<job>*` as artifacts.

For real environments set `LOCUST_HOST`, `GRPC__TARGET`, `KAFKA__*` as protected CI/CD variables and drop the mock services from `before_script`.

## Project layout

```
clients/            transport layer per protocol
  http/             HttpClient, LocustHttpClient (verb + path in stats, 4xx/5xx = failure), ExampleApi facade
  grpc/             create_channel(), LocustGrpcInterceptor (every RPC measured), EchoClient facade
  kafka/            KafkaProducer, LocustKafkaProducer (delivery report -> Locust), ensure_topics(), topics
config/             pydantic-settings: HTTP__*, GRPC__*, KAFKA__* sections, get_settings()
contracts/          pydantic models of payloads (ExampleEvent, ExampleMessage)
factories/          Faker-based generators returning complete contracts
mock_service/       FastAPI HTTP mock and gRPC echo server
monitoring/         Prometheus config, Grafana datasource and dashboard provisioning
profiles/           load profiles (Locust config files)
proto/              .proto sources and the committed generated stubs
scenarios/          <protocol>/<name>/scenario.py - Locust User classes only
scripts/            bootstrap.py, generate_proto.py, wait_for.py
tests/              pytest suite (no live services required)
tools/locust/       measured_request(), profile options, ProfileShape, base users, typed task sets
tools/seeders/      one-off data preparation on test start
locust.conf         shared defaults (host, headless, stop-timeout, loglevel)
```

## Adapting to your project

1. **HTTP**: replace `ExampleEndpoint` and `ExampleApi` in `clients/http/` with your endpoints (use `name="/items/{id}"` for paths with identifiers), write your `User` on `HttpBaseUser`, point `--host` at your service.
2. **gRPC**: drop your `.proto` files into `proto/`, run `uv run python scripts/generate_proto.py`, write a facade like `EchoClient` on the generated stub; every RPC through `self.channel` is measured automatically.
3. **Kafka**: add topics to `clients/kafka/topics.py`, models to `contracts/`, generators to `factories/`, and a `User` on `KafkaBaseUser` with `topics = (...)` and `self.producer.produce(topic, payload)`.
4. **Profiles**: copy a file in `profiles/`, change users / run-time / `user-rps`; extend `tools/locust/shape.py` and `options.py` if you need another shape.
5. **Seeding**: implement a `test_start` listener like `tools/seeders/example_seeder.py` with the unmeasured client.
6. Remove `mock_service/` and the mock jobs from CI/compose once you target a real system; update the Grafana dashboard's endpoint names if you filter by them.
7. Delete what you do not use (a protocol, its settings section, its tests) - each protocol is self-contained.

## Development

```bash
uv run ruff check . && uv run ruff format .
uv run ty check
uv run pytest
uv run pre-commit run --all-files
uv run python scripts/generate_proto.py --check
```

Conventions: docstrings in English (Google style), type hints on public code, no `print` outside `scripts/`. `tools/locust/measure.py` is the only place that fires Locust `request` events; all protocols share its semantics (monotonic timing, record and re-raise, `response_length` = response body / message size / produced bytes).

## Troubleshooting

- **`SettingsError: ... set KAFKA__BOOTSTRAP_SERVERS`** (or `GRPC__TARGET`): the scenario needs that section; export the variable or add it to `.env`.
- **`You must specify the target with --host`**: HTTP scenarios take the base URL from `--host` / `LOCUST_HOST`, not from `.env`.
- **Old `.env` with `HTTP_TARGET.HOST`-style keys**: dotted keys are ignored; rename them to the `__` form from `.env.example`.
- **First requests take ~2 s on Windows**: use `127.0.0.1` instead of `localhost` (IPv6 fallback), as `locust.conf` does.
- **`unrecognized arguments: --spaw-rate`**: a typo in a profile; every key must be a Locust or template option.
- **Kafka `Connection refused` / 100 % `KafkaDeliveryError`**: no broker at `KAFKA__BOOTSTRAP_SERVERS`; start `docker compose --profile kafka up -d kafka` (host: `localhost:9092`, containers: `kafka:29092`).
- **Grafana shows nothing**: the exporter reads the master's web UI, so the master must run with the UI (`--headful`, as compose does) and a test must be running.
- **Docker on Linux cannot write `reports/`**: the image runs as uid 10001; `chmod 777 reports` or override `user:`.
- **CRLF warnings on Windows**: `.gitattributes` normalises to LF; run `git add --renormalize .` once after upgrading.

## Architecture

```mermaid
flowchart LR
  profile["profiles/*.conf<br/>users, spawn-rate, run-time, user-rps, load-shape"] --> locust["Locust runner"]
  locust --> user["scenario User<br/>(HttpBaseUser / GrpcBaseUser / KafkaBaseUser)"]
  user --> facade["typed facade<br/>ExampleApi / EchoClient / topics"]
  facade --> wrapper["Locust-aware transport<br/>LocustHttpClient / LocustGrpcInterceptor / LocustKafkaProducer"]
  wrapper --> transport["httpx / grpc channel / confluent_kafka"]
  wrapper --> measure["tools.locust.measure<br/>measured_request()"]
  measure --> events["environment.events.request"]
  events --> stats["stats, CSV/HTML reports,<br/>locust_exporter -> Prometheus -> Grafana"]
```

## License

[MIT](LICENSE).
