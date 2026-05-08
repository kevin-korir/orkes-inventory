import requests
from conductor.client.configuration.configuration import Configuration

from helpers.token_generator import generate_token


class EnvVarClient:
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

    def register(self, key: str, file_path: str):
        """
        Uploads a single environment variable file to the API.

        :param key: The key for the environment variable.
        :param file_path: Path to the file to be uploaded.
        """
        url = f"{self.api_url}/environment/{key}"
        headers = {"X-Authorization": self.token, "Content-Type": "text/plain"}
        with open(file_path, "rb") as file_data:
            response = requests.put(url, headers=headers, data=file_data)
            if response.status_code != 200:
                print(f"Failed to upload {key}: {response.status_code} - {response.text}")
