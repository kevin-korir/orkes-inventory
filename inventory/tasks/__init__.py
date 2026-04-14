from conductor.client.metadata_client import MetadataClient
from conductor.client.orkes.orkes_metadata_client import OrkesMetadataClient

task_defs = []


def register_tasks(metadata_client: MetadataClient, orkes_metadata_client: OrkesMetadataClient):
    for task in task_defs:
        print(f"Registering task: {task.name}")
        metadata_client.register_task_def(task)
        orkes_metadata_client.setTaskTags(task.tags, task.name)


def delete_tasks(metadata_client: MetadataClient):
    for task in task_defs:
        print(f"Unregistering task: {task.name}")
        metadata_client.unregister_task_def(task)


def get_used_task_schema_names() -> list[str]:
    names = set()
    for task in task_defs:
        for schema_direction in ("input_schema", "output_schema"):
            schema_def = getattr(task, schema_direction, None)
            if schema_def and getattr(schema_def, "name", None):
                names.add(schema_def.name)
    return sorted(names)
