import requests


def generate_token(cluster_url: str, key_id: str, key_secret: str) -> str:
    """
    Generates a JWT token using the provided key ID and key secret.

    :param cluster_url: URL of the cluster to request the token from.
    :param key_id: Key ID for authentication.
    :param key_secret: Key secret for authentication.
    :return: JWT token as a string.
    """
    url = f"{cluster_url}/token"
    headers = {"accept": "application/json", "Content-Type": "application/json"}
    payload = {"keyId": key_id, "keySecret": key_secret}

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()  # Raise an exception for HTTP errors

    return response.json().get("token")
