# auth
Семинарский сервис для модуля Backend-разработка

Нужны Python 3.12 и запущенный Docker с Docker Compose. Все команды выполняются из корня проекта.

## Локальное окружение

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

## Настройки

Параметры локального окружения находятся в `.env` в корне проекта.

В `.env` хранятся параметры PostgreSQL (`PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`),
MongoDB (`MONGO_HOST`, `MONGO_PORT`, `MONGO_DATABASE`, `MONGO_USER`, `MONGO_PASSWORD`, `MONGO_AUTH_DATABASE`)
и его веб-интерфейса (`MONGO_EXPRESS_PORT`, `MONGO_EXPRESS_USER`, `MONGO_EXPRESS_PASSWORD`).
Настройки MinIO используют переменные `MINIO_HOST`, `MINIO_PORT`, `MINIO_ROOT_USER`,
`MINIO_ROOT_PASSWORD`, `MINIO_BUCKET` и `MINIO_UI_PORT`.
Имена `PG*` стандартны для PostgreSQL, поэтому те же значения используются в миграциях.

Compose автоматически читает `.env`, Python-клиенты загружают его через `settings.py`.
Переменные, уже заданные в окружении, имеют приоритет.

## База данных

Запустить PostgreSQL 16 и дождаться готовности:

```sh
docker compose up -d --wait postgres
```

Параметры подключения сервиса и миграций берутся из переменных `PG*` в `.env`.
Внутри контейнера PostgreSQL слушает порт `5432`. Данные сохраняются в Docker volume `pg_data`.

## MongoDB и веб-интерфейс

Запустить MongoDB 7.0 и mongo-express:

```sh
docker compose up -d --wait mongo mongo-express
```

Веб-интерфейс доступен по адресу `http://localhost:<MONGO_EXPRESS_PORT>`. Логин и пароль заданы в `MONGO_EXPRESS_USER` и `MONGO_EXPRESS_PASSWORD`.
Для подключения к MongoDB с компьютера используйте параметры `MONGO_*` из `.env`.
Внутри сети Compose адрес MongoDB — `mongo:27017`.
Порты MongoDB и веб-интерфейса доступны только на локальном компьютере. Данные сохраняются в Docker volume `mongo_data`.
Учётные записи баз создаются при первом запуске с пустыми volumes; изменение пароля в `.env` не меняет пароль в существующей БД.

Python-сервис запускается локально, как описано ниже. Клиент MongoDB использует базу из `MONGO_DATABASE`, профили хранятся в коллекции `user_profiles`.
Доступные коллекции описаны протоколом `MongoDatabase` в `clients/mongo.py`.
Коллекция `user_profiles` имеет тип `AsyncCollection[UserProfileDocument]`; поля документа описаны через `TypedDict` рядом с протоколом в `clients/mongo.py`.

Для локального окружения используется MongoDB 7.0: MongoDB 8.0 отказывается запускаться с ядром текущей Docker VM `7.0.0-22-generic`
из-за [известной несовместимости TCMalloc с ядрами Linux 6.19–7.0.13](https://jira.mongodb.org/browse/SERVER-121912).

## MinIO и веб-интерфейс

Запустите MinIO и S3 Manager:

```sh
docker compose up -d --wait minio minio-ui
```

При первом запуске Docker собирает MinIO `RELEASE.2025-10-15T17-29-55Z` из исходников по `docker/minio/Dockerfile`.
Сборка скачивает зависимости Go и может занять несколько минут. Для повторной сборки используйте `docker compose build minio`.

S3 API доступен локально на `http://localhost:9000`, S3 Manager — на `http://localhost:9001`.
В сети Compose веб-интерфейс подключается к `minio:9000` с учебной парой `admin` / `admin123` из `.env`.
Приложение при старте проверяет бакет из `MINIO_BUCKET` и создаёт его при необходимости. Значение по умолчанию — `profile-files`.
Данные MinIO сохраняются в Docker volume `minio_data`.

Для запуска всех сервисов используйте `docker compose up -d --wait`.

## Миграции

После запуска БД применить все миграции:

```sh
dotenv run --no-override -- pgmigrate -d db -t latest migrate
```

Команда загружает переменные из `.env` и читает SQL-файлы из `db/migrations/`.
В `db/migrations.yml` строка подключения оставлена пустой: PostgreSQL использует переменные `PG*` из окружения.
Имена файлов должны иметь формат `V<версия>__<описание>.sql` с двумя подчёркиваниями, например `V001__initial.sql`.
Уже применённые миграции повторно не выполняются.

Проверить состояние миграций:

```sh
dotenv run --no-override -- pgmigrate -d db info
```

## Тесты

Все тесты сервиса при активированном `.venv`, запущенных PostgreSQL, MongoDB, MinIO и Redis и применённых миграциях:

```sh
python -m pytest tests
```


Запустить интеграционные тесты:

```sh
pytest tests -m integration
```

Юнит-тесты репозитория и проверки JWT запускаются без контейнеров:

```sh
pytest tests -m "not integration"
```

Тесты хранилища (`tests/test_postgres_storage.py`) учитывают существующих пользователей в БД.
Фикстура `stored_user` создаёт пользователя с уникальным email и удаляет его после теста, в том числе при его падении.
HTTP-тесты (`tests/test_users.py`) пока ожидают пустую таблицу `account`; запускайте их до ручного создания пользователей.
Тестовые пользователи HTTP-тестов удаляются при завершении тестов.
Отдельно запускать HTTP-сервис для тестов не нужно.
Тесты профиля (`tests/test_profiles.py`) проверяют создание, чтение, полную замену полей, удаление вместе с аккаунтом и ошибки HTTP-ручек с настоящими PostgreSQL и MongoDB.
Тесты файлов (`tests/test_user_files.py`) проверяют сохранение JSON в MinIO, обработку дубликатов, список файлов пользователя и удаление.
Тест в `tests/test_errors.py` проверяет, что ошибка удаления профиля не приводит к удалению аккаунта.

## Авторизация

Для входа и обновления токенов нужен Redis (`docker compose up -d --wait redis`).
Ключ подписи JWT задаётся обязательной переменной окружения `JWT_SECRET`.

1. Зарегистрируйтесь через `POST /users/` с полями `name`, `email` и `password`.
2. Передайте `email` и `password` в `POST /login`. В ответе придут JWT пользователя в HttpOnly-cookie
   `x-user-token` на сутки и токен обновления в заголовке `x-refresh-token` на двое суток.
3. Для обновления передайте `x-refresh-token` в заголовке `POST /refresh_token`. Cookie для этого не нужна.
   Redis хранит токен обновления с TTL. Команда `GETDEL` за один раз читает и удаляет его.
   Если аккаунт активен, сервис выдаёт новую пару. Повторный запрос со старым токеном вернёт `401`.

Кроме этих трёх ручек, без авторизации доступны `GET /users/`, `GET /users/{user_id}` и все ручки `/demo/*`.
На остальных прикладных ручках middleware проверяет подпись, тип и срок действия JWT.
Мониторинг (`GET /` и `GET /metrics`) и документация FastAPI доступны без входа.

**Почему нельзя отозвать JWT досрочно?** При проверке токена пользователя сервис не обращается в Redis.
Пока ключ подписи прежний, токен проходит проверку до `exp`, даже если удалить токен обновления.
Отдельные операции по-прежнему проверяют существование и активность аккаунта.
Для досрочного отзыва можно хранить в Redis идентификаторы действующих JWT (`jti`) с TTL до `exp`,
проверять их на каждом запросе и удалять при отзыве доступа.

Подпись защищает JWT от подмены. Содержимое payload открыто для чтения. Перехватив токен,
злоумышленник видит `exp` и знает, сколько времени осталось для атаки. Передавайте токены по HTTPS.

## Расширенный профиль пользователя

Аккаунты хранятся в PostgreSQL, расширенные профили — в MongoDB.
Поле `_id` документа профиля равно ID пользователя, поэтому у аккаунта может быть только один профиль.
В ответах API этот идентификатор называется `user_id`. Сторадж возвращает данные с `user_id` вместо MongoDB `_id`.
В теле `PUT` идентификатор передавать не нужно: он определяется по текущему пользователю.
При удалении аккаунта удаляется и его профиль.
Поля профиля разделены на `customization` (тема и язык) и `personDetails` (биография, интересы и контакты).
Оба раздела сохраняются в MongoDB в том же виде. Сторадж формирует MongoDB-документы для записи и возвращает обычные данные профиля.
Репозиторий создаёт из этих данных `UserProfileModel`, включая вложенные модели разделов.
MongoDB-типы используются только внутри стораджа и клиента. Сервисы и обработчики работают с моделями приложения.

Логика разделена между тремя сервисами:

- `UserService` работает только с аккаунтами через `UserRepository`.
- `UserProfileService` работает только с профилями через `UserProfileRepository`.
- `UserManagementService` вызывает оба сервиса: проверяет `is_active` перед чтением и сохранением профиля, а также управляет совместным удалением.

Зависимость `CurrentUserDepend` берёт проверенный ID из `request.state.user_id` и получает пользователя через `UserService`.
Обработчики получают готовый `UserModel` и передают его в менеджер, поэтому повторное чтение аккаунта не требуется.
Отсутствующая или некорректная cookie даёт `401`, неизвестный пользователь — `404`.

При удалении `UserManagementService` сначала удаляет профиль и после этого аккаунт.
Отсутствие профиля не мешает удалению. Если удалить профиль не удалось, аккаунт сохраняется.
Операции в двух базах не объединены в транзакцию: если удаление аккаунта завершится ошибкой, пользователь останется без профиля, а удаление можно повторить.

Обработчики профиля находятся в отдельном роутере `routers/profile.py`, подключённом с префиксом `/profile`.

Ручки используют cookie `x-user-token`, которую устанавливает `/login`:

- `GET /profile/` — получить данные текущего аккаунта.
- `GET /profile/details` — получить расширенный профиль. Если пользователь или профиль не найден, возвращается `404`.
- `PUT /profile/details` — создать или полностью заменить расширенный профиль. Оба раздела и все пять полей внутри них обязательны:

```json
{
  "customization": {
    "theme": "dark",
    "language": "ru"
  },
  "personDetails": {
    "biography": "Изучаю backend-разработку",
    "interests": ["python", "databases"],
    "contacts": {
      "telegram": "https://t.me/example"
    }
  }
}
```

Биографию можно очистить пустой строкой, интересы — пустым массивом, контакты — пустым объектом.
Без корректной cookie ручки возвращают `401`, без обязательного поля в `PUT` — `422`.
Для неактивного пользователя (`is_active=False`) чтение и сохранение расширенного профиля возвращают `403` с сообщением «Пользователь неактивен».

## JSON-файлы пользователя

`POST /profile/files` принимает имя `filename` и значение JSON `data`. В MinIO записывается значение `data` с типом `application/json`.
Успешное создание возвращает `201` с `filename` и `object_key`. Если имя уже занято, возвращается `409`.
`GET /profile/files` возвращает массив имён файлов текущего пользователя.
`DELETE /profile/files/{filename}` возвращает `204`, в том числе если файла уже нет.
Передавайте имя файла без пути. Для неактивного аккаунта все три операции возвращают `403`.

Сохраните значение cookie `x-user-token` из ответа `/login` в переменной `USER_TOKEN`.

```sh
curl -X POST --cookie "x-user-token=$USER_TOKEN" \
  -H 'Content-Type: application/json' \
  --data '{"filename":"settings.json","data":{"theme":"dark"}}' \
  http://localhost:8003/profile/files

curl --cookie "x-user-token=$USER_TOKEN" http://localhost:8003/profile/files

curl -X DELETE --cookie "x-user-token=$USER_TOKEN" http://localhost:8003/profile/files/settings.json
```

В S3 Manager откройте бакет `profile-files` и папку `user/{user_id}`. Ключ объекта имеет вид `user/{user_id}/{filename}`.
MinIO проверяет условие `If-None-Match: *` при записи. При конфликте сторадж поднимает `FileAlreadyExistsError`.

## Сервис

При активированном `.venv`, запущенных базах и MinIO и применённых миграциях запустить сервис на http://localhost:8003:

```sh
python main.py
```

## Остановка контейнеров

```sh
docker compose down
```

Данные PostgreSQL, MongoDB и MinIO в volumes сохраняются и будут доступны после следующего `docker compose up -d --wait`.

## Семинар 5. Фоновые задачи

Регистрация пользователя запускает три фоновых процесса:

- аналитика после ответа клиенту (`BackgroundTasks`, задание 2);
- событие `user.registered` пишется в таблицу `outbox` в одной транзакции с аккаунтом,
  `jobs/outbox_relay.py` публикует его в Kafka (задание 3.1);
- `jobs/consumer.py` читает топик и отправляет приветственное письмо (задания 3.2–3.4).

Письма и аналитика фейковые: они пишутся в `logs/emails.jsonl` и `logs/analytics.jsonl`.
Домен `@flaky.test` первые две попытки падает с временной ошибкой, `@fail.test` падает всегда.

### Подготовка

```sh
python -m pip install -r requirements.txt
docker compose up -d --wait
sh docker/redpanda/create_topics.sh
dotenv run --no-override -- pgmigrate -d db -t latest migrate
python main.py
```

Kafka (Redpanda) доступна на `localhost:9092`, Redpanda Console на http://localhost:8080.
Фоновые процессы запускаются в отдельных терминалах из корня проекта:

```sh
python -m jobs.outbox_relay
python -m jobs.consumer
```

Сквозная проверка: `python check_jobs.py`.

### Задание 1. Cron-мониторинг API

Реализуйте `check` и `write_log` в `jobs/healthcheck.py` и поставьте скрипт в cron по примеру из `jobs/crontab.example`.

Приёмка: в `logs/health.log` каждую минуту появляется строка с `latency_ms`.
Если остановить сервис, в строке будут `"ok": false` и текст ошибки.

### Задание 2. Фоновая задача в приложении

В `routers/users.py` перенесите `track_registration` в `BackgroundTasks`.

Приёмка: `check_jobs.py` показывает ответ регистрации быстрее 100 мс,
а запись в `logs/analytics.jsonl` появляется через `ANALYTICS_DELAY_S` секунд.

### Задание 3. Outbox, Kafka, ошибки и DLQ

1. Реализуйте `publish_batch` в `jobs/outbox_relay.py`. Проверьте, что при остановленной Kafka
   (`docker compose stop redpanda`) регистрация работает, а событие доходит после `docker compose start redpanda`.
2. Сделайте `handle_event` в `jobs/consumer.py` идемпотентным через таблицу `processed_events`.
3. Добавьте retry с exponential backoff и jitter для `TemporaryMailError` (`backoff_delay`, `handle_with_retry`).
4. Отправляйте необработанные сообщения в `users.events.dlq` с причиной ошибки (`send_to_dlq`).

Приёмка (`python check_jobs.py`): одно письмо на каждого пользователя, включая повторно опубликованное событие;
для `@flaky.test` в логах три попытки; в DLQ ровно одно сообщение для `@fail.test`.
В Redpanda Console события одного пользователя лежат в одной партиции.

### Бонус

Реализуйте `jobs/outbox_cleanup.py`: чистка опубликованных строк outbox под `pg_try_advisory_lock`.
Запустите две копии одновременно: работу должна сделать только одна.

## Семинар 7. Надёжность системы

Сервис отдаёт метрики Prometheus на `GET /metrics`. Prometheus собирает их каждые 5 секунд,
Grafana показывает дашборд «Семинар 7: надёжность». Для демо добавлены:

- сервис-зависимость `dependency` (Docker, порт `8004`): иногда отвечает 503 и может тормозить;
- `GET /demo/dependency` — вызов зависимости с ретраями, стратегия задаётся `RETRY_MODE` (`bad` или `good`);
- `GET /demo/leak?kb=256` — искусственная утечка памяти, работает при `LEAK_ENABLED=1`;
- нагрузочный тест `load/k6.js`, k6 запускается в Docker, устанавливать его не нужно.

### Подготовка

```sh
python -m pip install -r requirements.txt
docker compose up -d --wait
python main.py
```

- Grafana: http://localhost:3000 (без логина), дашборд «Семинар 7: надёжность» открывается на главной.
- Prometheus: http://localhost:9090, в Status → Targets цели `app` и `dependency` должны быть в состоянии UP.

Сервис запущен локально, а Prometheus — в Docker и ходит к нему через `host.docker.internal:8003`.

Нагрузка (сценарии `pool`, `pool_closed`, `dependency`, `leak`):

```sh
docker compose run --rm k6 run -e SCENARIO=pool /scripts/k6.js
```

Частоту и длительность можно поменять: `-e RATE=100 -e DURATION=2m`.

### Ручки демо в `.env`

| Переменная | Что делает | Применить |
|---|---|---|
| `DB_SLEEP_MS` | задержка каждого запроса к PostgreSQL | перезапустить сервис |
| `PG_POOL_MAX` | размер пула PostgreSQL | перезапустить сервис |
| `PG_POOL_ACQUIRE_TIMEOUT_S` | сколько ждать свободное соединение, `0` — бесконечно | перезапустить сервис |
| `RETRY_MODE` | `bad` — мгновенные ретраи, `good` — с backoff | перезапустить сервис |
| `LEAK_ENABLED` | включает `/demo/leak` | перезапустить сервис |
| `DEPENDENCY_FAIL_RATE` | доля ответов 503 у зависимости | `docker compose up -d dependency` |
| `DEPENDENCY_SLEEP_MS` | задержка ответа зависимости | `docker compose up -d dependency` |

### Задание 1. RED-метрики

Объявите метрики в `observability/metrics.py` и соберите их в `observability/middleware.py`:
`http_requests_total`, `http_request_duration_seconds`, `http_in_flight_requests`.

Приёмка: на дашборде появились RPS, доля 5xx и p50/p95/p99.
Запросы к `/users/1`, `/users/2`, … не увеличивают панель «Временных рядов http_requests_total».

### Задание 2. Насыщение пула

Добавьте метрики пула в `get_pg_connection` (`clients/postgres.py`): `pg_pool_waiters`, `pg_pool_in_use`,
`pg_pool_acquire_seconds`. Затем таймаут ожидания соединения из `PG_POOL_ACQUIRE_TIMEOUT_S`.

Приёмка: при `DB_SLEEP_MS=200` и сценарии `pool` на дашборде занятые соединения упираются в размер пула,
растёт число ожидающих и p99. С `PG_POOL_ACQUIRE_TIMEOUT_S=1` запросы перестают висеть и быстро получают ошибку.

### Задание 3. Ретраи

Реализуйте `backoff_delay` и `call_with_good_retries` в `services/dependency.py`:
не больше `MAX_ATTEMPTS` попыток, только временные ошибки, exponential backoff с jitter, общий дедлайн `CALL_DEADLINE_S`.

Приёмка: при `DEPENDENCY_FAIL_RATE=0.5` и сценарии `dependency` с `RETRY_MODE=good`
ретраев в секунду и нагрузка на зависимость заметно меньше, чем с `RETRY_MODE=bad`.

### Задание 4. Блокировка event loop

В `dependency/main.py` задержка ответа сделана так, что блокирует event loop. Исправьте и пересоберите:
`docker compose up -d --build dependency`.

Приёмка: при `DEPENDENCY_SLEEP_MS=200` и `RATE=10` p50 зависимости около 200 мс, а не секунды.
