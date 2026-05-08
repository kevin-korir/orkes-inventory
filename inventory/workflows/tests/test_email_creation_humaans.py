import unittest

from conductor.client.http.models.workflow_test_request import WorkflowTestRequest

from helpers.clients import execution_url, get_orkes_clients
from inventory.workflows.email_creation_humaans import build_email_creation_humaans


class TestEmailCreationHumaans(unittest.TestCase):
    def setUp(self):
        self.workflow_client = get_orkes_clients().get_workflow_client()

    def test_happy_path(self):
        wf = build_email_creation_humaans()
        req = WorkflowTestRequest(
            name=wf.name,
            version=wf.version,
            workflow_def=wf,
            input={
                "actor": {"personId": "test-actor-person-id"},
                "entity": {
                    "id": "test-entity-person-id",
                    "next": {
                        "firstName": "Jane",
                        "lastName": "Doe",
                        "contractType": "employee",
                    },
                },
            },
        )
        run = self.workflow_client.test_workflow(req)
        print(execution_url(run.workflow_id))
        while run.is_running():
            run = self.workflow_client.get_workflow(run.workflow_id)
        self.assertEqual(run.status, "COMPLETED")
        self.assertEqual(len(run.failed_reference_task_names), 0)


if __name__ == "__main__":
    unittest.main()
