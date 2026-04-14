import unittest

from conductor.client.http.models.workflow_test_request import WorkflowTestRequest

from helpers.clients import execution_url, get_orkes_clients
from inventory.workflows.pilot_random_fact import build_pilot_random_fact


class TestPilotRandomFact(unittest.TestCase):
    def setUp(self):
        self.workflow_client = get_orkes_clients().get_workflow_client()

    def test_pilot_random_fact(self):
        wf = build_pilot_random_fact()
        test_request = WorkflowTestRequest(
            name=wf.name,
            version=wf.version,
            workflow_def=wf,
            input={},
        )
        run = self.workflow_client.test_workflow(test_request)
        print(execution_url(run.workflow_id))
        while run.is_running():
            run = self.workflow_client.get_workflow(run.workflow_id)
        self.assertEqual(run.status, "COMPLETED")
        self.assertEqual(len(run.failed_reference_task_names), 0)
        self.assertIn("randomFact", run.output)
        self.assertIsInstance(run.output["randomFact"], str)
        self.assertGreater(len(run.output["randomFact"]), 0)


if __name__ == "__main__":
    unittest.main()
