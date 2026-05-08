from conductor.client.orkes.models.metadata_tag import MetadataTag
from conductor.client.workflow.task.inline import InlineTask
from conductor.client.workflow.task.sub_workflow_task import SubWorkflowTask
from conductor.client.workflow.task.switch_task import SwitchTask

from helpers.file import load_and_execute
from helpers.tagged_workflow_def import TaggedWorkflowDef
from inventory.tags import (
    COST_CENTER_IT_TAG,
    ENVIRONMENT_NAME_PRODUCTION_TAG,
    ENVIRONMENT_TYPE_PRODUCTION_TAG,
)


def build_check_job_title() -> TaggedWorkflowDef:
    wf = TaggedWorkflowDef(
        tags=[
            ENVIRONMENT_TYPE_PRODUCTION_TAG,
            ENVIRONMENT_NAME_PRODUCTION_TAG,
            COST_CENTER_IT_TAG,
            MetadataTag(key="Client", value="aurora"),
        ],
        name="Check_Job_title",
        description="Checks whether a job title has changed and triggers the state model if it has",
        version=1,
        restartable=True,
        timeout_policy="ALERT_ONLY",
        timeout_seconds=0,
    )

    extract_script = load_and_execute("check_job_title_extract", "")

    task_inline_old = InlineTask(
        task_ref_name="inline_ref_old_job_title",
        script=extract_script,
        bindings={"job_title": "${workflow.input.old_job_title}"},
    ).to_workflow_task()
    task_inline_old.name = "inline_old_job_title"

    task_inline_new = InlineTask(
        task_ref_name="inline_ref_new_job_title",
        script=extract_script,
        bindings={"job_title": "${workflow.input.new_job_title}"},
    ).to_workflow_task()
    task_inline_new.name = "inline_new_job_title"

    compare_script = load_and_execute("check_job_title_compare", "")
    task_compare = InlineTask(
        task_ref_name="compare_job_title_ref",
        script=compare_script,
        bindings={
            "old_job_title": "${inline_ref_old_job_title.output.result.extracted_title}",
            "new_job_title": "${inline_ref_new_job_title.output.result.extracted_title}",
        },
    ).to_workflow_task()
    task_compare.name = "compare_job_title"

    task_sub_workflow = SubWorkflowTask(
        task_ref_name="sub_workflow_ref_state_model_1",
        workflow_name="state_model_part1",
        version=1,
    ).to_workflow_task()
    task_sub_workflow.name = "sub_workflow_state_model_1"
    task_sub_workflow.sub_workflow_param.idempotency_strategy = "RETURN_EXISTING"
    task_sub_workflow.input_parameters.update(
        {
            "email": "${workflow.input.email}",
            "job_title": "${inline_ref_new_job_title.output.result.extracted_title}",
        }
    )

    switch_expr = (
        "(function () {\n"
        "    switch ($.job_title) {\n"
        '      case "invalid_job_title":\n'
        '      case "same":\n'
        '        return "complete";\n'
        '      case "not_same":\n'
        '        return "sub-workflow";\n'
        "    }\n"
        "}())"
    )
    switch_end = SwitchTask(
        task_ref_name="job_title_end_ref",
        case_expression=switch_expr,
    )
    wf_switch_end = switch_end.to_workflow_task()
    wf_switch_end.name = "job_title_end"
    wf_switch_end.evaluator_type = "graaljs"
    wf_switch_end.expression = switch_expr
    wf_switch_end.input_parameters.update({"job_title": "${compare_job_title_ref.output.result}"})
    wf_switch_end.decision_cases = {
        "complete": [],
        "sub-workflow": [task_sub_workflow],
    }
    wf_switch_end.default_case = []

    wf.tasks = [task_inline_old, task_inline_new, task_compare, wf_switch_end]
    wf.output_parameters = {
        "old_job_title": "${inline_ref_old_job_title.output.result.extracted_title}",
        "new_job_title": "${inline_ref_new_job_title.output.result.extracted_title}",
        "email": "${workflow.input.email}",
        "selected_case": "${job_title_end_ref.output}",
    }
    return wf
