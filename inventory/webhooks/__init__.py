from helpers.webhook_config_client import WebhookClient

webhook_builders = []


def register_webhooks(webhook_client: WebhookClient):
    for webhook_builder in webhook_builders:
        webhook = webhook_builder()
        print(f"Registering webhook: {webhook.name}")
        webhook_client.register_webhook(webhook)
