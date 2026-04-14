from conductor.client.workflow.task.http_task import HttpTask

from helpers.tagged_workflow_def import TaggedWorkflowDef
from inventory.tags import (
    CLIENT_DEMO_TAG,
    COST_CENTER_IT_TAG,
    ENVIRONMENT_NAME_PRODUCTION_TAG,
    ENVIRONMENT_TYPE_PRODUCTION_TAG,
)


def build_pilot_random_fact() -> TaggedWorkflowDef:
    wf = TaggedWorkflowDef(
        name="pilot-random-fact",
        description="Workflow to return a random fact for pilot testing",
        version=1,
        restartable=True,
        timeout_policy="ALERT_ONLY",
        timeout_seconds=0,
        tags=[
            ENVIRONMENT_NAME_PRODUCTION_TAG,
            ENVIRONMENT_TYPE_PRODUCTION_TAG,
            COST_CENTER_IT_TAG,
            CLIENT_DEMO_TAG,
        ],
        input_parameters=[],
        output_parameters={"randomFact": "${random_fact_task.output.response.body.text}"},
    )

    wf.tasks = [
        HttpTask(
            task_ref_name="random_fact_task",
            http_input={
                "uri": "https://uselessfacts.jsph.pl/random.json?language=en",
                "method": "GET",
                "connectionTimeOut": 5000,
                "readTimeOut": 15000,
            },
        ).to_workflow_task()
    ]

    return wf
