import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(Path(__file__).with_name('.env'))

POSTGRES_HOST = os.environ['PGHOST']
POSTGRES_PORT = int(os.environ['PGPORT'])
POSTGRES_DATABASE = os.environ['PGDATABASE']
POSTGRES_USER = os.environ['PGUSER']
POSTGRES_PASSWORD = os.environ['PGPASSWORD']

REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', '6379'))

JWT_SECRET = os.environ['JWT_SECRET']

MONGO_HOST = os.environ['MONGO_HOST']
MONGO_PORT = int(os.environ['MONGO_PORT'])
MONGO_DATABASE = os.environ['MONGO_DATABASE']
MONGO_USER = os.environ['MONGO_USER']
MONGO_PASSWORD = os.environ['MONGO_PASSWORD']
MONGO_AUTH_DATABASE = os.environ['MONGO_AUTH_DATABASE']

MINIO_ENDPOINT_URL = f"http://{os.environ['MINIO_HOST']}:{os.environ['MINIO_PORT']}"
MINIO_ROOT_USER = os.environ['MINIO_ROOT_USER']
MINIO_ROOT_PASSWORD = os.environ['MINIO_ROOT_PASSWORD']
MINIO_BUCKET = os.environ['MINIO_BUCKET']

KAFKA_BOOTSTRAP = os.environ['KAFKA_BOOTSTRAP']
USERS_TOPIC = os.environ['USERS_TOPIC']
USERS_DLQ_TOPIC = os.environ['USERS_DLQ_TOPIC']
CONSUMER_GROUP = os.environ['CONSUMER_GROUP']

SERVICE_URL = os.environ['SERVICE_URL']
# Искусственные задержки для семинара: «медленная» аналитика и «медленная» почта.
ANALYTICS_DELAY_S = float(os.getenv('ANALYTICS_DELAY_S', '2'))
MAIL_DELAY_S = float(os.getenv('MAIL_DELAY_S', '1'))

# Все фоновые задачи пишут свои результаты сюда.
LOGS_DIR = Path(__file__).with_name('logs')

# Семинар 7. Ручки для демо надёжности: меняются в .env, нужен перезапуск сервиса.
# Размер пула PostgreSQL и сколько ждать свободное соединение (0 — ждать бесконечно).
PG_POOL_MAX = int(os.getenv('PG_POOL_MAX', '5'))
PG_POOL_ACQUIRE_TIMEOUT_S = float(os.getenv('PG_POOL_ACQUIRE_TIMEOUT_S', '0'))
# Искусственная задержка каждого запроса к PostgreSQL: демо насыщения пула.
DB_SLEEP_MS = int(os.getenv('DB_SLEEP_MS', '0'))

DEPENDENCY_URL = os.getenv('DEPENDENCY_URL', 'http://localhost:8004')
# bad — мгновенные ретраи без паузы, good — ретраи с backoff и jitter (задание 3).
RETRY_MODE = os.getenv('RETRY_MODE', 'bad')

# Ручка /demo/leak работает, только если LEAK_ENABLED=1.
LEAK_ENABLED = os.getenv('LEAK_ENABLED', '0') in ('1', 'true', 'True')
