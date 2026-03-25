## Universal Performance Testing Template

### Stack

- Locust (HTTP, Kafka, gRPC)
- Pydantic / Pydantic Settings
- Faker
- FastAPI (mock HTTP service)
- Prometheus + Grafana
- GitLab CI

### Prerequisites

- Docker and Docker Compose
- Python 3.12 and `uv`

### Install dependencies
```bash
uv sync
uv run pre-commit install
```

Onboarding helper scripts:
- Windows: `scripts/onboarding.ps1`
- Unix/Mac: `scripts/onboarding.sh`

### Environment

```bash
cp .env.example .env
```

Основные группы переменных:

- `HTTP_TARGET.*` для HTTP-сценариев
- `KAFKA.*` для Kafka-сценариев
- `GRPC.*` для gRPC-сценариев
- `LOGGING.*` и `LOCUST.*` для логирования и раннера

### Run Scenarios

HTTP:

```bash
uv run uvicorn mock_service.http_app:app --host 0.0.0.0 --port 8000
uv run python -m locust -f scenarios/http/smoke/scenario.py --config=scenarios/http/smoke/locust.conf --headless
```

Kafka:

```bash
uv run python -m locust -f scenarios/kafka/example/scenario.py --headless --config=scenarios/kafka/example/locust.conf
```

gRPC:

```bash
uv run python -m mock_service.grpc_server
uv run python -m locust -f scenarios/grpc/echo/scenario.py --headless --users 10 --spawn-rate 2 --run-time 1m --config=scenarios/grpc/echo/locust.conf
```

### Load Profiles

Профили находятся в `shapes/custom_shapes.py`:

- `StepLoadShape`
- `SpikeLoadShape`
- `RampLoadShape`

Пример:

```bash
uv run python -m locust -f scenarios/http/smoke/scenario.py -f shapes/custom_shapes.py --headless --config=scenarios/http/smoke/locust.conf
```

### Reports

`locust.conf` задает:

- HTML: `reports/locust-report.html`
- CSV: `reports/locust-report_*.csv`

### Docker Compose

```bash
docker compose up --build --scale locust-worker=2
```

Сервисы:

- Mock HTTP: `http://localhost:8000`
- Mock gRPC: `localhost:50051`
- Locust web UI: `http://localhost:8089`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`

## Architecture

```mermaid
flowchart LR
  scenario["Scenario (@task)"]
  locustClient["LocustHTTPClient / LocustKafkaProducer"]
  baseClient["HTTPClient / KafkaProducerClient"]
  fire["events.request.fire"]

  scenario --> locustClient
  locustClient --> baseClient
  locustClient --> fire
```

- `scenarios/` описывают поведение `locust.User`
- `clients/` инкапсулирует транспорт
- `contracts/` содержит Pydantic-контракты payload
- `factories/` генерирует тестовые данные
- `tools/seeders/` подготавливает окружение перед стартом нагрузки

### Adding a New Kafka Test

Используйте трехслойный подход:

- `KafkaProducerClient` - транспорт Kafka
- `LocustKafkaProducer` - метрики Locust и timing (`events.request.fire`)
- `Scenario` - только бизнес-логика в `@task`

Основные пути:

| Что | Путь |
|---|---|
| Scenario | `scenarios/kafka/<domain>/scenario.py` |
| Pydantic models | `contracts/<domain>.py` |
| Faker factory | `factories/<domain>_factory.py` |
| Kafka topics | `clients/kafka/topics.py` |
| Seeder (optional) | `tools/seeders/<domain>_seeder.py` |

Быстрый старт: берите за основу `scenarios/kafka/example/scenario.py`.

Краткий чеклист:

1. Добавьте топик в `clients/kafka/topics.py`
2. Создайте модели в `contracts/<domain>.py`
3. Создайте factory в `factories/<domain>_factory.py`
4. Реализуйте сценарий в `scenarios/kafka/<domain>/scenario.py`
5. При необходимости добавьте одноразовый seeder через `events.test_start`

Полная инструкция: [adding_new_kafka_test.md](adding_new_kafka_test.md)

### Quality and Type Checks

```bash
uv run ruff check .
uv run ruff format .
uv run ty check .
```

### Pre-commit

```bash
uv run pre-commit install
uv run pre-commit run --all-files
```

### CI/CD

- GitLab CI: `.gitlab-ci.yml`

### Analytics

```bash
uv run python scripts/upload_locust_results.py --hub-url "$LOAD_TEST_HUB_URL" --scenario "http_smoke" --csv-path reports/locust-report_stats.csv
```
