from redis.asyncio import Redis


class RedisConnector:
    def __init__(
        self,
        url: str,
        wakeup_key: str,
        wakeup_ttl_seconds: int,
    ) -> None:
        self._url = url
        self._wakeup_key = wakeup_key
        self._wakeup_ttl_seconds = wakeup_ttl_seconds
        self._client: Redis | None = None

    async def init(self) -> None:
        if self._client is None:
            self._client = Redis.from_url(
                self._url,
                decode_responses=True,
            )

    def get_redis(self) -> Redis:
        if self._client is None:
            raise RuntimeError("Redis is not initialized")
        return self._client

    async def signal_new_order(self) -> None:
        redis = self.get_redis()

        value = await redis.incr(self._wakeup_key)
        if value == 1:
            await redis.expire(self._wakeup_key, self._wakeup_ttl_seconds)

    async def consume_wakeup_counter(self) -> int:
        redis = self.get_redis()

        value = await redis.getset(self._wakeup_key, 0)
        if value is None:
            return 0

        try:
            return int(value)
        except (TypeError, ValueError):
            return 0

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None