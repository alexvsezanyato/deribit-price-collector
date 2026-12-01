# Deribit Price Collector

Раз в минуту сервис получает индексные цены `btc_usd` и `eth_usd` с Deribit и сохраняет их в PostgreSQL. Через FastAPI можно получить историю цен, последнюю запись или выборку за период.

## Запуск

Для запуска нужны Docker с Compose v2 и доступ к публичному API Deribit.

```bash
git clone https://gitlab.com/vsezanyato/deribit-price-collector.git
cd deribit-price-collector
cp .env.example .env
docker compose up -d --build
```

Compose запускает миграции Alembic перед стартом API и сборщика. Настройки подключения, тикеры и интервал сбора задаются в `.env`. [Пример настроек](.env.example)

Примерно через минуту после запуска проверьте, появилась ли первая цена. Пока записей нет, запрос вернёт `404`.

```bash
curl -i 'http://localhost:8000/prices/latest?ticker=btc_usd'
```

Если цена не появилась, посмотрите логи командой `docker compose logs --tail=30 beat worker`. Для остановки выполните `docker compose down`. Данные сохранятся в томе PostgreSQL.

## API

Все три метода принимают обязательный query-параметр `ticker` со значением `btc_usd` или `eth_usd`. После запуска запросы можно выполнить в [Swagger UI](http://localhost:8000/docs).

| Метод | Результат |
| --- | --- |
| `GET /prices` | Вся история тикера от старых записей к новым |
| `GET /prices/latest` | Последняя запись |
| `GET /prices/by-date` | Записи за период с включительными границами `date_from` и `date_to`. Можно указать одну границу |

Запись содержит `ticker`, `price` и `timestamp` (UNIX-время в секундах). Оба списочных метода поддерживают `limit` и `offset`. Границы периода принимают ISO 8601 или UNIX-время. Даты без часового пояса считаются UTC.

```bash
curl 'http://localhost:8000/prices/by-date?ticker=eth_usd&date_from=2026-12-01T00:00:00Z'
```

## Тесты

Для локальной проверки нужен Python 3.12+. Тесты репозитория используют SQLite, а тесты клиента — локальный HTTP-сервер.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
ruff check . && ruff format --check .
pytest -q
```

Эти же проверки выполняет [GitLab CI](.gitlab-ci.yml) при отправке коммитов.

## Design decisions

- Celery Beat ставит задачи по расписанию через Redis. Сбор выполняет отдельный worker, поэтому доступность API не зависит от времени ответа биржи.
- Клиент на aiohttp запрашивает обе цены параллельно. Сборщик присваивает им общее время и записывает одной транзакцией, чтобы при сбое одного запроса в истории не осталось неполной пары.
- Цена хранится как `NUMERIC(20, 8)`, время — как `BIGINT`. Индекс по `(ticker, timestamp)` ускоряет поиск последней цены и выборку за период.
- Сборщик и сервис чтения получают зависимости через конструктор. В тестах клиент биржи и репозиторий можно подменить.
