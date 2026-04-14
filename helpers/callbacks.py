def wait_signal_callback(task_ref_name: str, status: str) -> str:
    """
    Build the callback url for the wait signal task.
    TODO: Assumes that the Orkes API URL is retrieved from a task called `orkes_url_ref`
    URL format: `{orkes_api_url}/tasks/{workflow_id}/{task_ref_name}/{status}`
    Reference: https://orkes.io/content/reference-docs/api/task/update-task-status-in-workflow
    :param task_ref_name: task reference of the wait signal task
    :param status: [IN_PROGRESS, FAILED, FAILED_WITH_TERMINAL_ERROR, COMPLETED]
    :return:
    """
    orkes_api_url = "${orkes_url_ref.output.result}"
    workflow_id = "${workflow.workflowId}"
    return f"{orkes_api_url}/tasks/{workflow_id}/{task_ref_name}/{status}"


def webhook_callback(webhook_base_url: str, callback_id: str) -> str:
    return f"{webhook_base_url}/{callback_id}"
