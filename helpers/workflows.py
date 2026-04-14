from conductor.client.http.models.task import Task
from conductor.client.http.models.workflow import Workflow


def get_task_by_ref(workflow: Workflow, task_ref: str) -> Task:
    """
    Get a task by its reference name from the workflow definition.

    Args:
        workflow (Workflow): The workflow definition.
        task_ref (str): The reference name of the task.

    Returns:
        Task: The task definition if found, None otherwise.
    """
    for task in workflow.tasks:
        if task.reference_task_name == task_ref:
            return task
    return Task()
