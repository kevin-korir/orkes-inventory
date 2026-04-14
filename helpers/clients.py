import os
from urllib import parse

from conductor.client.configuration.configuration import AuthenticationSettings, Configuration
from conductor.client.orkes_clients import OrkesClients

from helpers.token_generator import generate_token


def api_config() -> Configuration:
    """
    Create a Configuration object for the Orkes API client.

    Pre-fetches the auth token via our own token_generator so the SDK's
    __refresh_auth_token() sees AUTH_TOKEN is already set and skips its
    own (broken) recursive token-refresh loop.
    :return:
    """
    base_url = os.environ.get("CONDUCTOR_SERVER_URL", "http://localhost:3000").strip()
    auth_settings = None
    if os.environ.get("CONDUCTOR_AUTH_KEY") and os.environ.get("CONDUCTOR_AUTH_SECRET"):
        key_id = os.environ["CONDUCTOR_AUTH_KEY"].strip()
        key_secret = os.environ["CONDUCTOR_AUTH_SECRET"].strip()
        auth_settings = AuthenticationSettings(key_id=key_id, key_secret=key_secret)

    config = Configuration(server_api_url=base_url, authentication_settings=auth_settings)

    # Pre-fetch token so the SDK skips its own recursive token refresh on init.
    if auth_settings is not None:
        token = generate_token(base_url, auth_settings.key_id, auth_settings.key_secret)
        config.update_token(token)

    return config


def get_orkes_clients() -> OrkesClients:
    """
    Get the OrkesClients instance.
    :return: OrkesClients instance
    """
    return OrkesClients(api_config())


def execution_url(workflow_id: str) -> str:
    """
    Get the execution URL for a given workflow ID.
    :param workflow_id: The workflow ID.
    :return: The execution URL.
    """
    base_url = parse.urlparse(api_config().host)
    base_port = f":{base_url.port}" if base_url.port else ""
    return f"{base_url.scheme}://{base_url.hostname}{base_port}/execution/{workflow_id}"
