import pathlib

JS_FOLDER = "../inventory/workflows/javascripts"
JQ_FOLDER = "../inventory/workflows/jqs"


def load_and_execute(file_name: str, command: str) -> str:
    """
    Read a JavaScript file and return its content as a string.
    """
    return embed_file(file_name, JS_FOLDER, "js") + command


def jq_embed(file_name: str, command: str) -> str:
    """
    Returns the content of the jq expression as string
    """
    return command + " | " + embed_file(file_name, JQ_FOLDER, "jq")


def embed_file(file_name: str, folder: str, extension: str) -> str:
    """
    Returns the content of the file as string
    """
    current_path = pathlib.Path(__file__).parent.resolve()
    file_path = f"{current_path}/{folder}/{file_name}.{extension}"
    with open(file_path, "r") as file:
        content = file.read()
    return content
