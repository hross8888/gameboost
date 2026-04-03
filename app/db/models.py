from tortoise import fields, models


class OrderNotification(models.Model):
    id = fields.IntField(pk=True)

    order_id = fields.BigIntField(unique=True)
    buyer_id = fields.BigIntField()
    buyer_username = fields.CharField(max_length=255, null=True)

    selected_message_type = fields.CharField(max_length=16)
    selected_message_text = fields.TextField()

    raw_payload = fields.JSONField()

    received_at = fields.DatetimeField(auto_now_add=True)

    is_sent_to_gameboost = fields.BooleanField(default=False)
    sent_to_gameboost_at = fields.DatetimeField(null=True)
    gameboost_attempts = fields.IntField(default=0)
    gameboost_last_error = fields.TextField(null=True)

    is_sent_to_tg = fields.BooleanField(default=False)
    sent_to_tg_at = fields.DatetimeField(null=True)
    tg_attempts = fields.IntField(default=0)
    tg_last_error = fields.TextField(null=True)

    next_retry_at = fields.DatetimeField(null=True)
    retry_until = fields.DatetimeField(null=True)

    class Meta:
        table = "order_notifications"
