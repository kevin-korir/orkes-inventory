import os
from urllib import parse

from conductor.client.configuration.configuration import AuthenticationSettings, Configuration
from conductor.client.orkes_clients import OrkesClients


def api_config() -> Configuration:
    """
    Create a Configuration object for the Orkes API client.
    :return:
    """
    # The app is connected to http://localhost:8090/api by default
    base_url = os.environ.get("CONDUCTOR_SERVER_URL", "http://localhost:3000")
    auth_settings = None
    if os.environ.get("CONDUCTOR_AUTH_KEY") and os.environ.get("CONDUCTOR_AUTH_SECRET"):
        auth_settings = AuthenticationSettings(
            key_id=os.environ["CONDUCTOR_AUTH_KEY"], key_secret=os.environ["CONDUCTOR_AUTH_SECRET"]
        )
    return Configuration(base_url, authentication_settings=auth_settings)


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
