import os

from helpers.environment_client import EnvVarClient

ENV_VAR_DIRECTORY = "./inventory/environment"


def register_environment_variables(env_client: EnvVarClient):
    """
    Register all environment variable files in the specified directory using the provided EnvVarClient,
    excluding `.py` files. The environment variable won't be registered with the file extension.

    :param env_client: Instance of EnvVarClient to upload environment variables.
    """
    if not os.path.isdir(ENV_VAR_DIRECTORY):
        raise ValueError(f"{ENV_VAR_DIRECTORY} is not a valid directory.")

    for env_file in os.listdir(ENV_VAR_DIRECTORY):
        file_path = os.path.join(ENV_VAR_DIRECTORY, env_file)
        if os.path.isfile(file_path) and not env_file.endswith(".py"):
            key = os.path.splitext(env_file)[0]
            print(f"Registering environment variable: {key}")
            env_client.register(key, file_path)
