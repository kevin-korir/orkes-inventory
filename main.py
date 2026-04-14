import argparse

from conductor.client.orkes.orkes_metadata_client import OrkesMetadataClient
from conductor.client.orkes_clients import OrkesClients

from helpers.clients import api_config
from helpers.environment_client import EnvVarClient
from helpers.webhook_config_client import WebhookClient
from inventory.environment import register_environment_variables
from inventory.schemas import (
    delete_all_schemas,
    delete_schemas,
    register_schemas,
    unused_schemas_check,
)
from inventory.tasks import delete_tasks, get_used_task_schema_names, register_tasks
from inventory.webhooks import register_webhooks
from inventory.workflows import (
    delete_all_workflows,
    delete_workflows,
    get_used_workflow_schema_names,
    register_workflows,
    validate_workflows,
)

parser = argparse.ArgumentParser()
parser.add_argument("--delete", action="store_true", help="Delete workflows and schemas")
parser.add_argument("--register", action="store_true", help="Register workflows and schemas")
parser.add_argument("--delete-all", action="store_true", help="Delete all workflows and schemas")
parser.add_argument("--validate", action="store_true", help="Validate workflows and schemas")
args = parser.parse_args()


def register():
    orkes_clients = OrkesClients(api_config())
    register_tasks(orkes_clients.get_metadata_client(), OrkesMetadataClient(api_config()))
    register_environment_variables(EnvVarClient(api_config()))
    register_workflows(orkes_clients.get_workflow_executor(), orkes_clients.get_metadata_client())
    register_schemas(orkes_clients.get_schema_client())
    register_webhooks(WebhookClient(api_config()))


def validate():
    validate_workflows()
    unused_schemas_check(get_used_workflow_schema_names(), get_used_task_schema_names())


def delete():
    orkes_clients = OrkesClients(api_config())
    delete_tasks(orkes_clients.get_metadata_client())
    delete_workflows(orkes_clients.get_metadata_client())
    delete_schemas(orkes_clients.get_schema_client())


def delete_all():
    orkes_clients = OrkesClients(api_config())
    delete_all_workflows(orkes_clients.get_metadata_client())
    delete_all_schemas(orkes_clients.get_schema_client())


if __name__ == "__main__":
    if args.delete:
        delete()
    elif args.register:
        register()
    elif args.delete_all:
        delete_all()
    elif args.validate:
        validate()
    else:
        print("Please specify --delete or --register")
