/* pgmigrate-encoding: utf-8 */
-- Outbox: события пишутся в той же транзакции, что и данные.
-- Отдельный процесс (jobs/outbox_relay.py) публикует их в Kafka и ставит published_at.
CREATE TABLE IF NOT EXISTS public.outbox (
    id BIGSERIAL PRIMARY KEY,
    event_id UUID NOT NULL UNIQUE,
    topic TEXT NOT NULL,
    key TEXT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS outbox_unpublished_idx
    ON public.outbox (id)
    WHERE published_at IS NULL;

-- Дедупликация на стороне потребителя: один event_id обрабатывается один раз.
CREATE TABLE IF NOT EXISTS public.processed_events (
    event_id UUID PRIMARY KEY,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
