import json
from dataclasses import dataclass

import requests
from conductor.client.configuration.configuration import Configuration

from helpers.token_generator import generate_token


@dataclass
class WebhookConfig:
    id: str
    name: str
    source_platform: str
    receiver_workflow_names_to_versions: dict
    url_verified: bool
    verifier: str
    headers: dict[str, str]

    # Map snake_case attributes to camelCase JSON keys
    attribute_map = {
        "id": "id",
        "source_platform": "sourcePlatform",
        "receiver_workflow_names_to_versions": "receiverWorkflowNamesToVersions",
        "url": "url",
        "url_verified": "urlVerified",
        "verifier": "verifier",
        "headers": "headers",
    }

    def to_json(self):
        result = {}
        for field_name in self.__dataclass_fields__:
            key = self.attribute_map.get(field_name, field_name)
            result[key] = getattr(self, field_name)
        return json.dumps(result)


class WebhookClient:
    def __init__(self, configuration: Configuration):
        self.api_url = configuration.host
        self.token = None
        if (
            configuration.authentication_settings is not None
            and configuration.authentication_settings.key_id
        ):
            self.token = generate_token(
                configuration.host,
                configuration.authentication_settings.key_id,
                configuration.authentication_settings.key_secret,
            )
        self._webhooks_cache = None  # Add cache attribute

    def register_webhook(self, webhook_config: "WebhookConfig"):
        existing_webhooks = self.get_webhooks()
        if webhook_config.id in existing_webhooks:
            print(f"Webhook {webhook_config.name} exists. Updating...")
            webhook_config.id = existing_webhooks[webhook_config.id].id
            self.update_webhook(webhook_config)
        else:
            print(f"Webhook {webhook_config.name} does not exist. Creating...")
            self.add_webhook(webhook_config)

    def get_webhooks(self) -> dict[str, WebhookConfig]:
        if self._webhooks_cache is not None:
            return self._webhooks_cache  # Return cached value

        url = f"{self.api_url}/metadata/webhook"
        headers = {"X-Authorization": self.token, "Content-Type": "application/json"}
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            return {}  # Return an empty dict on failure

        webhooks_data = response.json()
        webhooks = {}
        for webhook_data in webhooks_data:
            webhook = WebhookConfig(
                id=webhook_data.get("id"),
                name=webhook_data.get("name"),
                source_platform=webhook_data.get("sourcePlatform"),
                receiver_workflow_names_to_versions=webhook_data.get(
                    "receiverWorkflowNamesToVersions"
                ),
                url_verified=webhook_data.get("urlVerified"),
                verifier=webhook_data.get("verifier"),
                headers=webhook_data.get("headers"),
            )
            webhooks[webhook.id] = webhook
        self._webhooks_cache = webhooks  # Cache the result
        return webhooks

    def add_webhook(self, webhook_config: "WebhookConfig"):
        """
        Creates a webhook configuration.

        :param webhook_config: The webhook configuration to be created.
        :return: The created webhook configuration.
        """
        url = f"{self.api_url}/metadata/webhook"
        headers = {"X-Authorization": self.token, "Content-Type": "application/json"}
        response = requests.post(url, headers=headers, data=webhook_config.to_json())
        if response.status_code != 200:
            print(
                f"Failed to upload {webhook_config.name}: {response.status_code} - {response.text}"
            )

    def update_webhook(self, webhook_config: "WebhookConfig"):
        """
        Uploads (updates) a webhook configuration using its id.

        :param webhook_config: The webhook configuration to be uploaded.
        :return: The uploaded webhook configuration.
        """
        url = f"{self.api_url}/metadata/webhook/{webhook_config.id}"
        headers = {"X-Authorization": self.token, "Content-Type": "application/json"}
        response = requests.put(url, headers=headers, data=webhook_config.to_json())
        if response.status_code != 200:
            print(
                f"Failed to upload (update) {webhook_config.name}: {response.status_code} - {response.text}"
            )
