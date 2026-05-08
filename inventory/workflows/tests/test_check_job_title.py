import unittest

from conductor.client.http.models.workflow_test_request import WorkflowTestRequest

from helpers.clients import execution_url, get_orkes_clients
from inventory.workflows.check_job_title import build_check_job_title


class TestCheckJobTitle(unittest.TestCase):
    def setUp(self):
        self.workflow_client = get_orkes_clients().get_workflow_client()

    def test_happy_path(self):
        wf = build_check_job_title()
        req = WorkflowTestRequest(
            name=wf.name,
            version=wf.version,
            workflow_def=wf,
            input={
                "old_job_title": "Software Engineer",
                "new_job_title": "Senior Software Engineer",
                "email": "test.user@example.com",
            },
        )
        run = self.workflow_client.test_workflow(req)
        print(execution_url(run.workflow_id))
        while run.is_running():
            run = self.workflow_client.get_workflow(run.workflow_id)
        self.assertEqual(run.status, "COMPLETED")
        self.assertEqual(len(run.failed_reference_task_names), 0)
        self.assertIn("old_job_title", run.output)
        self.assertIn("new_job_title", run.output)
        self.assertIn("email", run.output)
        self.assertIn("selected_case", run.output)


if __name__ == "__main__":
    unittest.main()
