from conductor.client.metadata_client import MetadataClient
from conductor.client.workflow.executor.workflow_executor import WorkflowExecutor

from inventory.workflows.check_job_title import build_check_job_title
from inventory.workflows.email_creation_humaans import build_email_creation_humaans

workflow_builders = [
    build_check_job_title,
    build_email_creation_humaans,
]


def register_workflows(workflow_executor: WorkflowExecutor, metadata_client: MetadataClient):
    for workflow_builder in workflow_builders:
        workflow = workflow_builder()
        print(f"Registering workflow: {workflow.name}/{workflow.version}")
        workflow_executor.register_workflow(workflow, True)
        if hasattr(workflow, "tags") and workflow.tags:
            try:
                metadata_client.set_workflow_tags(workflow.tags, workflow.name)
                print(f"Successfully tagged workflow: {workflow.name}")
            except Exception:
                print(
                    f"Warning: Skipped tagging for {workflow.name} (Tagging is not supported in local Community Edition set up)."
                )


def validate_workflows():
    workflow_errors = []
    for workflow_builder in workflow_builders:
        workflow = workflow_builder()
        print(f"Validating workflow: {workflow.name}/{workflow.version}")
        errors = workflow.has_valid_tags()
        if errors:
            workflow_errors.append(
                f"Workflow {workflow.name}/{workflow.version} has invalid tags: {', '.join(errors)}."
            )
    if workflow_errors:
        raise ValueError("Workflow validation failed:\n" + "\n".join(workflow_errors))


def delete_workflows(workflow_executor: MetadataClient):
    for workflow_builder in workflow_builders:
        workflow = workflow_builder()
        print(f"Deleting workflow: {workflow.name}/{workflow.version}")
        try:
            workflow_executor.unregister_workflow_def(workflow.name, workflow.version)
        except Exception as e:
            print(f"Error deleting workflow: {workflow.name}/{workflow.version}")
            print(e)


def delete_all_workflows(workflow_executor: MetadataClient):
    workflows = workflow_executor.get_all_workflow_defs()
    for workflow in workflows:
        print(f"Deleting workflow: {workflow.name}/{workflow.version}")
        try:
            workflow_executor.unregister_workflow_def(workflow.name, workflow.version)
        except Exception as e:
            print(f"Error deleting workflow: {workflow.name}/{workflow.version}")
            print(e)


# Accessor for validation to list all input schema names referenced by workflow definitions.
# Returns a sorted list of unique schema names.


def get_used_workflow_schema_names() -> list[str]:
    names = set()
    for builder in workflow_builders:
        wf = builder()
        for schema_direction in ("input_schema", "output_schema"):
            schema_def = getattr(wf, schema_direction, None)
            if schema_def and getattr(schema_def, "name", None):
                names.add(schema_def.name)
    return sorted(names)
