from conductor.client.http.models import WorkflowTask
from conductor.client.orkes.models.metadata_tag import MetadataTag
from conductor.client.workflow.task.http_poll_task import HttpPollTask
from conductor.client.workflow.task.http_task import HttpTask
from conductor.client.workflow.task.inline import InlineTask
from conductor.client.workflow.task.json_jq_task import JsonJQTask
from conductor.client.workflow.task.set_variable_task import SetVariableTask
from conductor.client.workflow.task.sub_workflow_task import SubWorkflowTask
from conductor.client.workflow.task.switch_task import SwitchTask
from conductor.client.workflow.task.terminate_task import TerminateTask, WorkflowStatus
from conductor.client.workflow.task.wait_task import WaitTask

from helpers.file import jq_embed, load_and_execute
from helpers.tagged_workflow_def import TaggedWorkflowDef
from inventory.tags import (
    CLIENT_INTERNAL_TAG,
    COST_CENTER_IT_TAG,
    ENVIRONMENT_NAME_PRODUCTION_TAG,
    ENVIRONMENT_TYPE_PRODUCTION_TAG,
)


def build_email_creation_humaans() -> TaggedWorkflowDef:
    wf = TaggedWorkflowDef(
        tags=[
            ENVIRONMENT_TYPE_PRODUCTION_TAG,
            ENVIRONMENT_NAME_PRODUCTION_TAG,
            COST_CENTER_IT_TAG,
            CLIENT_INTERNAL_TAG,
            MetadataTag(key="SubSystem", value="hr-onboarding"),
            MetadataTag(key="Owner", value="it-ops"),
        ],
        name="Email_Creation_Humaans",
        description="Initial Work Email creation in Humaans",
        version=2,
        restartable=True,
        timeout_policy="ALERT_ONLY",
        timeout_seconds=0,
        failure_workflow="Failure_Workflow_Core_logic",
    )

    task_token_ref = HttpTask(
        task_ref_name="token_ref",
        http_input={
            "uri": "https://oauth2.googleapis.com/token",
            "method": "POST",
            "accept": "application/json",
            "contentType": "application/json",
            "encode": True,
            "body": {
                "grant_type": "refresh_token",
                "client_id": "${workflow.secrets.google_oauth_client_id}",
                "client_secret": "${workflow.secrets.google_oauth_client_secret}",
                "refresh_token": "${workflow.secrets.google_oauth_refresh_token}",
            },
        },
    ).to_workflow_task()
    task_token_ref.name = "generate_token"

    task_terminated_on_token_error = TerminateTask(
        task_ref_name="terminated_on_token_error",
        status=WorkflowStatus.TERMINATED,
        termination_reason="${token_ref.output.response.body.error}",
    ).to_workflow_task()
    task_terminated_on_token_error.name = "terminated_on_token_error"
    task_terminated_on_token_error.input_parameters.update(
        {
            "workflowOutput": {
                "error": "${token_ref.output.response.body.error_description}",
                "Action": "ACCESS_TOKEN_ERROR",
                "status_code": "${token_ref.output.response.statusCode}",
                "Reason_Phrase": "${token_ref.output.response.reasonPhrase}",
            },
        }
    )

    task_set_access_token_ref = SetVariableTask(
        task_ref_name="set_access_token_ref"
    ).to_workflow_task()
    task_set_access_token_ref.name = "set_access_token"
    task_set_access_token_ref.input_parameters.update(
        {"accessToken": "${token_ref.output.response.body.access_token}"}
    )

    task_http_get_actor_details_humaans = HttpTask(
        task_ref_name="http_get_actor_details_humaans",
        http_input={
            "uri": "https://app.humaans.io/api/people/${workflow.input.actor.personId}",
            "method": "GET",
            "accept": "application/json",
            "contentType": "application/json",
            "encode": True,
            "headers": {"Authorization": "Bearer ${workflow.secrets.humaans_api_key}"},
        },
    ).to_workflow_task()
    task_http_get_actor_details_humaans.name = "http_humaans"

    task_get_signed_jwt_ref = WorkflowTask(
        name="get_signed_jwt",
        task_reference_name="get_signed_jwt_ref",
        type="GET_SIGNED_JWT",
        input_parameters={
            "subject": "${workflow.secrets.google_sa_subject}",
            "issuer": "${workflow.secrets.google_sa_issuer}",
            "privateKey": "${workflow.secrets.google_sa_private_key}",
            "privateKeyId": "${workflow.secrets.google_sa_private_key_id}",
            "audience": "https://oauth2.googleapis.com/token",
            "ttlInSecond": 3600,
            "scopes": [
                "https://mail.google.com/",
                "https://www.googleapis.com/auth/gmail.send",
                "https://www.googleapis.com/auth/gmail.compose",
                "https://www.googleapis.com/auth/gmail.readonly",
                "https://www.googleapis.com/auth/admin.directory.user",
                "https://www.googleapis.com/auth/admin.directory.user.readonly",
                "https://www.googleapis.com/auth/admin.directory.group",
                "https://www.googleapis.com/auth/admin.directory.group.readonly",
                "https://www.googleapis.com/auth/apps.groups.migration",
                "https://www.googleapis.com/auth/apps.groups.settings",
                "https://www.googleapis.com/auth/userinfo.email",
                "https://www.googleapis.com/auth/userinfo.profile",
            ],
            "algorithm": "RS256",
        },
    )

    jq_script = jq_embed("email_creation_humaans_jwt_transform", ".")
    task_json_transform_ref = JsonJQTask(
        task_ref_name="json_transform_ref",
        script=jq_script,
    ).to_workflow_task()
    task_json_transform_ref.name = "json_transform"
    task_json_transform_ref.input_parameters["persons"] = "${get_signed_jwt_ref.output}"

    inline_jwt_script = load_and_execute("inline_jwt_extract", "")
    task_inline_ref = InlineTask(
        task_ref_name="inline_ref",
        script=inline_jwt_script,
        bindings={"persons": "${json_transform_ref.output.resultList[0]}"},
    ).to_workflow_task()
    task_inline_ref.name = "inline"

    task_exchange_token_ref = HttpTask(
        task_ref_name="exchange_token_ref",
        http_input={
            "uri": "https://oauth2.googleapis.com/token",
            "method": "POST",
            "accept": "application/json",
            "contentType": "application/x-www-form-urlencoded",
            "encode": True,
            "body": {
                "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                "assertion": "${inline_ref.output.result.token}",
            },
        },
    ).to_workflow_task()
    task_exchange_token_ref.name = "exchange_token"

    # ── 9. email_base64_encoder_ref ───────────────────────────────────────────
    gmail_body_script = load_and_execute("email_creation_humaans_gmail_body", "")
    task_email_base64_encoder_ref = InlineTask(
        task_ref_name="email_base64_encoder_ref",
        script=gmail_body_script,
        bindings={
            "sender_email": "${workflow.secrets.google_sa_subject}",
            "actor_email": "${http_get_actor_details_humaans.output.response.body.email}",
            "actor_name": "${http_get_actor_details_humaans.output.response.body.firstName}",
            "new_hire_first_name": "${workflow.input.entity.next.firstName}",
            "new_hire_last_name": "${workflow.input.entity.next.lastName}",
            "workflow_id": "${workflow.workflowId}",
        },
    ).to_workflow_task()
    task_email_base64_encoder_ref.name = "email_base64_encoder"

    task_http_send_email_actor = HttpTask(
        task_ref_name="http_send_email_actor",
        http_input={
            "uri": (
                "https://gmail.googleapis.com/gmail/v1/users"
                "/${workflow.secrets.google_sa_subject}/messages/send"
            ),
            "method": "POST",
            "accept": "application/json",
            "contentType": "application/json",
            "encode": True,
            "headers": {
                "Authorization": "Bearer ${exchange_token_ref.output.response.body.access_token}"
            },
            "body": {"raw": "${email_base64_encoder_ref.output.result.encoded_draft_email}"},
        },
    ).to_workflow_task()
    task_http_send_email_actor.name = "http_google"

    task_wait_talent_ref = WaitTask(
        task_ref_name="wait_talent_ref",
        wait_for_seconds=300,
    ).to_workflow_task()
    task_wait_talent_ref.name = "wait_talent"

    task_http_get_user_details_humaans = HttpTask(
        task_ref_name="http_get_user_details_humaans",
        http_input={
            "uri": "https://app.humaans.io/api/people/${workflow.input.entity.id}",
            "method": "GET",
            "accept": "application/json",
            "contentType": "application/json",
            "encode": True,
            "headers": {"Authorization": "Bearer ${workflow.secrets.humaans_api_key}"},
        },
    ).to_workflow_task()
    task_http_get_user_details_humaans.name = "http_humaans"

    generate_email_script = load_and_execute("email_creation_humaans_generate_email", "")
    task_generate_email_ref = InlineTask(
        task_ref_name="generate_email_ref",
        script=generate_email_script,
        bindings={
            "firstname": "${workflow.input.entity.next.firstName}",
            "lastname": "${workflow.input.entity.next.lastName}",
            "employment_type": "${workflow.input.entity.next.contractType}",
            "preferredname": "${http_get_user_details_humaans.output.response.body.preferredName}",
        },
    ).to_workflow_task()
    task_generate_email_ref.name = "generate_email"

    task_http_get_user_details_humaans_2 = HttpPollTask(
        task_ref_name="http_get_user_details_humaans_2",
        http_input={
            "uri": (
                "https://app.humaans.io/api/people"
                "?email=${generate_email_ref.output.result.primaryEmail}&status=all"
            ),
            "method": "GET",
            "accept": "application/json",
            "contentType": "application/json",
            "terminationCondition": (
                "(function () { const res = $.output?.response; if (res) { return true; } })();"
            ),
            "pollingInterval": "60",
            "pollingStrategy": "FIXED",
            "encode": True,
            "headers": {"Authorization": "Bearer ${workflow.secrets.humaans_api_key}"},
        },
    ).to_workflow_task()
    task_http_get_user_details_humaans_2.name = "http_humaans"

    create_email_script = load_and_execute("email_creation_humaans_create_email", "")
    task_create_email_ref = InlineTask(
        task_ref_name="create_email_ref",
        script=create_email_script,
        bindings={"email": "${http_get_user_details_humaans_2.output.response.body.data[0].email}"},
    ).to_workflow_task()
    task_create_email_ref.name = "create_email"

    check_email_humaans_expr = (
        "(function () {\r\n"
        "  const total = $.total || 0;\r\n"
        "  const data = $.data || [];\r\n"
        "  const condition = (!Array.isArray(data) || data.length === 0) && total === 0"
        ' ? "no_user" : "default";\r\n'
        '  switch (condition) { case "no_user": return "no_user"; default: return "defaultCase"; }\r\n'
        "})();\r\n"
    )
    switch_check_email_humaans = SwitchTask(
        task_ref_name="check_email_humaans_ref",
        case_expression=check_email_humaans_expr,
    )
    wf_check_email_humaans = switch_check_email_humaans.to_workflow_task()
    wf_check_email_humaans.name = "check_email_humaans_ref"
    wf_check_email_humaans.evaluator_type = "graaljs"
    wf_check_email_humaans.expression = check_email_humaans_expr
    wf_check_email_humaans.input_parameters.update(
        {
            "data": "${http_get_user_details_humaans_2.output.response.body.data}",
            "total": "${http_get_user_details_humaans_2.output.response.body.total}",
        }
    )
    wf_check_email_humaans.decision_cases = {"no_user": []}
    wf_check_email_humaans.default_case = [task_create_email_ref]

    return_email_script = load_and_execute("email_creation_humaans_return_email", "")
    task_return_email_ref = InlineTask(
        task_ref_name="return_email_ref",
        script=return_email_script,
        bindings={
            "email_1": "${generate_email_ref.output.result.primaryEmail}",
            "email_2": "${create_email_ref.output.result.primaryEmail}",
            "case_2": "${check_email_humaans_ref.output.selectedCase}",
        },
    ).to_workflow_task()
    task_return_email_ref.name = "return_email"

    task_get_user_details_ref = HttpPollTask(
        task_ref_name="get_user_details_ref",
        http_input={
            "uri": (
                "https://admin.googleapis.com/admin/directory/v1/users"
                "/${return_email_ref.output.result}"
            ),
            "method": "GET",
            "accept": "application/json",
            "contentType": "application/json",
            "terminationCondition": (
                "(function () { const res = $.output?.response; if (res) { return true; } })();"
            ),
            "pollingInterval": "60",
            "pollingStrategy": "FIXED",
            "encode": True,
            "headers": {"Authorization": "Bearer ${workflow.variables.accessToken}"},
        },
    ).to_workflow_task()
    task_get_user_details_ref.name = "http_google"

    create_email_google_script = load_and_execute("email_creation_humaans_create_email_google", "")
    task_create_email_ref_google = InlineTask(
        task_ref_name="create_email_ref_google",
        script=create_email_google_script,
        bindings={"email": "${get_user_details_ref.output.response.body.primaryEmail}"},
    ).to_workflow_task()
    task_create_email_ref_google.name = "create_email"

    check_email_google_expr = (
        "(function () {\n"
        '  switch (String($.status)) { case "404": return "no_user"; case "200": return "user_exist"; }\n'
        "}());\n"
    )
    switch_check_email_google = SwitchTask(
        task_ref_name="check_email_google_ref",
        case_expression=check_email_google_expr,
    )
    wf_check_email_google = switch_check_email_google.to_workflow_task()
    wf_check_email_google.name = "check_email_google"
    wf_check_email_google.evaluator_type = "graaljs"
    wf_check_email_google.expression = check_email_google_expr
    wf_check_email_google.input_parameters.update(
        {"status": "${get_user_details_ref.output.response.statusCode}"}
    )
    wf_check_email_google.decision_cases = {
        "no_user": [],
        "user_exist": [task_create_email_ref_google],
    }
    wf_check_email_google.default_case = []

    return_email_google_script = load_and_execute("email_creation_humaans_return_email_google", "")
    task_return_email_ref_google = InlineTask(
        task_ref_name="return_email_ref_google",
        script=return_email_google_script,
        bindings={
            "email_1": "${return_email_ref.output.result}",
            "email_2": "${create_email_ref_google.output.result.primaryEmail}",
            "case_2": "${check_email_google_ref.output.selectedCase}",
        },
    ).to_workflow_task()
    task_return_email_ref_google.name = "return_email"

    task_http_humaans_update_work_email_ref = HttpTask(
        task_ref_name="http_humaans_update_work_email_ref",
        http_input={
            "uri": "https://app.humaans.io/api/people/${workflow.input.entity.id}",
            "method": "PATCH",
            "accept": "application/json",
            "contentType": "application/json",
            "encode": True,
            "headers": {"Authorization": "Bearer ${workflow.secrets.humaans_api_key}"},
            "body": {"email": "${return_email_ref_google.output.result}"},
        },
    ).to_workflow_task()
    task_http_humaans_update_work_email_ref.name = "http_humaans"

    task_http_get_user_details_humaans_1 = HttpPollTask(
        task_ref_name="http_get_user_details_humaans_1",
        http_input={
            "uri": "https://app.humaans.io/api/people/${workflow.input.entity.id}",
            "method": "GET",
            "terminationCondition": (
                "(function() {\r\n"
                "    var body = $.output.response.body;\r\n"
                '    return (body.status === "active" || body.status !== "newHire"'
                ' || body.isNewHire === "false");\r\n'
                "})();\r\n"
            ),
            "pollingInterval": "300",
            "pollingStrategy": "FIXED",
            "encode": True,
            "headers": {"Authorization": "Bearer ${workflow.secrets.humaans_api_key}"},
        },
    ).to_workflow_task()
    task_http_get_user_details_humaans_1.name = "http_humaans"

    task_sub_workflow_google_actions = SubWorkflowTask(
        task_ref_name="sub_workflow_google_actions",
        workflow_name="Humaans_Google_actions",
        version=1,
    ).to_workflow_task()
    task_sub_workflow_google_actions.name = "sub_workflow_google_actions"
    task_sub_workflow_google_actions.sub_workflow_param.idempotency_strategy = "RETURN_EXISTING"
    task_sub_workflow_google_actions.input_parameters.update(
        {
            "email": "${http_get_user_details_humaans_1.output.response.body.email}",
            "entity_id": "${http_get_user_details_humaans_1.output.response.body.id}",
            "accessToken": "${workflow.variables.accessToken}",
        }
    )

    status_response_expr = (
        "(function () {\r\n"
        "  const code = ($.response_code).toString();\r\n"
        '  switch (true) { case (code === "200"): return "200"; }\r\n'
        "})();\r\n"
    )
    switch_status_response = SwitchTask(
        task_ref_name="status_response_ref",
        case_expression=status_response_expr,
    )
    wf_status_response = switch_status_response.to_workflow_task()
    wf_status_response.name = "status_response_ref"
    wf_status_response.evaluator_type = "graaljs"
    wf_status_response.expression = status_response_expr
    wf_status_response.input_parameters.update(
        {"response_code": ("${http_get_user_details_humaans_1.output.response.statusCode}")}
    )
    wf_status_response.decision_cases = {"200": [task_sub_workflow_google_actions]}
    wf_status_response.default_case = []

    token_switch_expr = (
        "(function () {\r\n"
        "  const hasError = !!$.error_ref;\r\n"
        '  switch (hasError) { case true: return "true"; }\r\n'
        "})()\r\n"
    )
    switch_token = SwitchTask(
        task_ref_name="token_switch_ref",
        case_expression=token_switch_expr,
    )
    wf_token_switch = switch_token.to_workflow_task()
    wf_token_switch.name = "token_switch"
    wf_token_switch.evaluator_type = "graaljs"
    wf_token_switch.expression = token_switch_expr
    wf_token_switch.input_parameters.update(
        {"error_ref": "${token_ref.output.response.body.error}"}
    )
    wf_token_switch.decision_cases = {"true": [task_terminated_on_token_error]}
    wf_token_switch.default_case = [
        task_set_access_token_ref,
        task_http_get_actor_details_humaans,
        task_get_signed_jwt_ref,
        task_json_transform_ref,
        task_inline_ref,
        task_exchange_token_ref,
        task_email_base64_encoder_ref,
        task_http_send_email_actor,
        task_wait_talent_ref,
        task_http_get_user_details_humaans,
        task_generate_email_ref,
        task_http_get_user_details_humaans_2,
        wf_check_email_humaans,
        task_return_email_ref,
        task_get_user_details_ref,
        wf_check_email_google,
        task_return_email_ref_google,
        task_http_humaans_update_work_email_ref,
        task_http_get_user_details_humaans_1,
        wf_status_response,
    ]

    wf.tasks = [task_token_ref, wf_token_switch]
    return wf
