import httpx


class GameBoostAPIError(Exception):
    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        retry_after: int | None = None,
        request_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after
        self.request_id = request_id


class GameBoostClient:
    def __init__(self, base_url: str, api_key: str) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=10,
        )

    async def send_order_message(self, order_id: int | str, message: str) -> dict:
        try:
            response = await self._client.post(
                f"/account-orders/{order_id}/messages",
                json={"message": message},
            )
        except httpx.HTTPError as exc:
            raise GameBoostAPIError(
                message=str(exc),
                status_code=None,
                retry_after=None,
                request_id=None,
            ) from exc

        retry_after_raw = response.headers.get("Retry-After")
        retry_after = int(retry_after_raw) if retry_after_raw and retry_after_raw.isdigit() else None

        if response.is_success:
            try:
                return response.json()
            except Exception as exc:
                raise GameBoostAPIError(
                    message=f"Invalid JSON in success response: {exc}",
                    status_code=response.status_code,
                    retry_after=retry_after,
                    request_id=None,
                ) from exc

        request_id = None
        error_message = f"HTTP {response.status_code}"

        try:
            data = response.json()
            if isinstance(data, dict):
                request_id = data.get("request_id")
                error_message = data.get("message") or error_message
        except Exception:
            pass

        raise GameBoostAPIError(
            message=error_message,
            status_code=response.status_code,
            retry_after=retry_after,
            request_id=request_id,
        )

    async def close(self) -> None:
        await self._client.aclose()