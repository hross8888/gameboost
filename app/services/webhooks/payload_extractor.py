def deep_get(data: dict, *paths: str) -> object:
    for path in paths:
        current: object = data
        found = True

        for key in path.split("."):
            if not isinstance(current, dict) or key not in current:
                found = False
                break
            current = current[key]

        if found:
            return current

    return None


def extract_order_data(payload: dict) -> dict[str, str | None]:
    order_id = (
            deep_get(payload, "payload.id", "data.id", "order.id", "id")
            or deep_get(payload, "payload.account_order_id", "data.account_order_id", "account_order_id")
    )
    buyer_id = (
            deep_get(payload, "payload.buyer.id", "data.buyer.id", "buyer.id")
            or deep_get(payload, "payload.user.id", "data.user.id", "user.id")
    )
    buyer_username = (
            deep_get(payload, "payload.buyer.username", "data.buyer.username", "buyer.username")
            or deep_get(payload, "payload.user.username", "data.user.username", "user.username")
    )

    if order_id is None or buyer_id is None:
        raise ValueError("Webhook payload does not contain order_id and buyer_id")

    return {
        "order_id": str(order_id),
        "buyer_id": str(buyer_id),
        "buyer_username": str(buyer_username) if buyer_username is not None else None,
    }
