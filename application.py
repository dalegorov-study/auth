from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from clients.dependency import dependency_lifespan
from clients.minio import ensure_minio_bucket
from clients.postgres import postgres_lifespan
from clients.redis import redis_lifespan


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await ensure_minio_bucket()
    async with postgres_lifespan(), redis_lifespan(), dependency_lifespan():
        yield


app = FastAPI(lifespan=lifespan)
