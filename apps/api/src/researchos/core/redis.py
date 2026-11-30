from redis.asyncio import Redis

from researchos.core.settings import Settings

REDIS_HEALTH_CHECK_INTERVAL_SECONDS = 30


def create_redis_client(settings: Settings) -> Redis:
    return Redis.from_url(
        settings.redis_url.get_secret_value(),
        socket_connect_timeout=settings.redis_socket_timeout_seconds,
        socket_timeout=settings.redis_socket_timeout_seconds,
        health_check_interval=REDIS_HEALTH_CHECK_INTERVAL_SECONDS,
        decode_responses=True,
    )
