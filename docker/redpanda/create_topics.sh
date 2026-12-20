#!/usr/bin/env sh
# Создаёт топики семинара 5. Запуск из корня проекта: sh docker/redpanda/create_topics.sh
set -e

# 3 партиции, чтобы увидеть порядок внутри партиции по ключу user_id.
docker compose exec -T redpanda rpk topic create users.events -p 3 || true
docker compose exec -T redpanda rpk topic create users.events.dlq -p 1 || true

docker compose exec -T redpanda rpk topic list
