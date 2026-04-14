# Orkes Inventory — Project Overview

> **Who this document is for:** Anyone who is new to this project and wants to understand what it does, how it works end-to-end, how the setup works without running things locally, and how to build new workflows — both through code and through the Orkes web UI.

---

## Table of Contents

1. [What Is This Project?](#1-what-is-this-project)
2. [Core Concepts You Need to Know](#2-core-concepts-you-need-to-know)
3. [How the Code Is Organised](#3-how-the-code-is-organised)
4. [How a Workflow Executes — End to End](#4-how-a-workflow-executes--end-to-end)
5. [Active Orchestration — A Practical Example](#5-active-orchestration--a-practical-example)
6. [Infrastructure: What Runs Where](#6-infrastructure-what-runs-where)
7. [How to Connect to a Live Orkes Instance](#7-how-to-connect-to-a-live-orkes-instance)
8. [How to Create a New Workflow in the UI](#8-how-to-create-a-new-workflow-in-the-ui)
9. [How to Create a New Workflow in Code](#9-how-to-create-a-new-workflow-in-code)
10. [The Full Deploy Pipeline (Code → Live)](#10-the-full-deploy-pipeline-code--live)
11. [Glossary](#11-glossary)

---

## 1. What Is This Project?

### The One-Sentence Version

This repository is a **code-as-config framework** that lets you define, validate, and deploy automated workflows to an Orkes Conductor server using Python.

### What Is Orkes Conductor?

Orkes Conductor is a **workflow orchestration engine**. Think of it as a platform that can run a programmable sequence of steps automatically, based on a trigger. Each step can:

- Call an external REST API (Slack, Google, your own backend)
- Wait for a human to approve or fill in a form
- Run steps in parallel
- Make decisions based on data (if/else branching)
- Wait for an event from another system before continuing
- Retry automatically when a step fails

The Orkes Conductor server is what actually *runs* your workflows. You interact with it through its web UI (for monitoring and manual runs) or its REST API (for triggering from code). This repo manages what workflows exist on that server.

### What Does This Repo Specifically Do?

This repo holds all the **definitions** of the workflows you want to register on your Orkes server — written as Python code. Instead of clicking around in the Orkes web UI to build workflows, you write them as Python, commit them to git, and push them to the server with one command.

This gives you:
- **Version control** — every workflow change is tracked in git
- **Code review** — changes go through a PR before they go live
- **Automated validation** — CI checks that tags are correct, schemas are valid, no unused schemas exist
- **Reproducibility** — you can destroy and rebuild the entire Orkes setup from this repo alone

The key command is:
```bash
make inventory-registration
```
This calls `python3 main.py --register`, which talks to the Orkes REST API and registers everything in the `inventory/` folder.

---

## 2. Core Concepts You Need to Know

Everything in Orkes and this project is built on these building blocks. Understanding them makes the rest of this document straightforward.

---

### 2.1 Workflow

A **workflow** is the top-level unit of automation. It is a named sequence of steps that runs from start to finish. A workflow has:

- A **name** — the unique identifier (e.g., `add-user-to-google-group`)
- **Input parameters** — the data you pass in when you start it (like arguments to a function)
- **Output parameters** — the data it returns when it finishes
- **Tasks** — the ordered list of steps it executes
- **Tags** — metadata labels that categorise the workflow (required in this project — see Section 9)
- **A schema** — a definition of what the input data must look like (enforced by Orkes before the workflow starts)

---

### 2.2 Task

A **task** is a single step inside a workflow. There are many types:

| Task type | What it does |
|---|---|
| **HTTP Task** | Makes an HTTP request to any REST API (GET, POST, PUT, DELETE) |
| **Sub-Workflow Task** | Runs another workflow as a step inside this one (the main way to reuse logic) |
| **Wait Task** | Pauses the workflow until an external system sends a signal or a timer fires |
| **Fork/Join Task** | Splits execution into parallel branches, then waits for all of them to complete |
| **Switch Task** | Routes to different tasks based on a value — like an if/else or switch statement |
| **Human Task** | Pauses and waits for a person to complete a form in the Orkes UI |
| **Inline Task** | Executes a small piece of JavaScript directly inside Orkes |
| **Set Variable Task** | Stores a value that other tasks can read later in the same workflow run |
| **Terminate Task** | Immediately ends the workflow (with success or failure) |

---

### 2.3 Schema

A **schema** defines the shape of a workflow's input or output data, using JSON Schema format. It is written as a YAML file in `inventory/schemas/` and registered on Orkes.

When a workflow has `enforce_schema=True`, Orkes will reject any attempt to start that workflow with missing or wrongly-typed input fields.

Example: if your workflow needs an `email` (string) and a `group_name` (string), the schema enforces that both are present and are strings before the workflow even starts.

---

### 2.4 Webhook

A **webhook** is a URL on the Orkes server that an external system can POST to in order to start or resume a workflow. For example:

- A form is submitted → your app posts to the webhook → a workflow starts
- A background job finishes → the job posts to the webhook → a waiting workflow resumes

Webhooks are defined in `inventory/webhooks/`. Each webhook has a fixed UUID so its URL stays the same even if the Orkes server is migrated.

---

### 2.5 Environment Variable (in Orkes)

Orkes has its own internal key-value store for configuration values. These are separate from your OS environment variables and are stored on the Orkes server. They are registered from files in `inventory/environment/` and can be referenced inside workflows at runtime.

> **Do not confuse this with the `.env` file.** The `.env` file tells this Python project how to connect to Orkes (server URL, auth credentials). Orkes environment variables are key-value data stored *inside* Orkes and available *to* your workflows at runtime.

---

## 3. How the Code Is Organised

```
orkes/
│
├── main.py                        ← CLI entry point
│                                    --register  push everything to Orkes
│                                    --validate  check tags + unused schemas
│                                    --delete    remove this repo's items from Orkes
│                                    --delete-all remove ALL items from Orkes
│
├── Makefile                       ← Shortcuts for common commands (see below)
├── requirements.txt               ← Python dependencies: conductor-python SDK, PyYAML
├── pyproject.toml                 ← Ruff (linter) configuration
├── .env                           ← Local config (not committed): server URL + auth keys
│
├── helpers/                       ← Reusable utilities for writing workflow builders
│   ├── clients.py                 ← Reads .env, builds the Orkes SDK client
│   ├── token_generator.py         ← Exchanges key+secret for a JWT via the Orkes API
│   ├── tagged_workflow_def.py     ← TaggedWorkflowDef and TaggedTaskDef classes
│   ├── tag_validator.py           ← Validates tags against the allowed values
│   ├── callbacks.py               ← Builds callback URLs for wait-signal and webhook tasks
│   ├── human_task.py              ← Helper for building HUMAN task definitions
│   ├── webhook_config_client.py   ← HTTP client for webhook CRUD on the Orkes API
│   ├── environment_client.py      ← HTTP client for uploading environment variables
│   ├── file.py                    ← Loads JavaScript and jq files from disk
│   ├── workflows.py               ← Helper to find a task inside a running workflow
│   └── notifications.py           ← Returns the notification sink URL (configurable)
│
├── inventory/                     ← All definitions that get registered on Orkes
│   │
│   ├── workflows/                 ← One Python file per workflow
│   │   ├── __init__.py            ← CENTRAL REGISTRY — add your builder here
│   │   ├── pilot_random_fact.py   ← The one example workflow currently in this repo
│   │   ├── javascripts/           ← .js files used in Inline tasks
│   │   ├── jqs/                   ← .jq files used in JQ transform tasks
│   │   └── tests/                 ← Integration tests, one per workflow
│   │       └── test_pilot_random_fact.py
│   │
│   ├── tasks/                     ← Standalone system task definitions
│   │   └── __init__.py            ← task_defs list (currently empty)
│   │
│   ├── schemas/                   ← JSON schemas as YAML files
│   │   ├── 00_globals.yaml        ← Shared $defs reused across schema files
│   │   └── __init__.py            ← Auto-loads all YAML files at import time
│   │
│   ├── webhooks/                  ← Webhook registrations
│   │   └── __init__.py            ← webhook_builders list (currently empty)
│   │
│   ├── tags/                      ← Tag constants and validation rules
│   │   └── __init__.py            ← MetadataTag constants + tag_descriptors dict
│   │
│   └── environment/               ← Orkes environment variable files
│       └── __init__.py            ← Uploads all non-.py files in this folder
│
└── tools/
    └── translator/                ← Converts Orkes workflow definitions to a different
        ├── translator.py          ← JSON format (AI Platform format). Framework is
        ├── kinds/                 ← here, but main.py references external workflows.
        └── main.py                ← Not used for this foundational project directly.
```

### Makefile Commands

```bash
make inventory-registration   # Push all workflows, tasks, schemas, webhooks, env vars to Orkes
make inventory-validation     # Validate tags and check for unused schemas (no network needed)
make check-python-code        # Run ruff linter + format check (no network needed)
make python-format            # Auto-fix linting and formatting issues
make workflow-translation     # Run the translator tool (external project only)
```

---

### How the `__init__.py` Registration Lists Work

The registration system uses simple Python lists. To register something, you add its builder function to the appropriate list:

**`inventory/workflows/__init__.py`** — the `workflow_builders` list:
```python
workflow_builders = [
    build_pilot_random_fact,
    # add new workflow builders here
]
```

When `main.py --register` runs, it loops over this list, calls each builder, gets a `TaggedWorkflowDef` object, and registers it on Orkes. The same pattern applies to `task_defs` (tasks) and `webhook_builders` (webhooks).

### How Schema Auto-Loading Works

You do NOT add schemas to a list. Instead, `inventory/schemas/__init__.py` scans all YAML files in its own directory at import time. Every `.yaml` file is automatically loaded and registered. The only special file is `00_globals.yaml`, which holds shared type definitions (`$defs`) that other schema files can reference via `$ref: '#/$defs/TypeName'`. The loader automatically injects the referenced global type into the local schema before registering it.

---

## 4. How a Workflow Executes — End to End

This section explains what actually happens at runtime — from triggering a workflow to reading its output.

### Step 1 — A workflow is triggered

A workflow can be started in several ways:

| Method | How |
|---|---|
| **Manual** | Click "Run Workflow" in the Orkes web UI, enter the input JSON |
| **REST API** | `POST /api/workflow/{workflowName}` with a JSON body |
| **Webhook** | An external system POSTs to the webhook URL; Orkes starts the workflow automatically |
| **Scheduled** | Orkes has a built-in scheduler that can start workflows on a cron schedule |
| **Sub-workflow** | Another workflow calls this one as a step |

### Step 2 — Orkes validates the input

If `enforce_schema=True` and an input schema is registered, Orkes validates the request body against the schema. If required fields are missing or have the wrong type, the workflow is rejected before it starts.

### Step 3 — Orkes executes the tasks in order

Each task runs in sequence (unless a Fork is used for parallel execution). The output of each task is stored and made available to all subsequent tasks via `${task_ref.output.field}` expressions.

For HTTP tasks specifically, the output structure is always:
```
${task_ref.output.response.statusCode}  → the HTTP status code (e.g., 200)
${task_ref.output.response.body}        → the full response body (parsed JSON)
${task_ref.output.response.body.field}  → a specific field from the JSON response
```

For sub-workflow tasks, outputs are whatever the called workflow declares in its `output_parameters`.

### Step 4 — Tasks can pause and wait

If a task is a **Wait Task** or a **Human Task**, the workflow pauses at that point. It does not time out (unless you configure a timeout). It simply sits in `RUNNING` state until:
- The wait signal is sent via the Orkes API
- A webhook receives a POST
- A person completes the human task in the Orkes UI

### Step 5 — The workflow completes

When all tasks finish, Orkes evaluates the `output_parameters` expressions and produces the workflow's final output. The status becomes `COMPLETED` or `FAILED`.

---

## 5. Active Orchestration — A Practical Example

**Scenario:** When a new employee's account is created, you want to automatically add them to a Google Group and then post a Slack message to announce them. This is triggered by a webhook from your identity system.

Here is how you would build this end-to-end using this project's framework.

---

### Part A — The Webhook (the trigger)

You define a webhook in `inventory/webhooks/new_employee_webhook.py`:

```python
from helpers.webhook_config_client import WebhookConfig

WEBHOOK_UUID = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"

def build_new_employee_webhook() -> WebhookConfig:
    return WebhookConfig(
        id=WEBHOOK_UUID,
        name="new-employee-trigger",
        source_platform="Custom",
        receiver_workflow_names_to_versions={"onboard-new-employee": 1},
        url_verified=False,
        verifier="HEADER_BASED",
        headers={"X-Auth-Token": "your-shared-secret"},
    )
```

Then register it in `inventory/webhooks/__init__.py`:
```python
from inventory.webhooks.new_employee_webhook import build_new_employee_webhook

webhook_builders = [
    build_new_employee_webhook,
]
```

After `make inventory-registration`, Orkes creates the webhook URL:
```
https://your-orkes-domain/webhook/a1b2c3d4-e5f6-7890-abcd-ef1234567890
```

Any POST to that URL (with the correct `X-Auth-Token` header) will trigger the `onboard-new-employee` workflow.

---

### Part B — The Input Schema

Create `inventory/schemas/onboard_new_employee_input.yaml`:

```yaml
workflow-input-onboard_new_employee:
  type: object
  properties:
    email:
      type: string
      description: The new employee's email address
    name:
      type: string
      description: The new employee's full name
    google_group:
      type: string
      description: The Google Group email to add the user to
    slack_channel:
      type: string
      description: The Slack channel ID to post the announcement in
  required:
    - email
    - name
    - google_group
    - slack_channel
```

This file is automatically picked up by the schema loader — no registration line needed.

---

### Part C — The Workflow

Create `inventory/workflows/onboard_new_employee.py`:

```python
from conductor.client.http.models import SchemaDef, SchemaType
from conductor.client.workflow.task.http_task import HttpTask, HttpInput, HttpMethod

from helpers.tagged_workflow_def import TaggedWorkflowDef
from inventory.tags import (
    ENVIRONMENT_TYPE_PRODUCTION_TAG,
    ENVIRONMENT_NAME_PRODUCTION_TAG,
    PLATFORM_CF4_TAG,
    COST_CENTER_IT_TAG,
    CLIENT_INTERNAL_TAG,
)


def build_onboard_new_employee() -> TaggedWorkflowDef:
    wf = TaggedWorkflowDef(
        name="onboard-new-employee",
        description="Adds a new employee to their Google Group and announces them on Slack",
        version=1,
        input_parameters=["email", "name", "google_group", "slack_channel"],
        output_parameters={
            "google_status": "${add_to_group_ref.output.response.statusCode}",
            "slack_ok": "${slack_post_ref.output.response.body.ok}",
        },
        schema_version=2,
        restartable=True,
        timeout_policy="ALERT_ONLY",
        timeout_seconds=5 * 24 * 60 * 60,
        input_schema=SchemaDef(
            name="workflow-input-onboard_new_employee",
            version=1,
            type=SchemaType.JSON,
        ),
        enforce_schema=True,
        tags=[
            ENVIRONMENT_TYPE_PRODUCTION_TAG,
            ENVIRONMENT_NAME_PRODUCTION_TAG,
            PLATFORM_CF4_TAG,
            COST_CENTER_IT_TAG,
            CLIENT_INTERNAL_TAG,
        ],
    )

    wf.tasks = [

        # Task 1: Add the user to their Google Group
        # ${workflow.input.email} reads from the workflow's input
        # ${workflow.variables.GOOGLE_API_TOKEN} reads from Orkes environment variables
        HttpTask(
            task_ref_name="add_to_group_ref",
            http_input=HttpInput(
                uri="https://admin.googleapis.com/admin/directory/v1/groups/${workflow.input.google_group}/members",
                method=HttpMethod.POST,
                content_type="application/json",
                body={
                    "email": "${workflow.input.email}",
                    "role": "MEMBER",
                },
                headers={
                    "Authorization": "Bearer ${workflow.variables.GOOGLE_API_TOKEN}",
                },
            ),
        ).to_workflow_task(),

        # Task 2: Post to Slack
        # ${add_to_group_ref.output.response.statusCode} reads the previous task's output
        HttpTask(
            task_ref_name="slack_post_ref",
            http_input=HttpInput(
                uri="https://slack.com/api/chat.postMessage",
                method=HttpMethod.POST,
                content_type="application/json",
                body={
                    "channel": "${workflow.input.slack_channel}",
                    "text": "Welcome to the team, ${workflow.input.name}!",
                },
                headers={
                    "Authorization": "Bearer ${workflow.variables.SLACK_BOT_TOKEN}",
                },
            ),
        ).to_workflow_task(),

    ]

    return wf
```

### The `${...}` Expression Syntax Explained

These expressions are how data flows between tasks and workflow inputs:

| Expression | What it reads |
|---|---|
| `${workflow.input.fieldName}` | A field from the workflow's input (the JSON that was passed when it started) |
| `${workflow.variables.KEY}` | A value from Orkes's internal environment variable store |
| `${task_ref.output.response.statusCode}` | The HTTP status code returned by an HTTP task |
| `${task_ref.output.response.body}` | The full JSON response body from an HTTP task |
| `${task_ref.output.response.body.field}` | A specific field from the JSON response body |
| `${task_ref.output.someKey}` | An output field from a sub-workflow task |

The `task_ref` part is the `task_ref_name` you gave the task when you defined it in Python (e.g., `add_to_group_ref`, `slack_post_ref`).

---

### Part D — Register Everything

Add the builder to `inventory/workflows/__init__.py`:

```python
from inventory.workflows.onboard_new_employee import build_onboard_new_employee

workflow_builders = [
    build_pilot_random_fact,
    build_onboard_new_employee,
]
```

Then run:
```bash
make inventory-validation   # check tags and schemas first
make inventory-registration # push to Orkes
```

Now the workflow is live and the webhook URL is active.

---

### Part E — What Happens at Runtime

```
1. Identity system POSTs to:
   https://your-orkes-domain/webhook/a1b2c3d4-e5f6-7890-abcd-ef1234567890
   Body: { "email": "jane@company.com", "name": "Jane Doe",
           "google_group": "engineering@company.com", "slack_channel": "C123" }

2. Orkes validates the X-Auth-Token header → matches

3. Orkes starts "onboard-new-employee" with the body as input

4. Orkes validates input against the schema → all required fields present

5. Task 1 runs: POST to Google API
   → Orkes injects ${workflow.input.google_group} → "engineering@company.com"
   → Orkes injects ${workflow.variables.GOOGLE_API_TOKEN} from its env store
   → Google responds 200 OK
   → Response body stored as add_to_group_ref.output.response

6. Task 2 runs: POST to Slack API
   → Orkes injects ${workflow.input.slack_channel} → "C123"
   → Orkes injects ${workflow.input.name} → "Jane Doe"
   → Slack responds { "ok": true, "ts": "1234567890.123" }
   → Response body stored as slack_post_ref.output.response

7. Workflow status → COMPLETED
   Output: { "google_status": 200, "slack_ok": true }
```

---

## 6. Infrastructure: What Runs Where

### The Orkes Conductor Server

The Orkes Conductor server is the central piece. It can run in two ways:

**Option A — Orkes Cloud (managed)**
Orkes (the company) hosts and manages the server. You pay for access. Your `CONDUCTOR_SERVER_URL` will be something like `https://your-cluster.orkesconductor.io/api`. You do not manage the underlying infrastructure.

**Option B — Local Docker (for development)**
```bash
docker volume create postgres
docker volume create redis
docker run -i -p 8090:8080 -p 3000:5000 \
    --mount source=redis,target=/redis \
    --mount source=postgres,target=/pgdata \
    --add-host=host.docker.internal:host-gateway \
    orkesio/orkes-conductor-standalone:latest
```
The web UI is at `http://localhost:3000`. The API is at `http://localhost:8090/api`.

> **Note:** The Docker image requires an access key from the Orkes DockerHub account. The key is stored in your GitHub repository's Actions variables — see the README for details.

### What Cloud Services This Project Uses Directly

This foundational project has minimal cloud dependencies. The only external services it interacts with are:

| Service | What for | When used |
|---|---|---|
| **Orkes Conductor** (hosted) | Running the workflows | Always — this is the core |
| **GitHub Actions** | CI validation and deploying the inventory | On every PR and push to main |
| **AWS S3** (optional) | Storing translated workflow exports | Only when running `inventory-publish.yml` — this is for a separate consumer of the exports |

The workflows you *write* in this project can call any REST API they need to (Slack, Google, etc.) — but those are integrations inside your workflow logic, not dependencies of this repo itself.

---

## 7. How to Connect to a Live Orkes Instance

### Getting Your Credentials

Whether you are using Orkes Cloud or a self-hosted instance, you need:

1. Log into the Orkes web UI
2. Go to **Settings → Applications**
3. Click **Create Application** (or use an existing one)
4. Copy the **Key ID** and **Key Secret**

These are your `CONDUCTOR_AUTH_KEY` and `CONDUCTOR_AUTH_SECRET`.

### Local Development Setup

In the `orkes/` directory, edit your `.env` file:

```env
CONDUCTOR_SERVER_URL=https://your-cluster.orkesconductor.io/api
CONDUCTOR_AUTH_KEY=your-key-id-here
CONDUCTOR_AUTH_SECRET=your-key-secret-here
STUDIO_JOBS_WEBHOOK_AUTH_TOKEN=a-token-you-choose-for-incoming-webhooks
```

Then push everything to your instance:
```bash
make inventory-registration
```

### Verifying It Worked

After registration:
1. Open the Orkes web UI
2. Go to **Definitions → Workflows** — you should see `pilot-random-fact` (and any others you added)
3. Go to **Definitions → Schema** — you should see any schemas you registered
4. Go to **Settings → Environment Variables** — you should see any env vars you uploaded

To run a workflow manually as a test:
1. Click on a workflow name
2. Click **Run Workflow**
3. Enter the input JSON and click **Run**
4. You are taken to the live execution view

### For CI/CD (GitHub Actions)

Instead of a `.env` file, secrets are stored in GitHub Environments (`ai-studio-dev` and `ai-studio-prod`). The `inventory-registration.yml` workflow reads them and passes them as environment variables when running `make inventory-registration`. See `docs/github-repo-setup-plan.md` for the full setup.

---

## 8. How to Create a New Workflow in the UI

The Orkes web UI has a visual workflow builder. This is useful for prototyping and exploring. However, **workflows built in the UI are not saved in this repo**. Once you are happy with what you built, you must translate it into Python code and add it to this repo. Use the UI for exploring and testing, not as the source of truth.

---

### Step 1 — Open the Workflow Builder

1. Log into the Orkes web UI
2. In the left sidebar, click **Definitions → Workflows**
3. Click the **+ Define Workflow** button (top right)

---

### Step 2 — Set the Workflow Properties

A properties panel opens on the right. Fill in:

- **Name** — this must exactly match what you will use in the Python `name=` field. Use underscores or hyphens (no spaces). Follow the naming convention: `{purpose}_{action}` (e.g., `onboard_new_employee`)
- **Description** — one sentence about what this workflow does
- **Version** — leave as `1`
- **Schema version** — set to `2`
- **Timeout policy** — `ALERT_ONLY` (the workflow sends an alert when it times out but keeps running)
- **Timeout (seconds)** — `432000` (5 days is the standard default)

Click **Save**.

---

### Step 3 — Define an Input Schema

Before adding tasks, define what data the workflow expects. This is optional in the UI but required for production workflows in this project.

1. In a new browser tab, go to **Definitions → Schema → + Define Schema**
2. Enter the schema name: `workflow-input-{your_workflow_name}` (e.g., `workflow-input-onboard_new_employee`)
3. Enter the JSON Schema in the editor. Example:

```json
{
  "type": "object",
  "properties": {
    "email": { "type": "string", "description": "User email" },
    "name":  { "type": "string", "description": "User full name" }
  },
  "required": ["email", "name"]
}
```

4. Click **Save**
5. Back in the workflow editor, find the **Input** section and set the **Input Schema** to the name you just created
6. Check the **Enforce Schema** checkbox

---

### Step 4 — Add Tasks

In the workflow canvas, click the **+** button between the Start and End nodes. A task picker appears.

#### HTTP Task — to call an external REST API

1. Select **HTTP**
2. Fill in the right panel:
   - **Task reference name** — a unique ID for this step within this workflow (e.g., `slack_post_ref`). You will use this to reference the task's output in later steps.
   - **URI** — the API endpoint. You can embed expressions: `https://slack.com/api/chat.postMessage`
   - **Method** — GET, POST, PUT, DELETE
   - **Content Type** — `application/json`
   - **Body** — the request JSON. Use `${workflow.input.field}` to inject input values, `${previous_task_ref.output.response.body.field}` to use a previous task's output
   - **Headers** — click **+ Add Header** to add auth headers, e.g.:
     - Key: `Authorization` → Value: `Bearer ${workflow.variables.SLACK_BOT_TOKEN}`

#### Sub-Workflow Task — to call another workflow

1. Select **SUB_WORKFLOW**
2. Fill in:
   - **Task reference name** — unique ID
   - **Workflow name** — the exact name of the sub-workflow to call
   - **Version** — usually `1`
   - **Input mappings** — map this workflow's data to the sub-workflow's input fields

#### Fork/Join — for running steps in parallel

1. Select **FORK_JOIN** — this creates two parallel branches with a JOIN at the end
2. Add tasks inside each branch independently
3. All branches must complete before the workflow continues past the JOIN

#### Switch — for if/else logic

1. Select **SWITCH**
2. Set the **Switch expression** — an expression whose result determines which branch to take, e.g., `${workflow.input.action}`
3. Add **cases** — one per expected value. The task routes to the matching case at runtime.

#### Human Task — for manual approval

1. Select **HUMAN**
2. Fill in:
   - **Task reference name**
   - **Display name** — what the person sees in their task inbox
   - **Assignments** — who receives this task (by email or group)
3. The workflow pauses here until the assigned person completes the task in the Orkes UI

#### Wait Task — for pausing until an external signal

1. Select **WAIT**
2. The workflow pauses until you explicitly send a signal via the Orkes API or a webhook

---

### Step 5 — Define Output Parameters

In the workflow editor, scroll to the **Output** section. Here you define what data the workflow exposes when it completes.

This is a key-value map. The values are expressions pointing to task outputs:

```json
{
  "statusCode": "${slack_post_ref.output.response.statusCode}",
  "slackOk": "${slack_post_ref.output.response.body.ok}"
}
```

---

### Step 6 — Test the Workflow

1. Click **Save**
2. Click **Run Workflow**
3. Enter the input JSON in the dialog that appears
4. Click **Run**
5. You land on the **Execution** view — you can see each task's status, click on any task to see its exact input and output, and trace through the run

---

### Step 7 — Export the Definition

Before writing Python code, you can look at the raw JSON definition:
1. In the workflow editor, look for the **Code** or **JSON** view (usually a tab or toggle)
2. Copy the JSON — it shows you the exact structure Orkes uses internally, which helps when writing the Python equivalent

---

## 9. How to Create a New Workflow in Code

This is the permanent, version-controlled way. All production workflows must live here.

---

### Checklist

Before you start writing, make sure you have:
- [ ] A workflow name (follow the naming convention)
- [ ] A list of input fields the workflow needs
- [ ] A clear picture of the steps (what API calls, in what order)
- [ ] The correct tags for your workflow (see the tags table below)

---

### File Layout

For a workflow named `add_user_to_google_group`, you create:

```
inventory/workflows/add_user_to_google_group.py    ← the workflow builder
inventory/schemas/add_user_to_google_group_input.yaml  ← the input schema
inventory/workflows/tests/test_add_user_to_google_group.py ← the test
```

And update one existing file:
```
inventory/workflows/__init__.py  ← add your builder to workflow_builders
```

---

### Step 1 — Write the workflow file

Full template with all required fields:

```python
from conductor.client.http.models import SchemaDef, SchemaType
from conductor.client.workflow.task.http_task import HttpTask, HttpInput, HttpMethod

from helpers.tagged_workflow_def import TaggedWorkflowDef
from inventory.tags import (
    ENVIRONMENT_TYPE_PRODUCTION_TAG,   # mandatory
    ENVIRONMENT_NAME_PRODUCTION_TAG,   # mandatory
    PLATFORM_CF4_TAG,                  # mandatory
    COST_CENTER_IT_TAG,                # mandatory
    CLIENT_INTERNAL_TAG,               # mandatory
)


def build_add_user_to_google_group() -> TaggedWorkflowDef:
    wf = TaggedWorkflowDef(
        name="add_user_to_google_group",          # must match the file name convention
        description="Adds a user to a Google Group via the Directory API",
        version=1,                                 # do not increment unless explicitly needed
        input_parameters=["email", "group_key"],  # all expected input fields
        output_parameters={
            "status": "${add_member_ref.output.response.statusCode}",
        },
        schema_version=2,                          # always 2 for new workflows
        restartable=True,
        timeout_policy="ALERT_ONLY",
        timeout_seconds=5 * 24 * 60 * 60,         # 5 days (adjust if you have a shorter SLA)
        input_schema=SchemaDef(
            name="workflow-input-add_user_to_google_group",  # must match the YAML file's top-level key
            version=1,
            type=SchemaType.JSON,
        ),
        enforce_schema=True,
        tags=[
            ENVIRONMENT_TYPE_PRODUCTION_TAG,
            ENVIRONMENT_NAME_PRODUCTION_TAG,
            PLATFORM_CF4_TAG,
            COST_CENTER_IT_TAG,
            CLIENT_INTERNAL_TAG,
        ],
    )

    wf.tasks = [
        HttpTask(
            task_ref_name="add_member_ref",
            http_input=HttpInput(
                uri="https://admin.googleapis.com/admin/directory/v1/groups/${workflow.input.group_key}/members",
                method=HttpMethod.POST,
                content_type="application/json",
                body={
                    "email": "${workflow.input.email}",
                    "role": "MEMBER",
                },
                headers={
                    "Authorization": "Bearer ${workflow.variables.GOOGLE_API_TOKEN}",
                },
            ),
        ).to_workflow_task(),
    ]

    return wf
```

---

### Step 2 — Write the input schema

`inventory/schemas/add_user_to_google_group_input.yaml`:

```yaml
workflow-input-add_user_to_google_group:   # must match SchemaDef name in the Python file
  type: object
  properties:
    email:
      type: string
      description: Email address of the user to add
    group_key:
      type: string
      description: The email address or unique ID of the Google Group
  required:
    - email
    - group_key
```

> **Critical:** The top-level YAML key (`workflow-input-add_user_to_google_group`) must exactly match the `name` field inside `SchemaDef(name=...)` in your Python file. If they differ, validation will fail.

The schema file is auto-discovered — you do not need to register it anywhere.

---

### Step 3 — Register the workflow

Open `inventory/workflows/__init__.py` and add your builder:

```python
from inventory.workflows.add_user_to_google_group import build_add_user_to_google_group

workflow_builders = [
    build_pilot_random_fact,
    build_add_user_to_google_group,   # ← add here
]
```

---

### Step 4 — Validate

```bash
make inventory-validation
```

This will:
1. Call `has_valid_tags()` on every workflow — checks all 5 mandatory tags are present and have valid values
2. Collect all schema names referenced by workflows
3. Collect all schema names that exist in `inventory/schemas/`
4. Fail if any schema exists but is not referenced (unused schema), or if a workflow references a schema that doesn't exist

If it passes, you'll see:
```
Validating workflow: add_user_to_google_group/1
All loaded schemas are referenced by at least one workflow.
```

---

### Step 5 — Push to Orkes

```bash
make inventory-registration
```

---

### Step 6 — Write a test

Integration tests connect to your Orkes instance and use its test API to execute the workflow with **mocked task outputs** — no real HTTP calls are made to Google or Slack.

`inventory/workflows/tests/test_add_user_to_google_group.py`:

```python
import unittest
from conductor.client.http.models.workflow_test_request import WorkflowTestRequest
from helpers.clients import get_orkes_clients, execution_url
from inventory.workflows.add_user_to_google_group import build_add_user_to_google_group


class TestAddUserToGoogleGroup(unittest.TestCase):
    def setUp(self):
        self.workflow_client = get_orkes_clients().get_workflow_client()

    def test_happy_path(self):
        # Define mock outputs for each task by its task_ref_name
        # The key must exactly match the task_ref_name in your workflow Python file
        task_ref_to_mock_output = {
            "add_member_ref": [{
                "status": "COMPLETED",
                "output": {
                    "response": {
                        "statusCode": 200,
                        "body": {"kind": "admin#directory#member", "email": "jane@company.com"}
                    }
                }
            }]
        }

        wf = build_add_user_to_google_group()
        test_request = WorkflowTestRequest(
            name=wf.name,
            version=wf.version,
            workflow_def=wf,
            input={"email": "jane@company.com", "group_key": "engineering@company.com"},
            task_ref_to_mock_output=task_ref_to_mock_output,
        )

        run = self.workflow_client.test_workflow(test_request)
        print(execution_url(run.workflow_id))  # prints a link to view the run in the UI
        while run.is_running():
            run = self.workflow_client.get_workflow(run.workflow_id)

        self.assertEqual(run.status, "COMPLETED")
        self.assertEqual(len(run.failed_reference_task_names), 0)
        self.assertEqual(run.output["status"], 200)


if __name__ == "__main__":
    unittest.main()
```

Run the test (requires a live Orkes connection via `.env`):
```bash
cd inventory/workflows/tests
python -m unittest test_add_user_to_google_group.py
```

---

### Mandatory Tags Reference

All workflows must carry exactly these 5 tags. Pick the constant that matches your workflow's context:

| Tag | Available constants | Meaning |
|---|---|---|
| `EnvironmentType` | `ENVIRONMENT_TYPE_PRODUCTION_TAG` `ENVIRONMENT_TYPE_NON_PRODUCTION_TAG` | Is this for production or a test environment? |
| `EnvironmentName` | `ENVIRONMENT_NAME_PRODUCTION_TAG` `ENVIRONMENT_NAME_STAGING_TAG` `ENVIRONMENT_NAME_DEVELOPMENT_TAG` `ENVIRONMENT_NAME_UAT_TAG` | Which named environment |
| `CostCenter` | `COST_CENTER_ENGINEERING_TAG` `COST_CENTER_CTS_TAG` `COST_CENTER_IT_TAG` | Which team's budget this belongs to |
| `Client` | `CLIENT_INTERNAL_TAG` `CLIENT_DEMO_TAG` `CLIENT_AURORA_TAG` etc. | Which client or project this is for |
| `Platform` | `PLATFORM_CF4_TAG` `PLATFORM_CF2_TAG` `PLATFORM_HASTY_TAG` `PLATFORM_AIP_TAG` | Which platform this workflow lives on |

All constants are imported from `inventory.tags`.

---

### Common Mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Forget to add builder to `workflow_builders` | Workflow exists as a Python object but is never registered on Orkes | Add it to the list in `__init__.py` |
| Schema YAML key doesn't match `SchemaDef(name=...)` | `make inventory-validation` fails with an unused or missing schema error | Make the YAML key and the `name=` value identical |
| `output_parameters` references a wrong `task_ref_name` | Workflow runs but output fields are empty or `null` | Check spelling — the `task_ref` in the expression must exactly match the `task_ref_name` in the task definition |
| Missing one mandatory tag | `make inventory-validation` fails with "X is missing" | Add the missing tag constant to the `tags=[]` list |
| Tag has an invalid value | `make inventory-validation` fails with "X has unexpected value: Y" | Use a predefined constant from `inventory.tags` instead of a raw string |

---

## 10. The Full Deploy Pipeline (Code → Live)

```
Developer writes:
  inventory/workflows/my_workflow.py
  inventory/schemas/my_workflow_input.yaml
  inventory/workflows/tests/test_my_workflow.py
  (updates inventory/workflows/__init__.py)
         │
         ▼
make inventory-validation     ← run locally first
make inventory-registration   ← push to local/dev Orkes instance for manual testing
         │
         ▼
git push → open Pull Request on GitHub
         │
         ├── GitHub Actions triggers automatically:
         │     python-validation.yml   → ruff linting
         │     inventory-validation.yml → tag + schema check
         │     unit-tests.yml          → runs helpers/ unit tests
         │     ci-sonar.yaml           → SonarCloud code quality
         │
         ▼
PR reviewed and approved → merged to main
         │
         ▼
Developer triggers workflow_dispatch on inventory-registration.yml
         │
         ├── Select environment: ai-studio-dev or ai-studio-prod
         ├── If prod: GitHub waits for required reviewer approval
         │
         ▼
GitHub Actions runs make inventory-registration
  using secrets from the chosen GitHub Environment:
    CONDUCTOR_SERVER_URL  → the live Orkes cluster URL
    CONDUCTOR_AUTH_KEY    → the application key
    CONDUCTOR_AUTH_SECRET → the application secret
         │
         ▼
Workflow is live on the Orkes cluster
External systems can now trigger it via webhook or API
```

---

## 11. Glossary

| Term | Definition |
|---|---|
| **Orkes Conductor** | The orchestration engine — the server that stores and runs your workflows |
| **Workflow** | A named, versioned sequence of tasks with defined inputs, outputs, tags, and a timeout |
| **Task** | A single step in a workflow (HTTP call, sub-workflow, human approval, parallel fork, etc.) |
| **Task reference name** (`task_ref_name`) | A unique ID you give a task *within a single workflow*. Used as the prefix in `${task_ref.output...}` expressions to read that task's output |
| **Sub-workflow** | A workflow called as a step inside another workflow — the main reuse mechanism |
| **Schema** | A JSON Schema (written as YAML) that defines and enforces the shape of a workflow's input or output data |
| **Webhook** | An HTTP endpoint on Orkes that external systems POST to in order to start or resume a workflow |
| **Human task** | A task that pauses the workflow until a specific person completes a form in the Orkes UI |
| **Fork/Join** | A task pair that runs multiple branches in parallel and then waits for all to finish before continuing |
| **`TaggedWorkflowDef`** | This project's Python class that wraps Orkes's `WorkflowDef` to add the mandatory tags system |
| **Mandatory tags** | The 5 metadata labels every workflow in this project must have: `EnvironmentType`, `EnvironmentName`, `CostCenter`, `Client`, `Platform` |
| **`workflow_builders`** | The Python list in `inventory/workflows/__init__.py` — the central registry. If a workflow's builder is not in this list, it will never be registered |
| **`enforce_schema`** | A flag that tells Orkes to reject workflow start requests that don't match the declared input schema |
| **`output_parameters`** | A dict in the workflow definition where you declare what the workflow returns, using `${...}` expressions pointing to task outputs |
| **Inventory** | Everything in the `inventory/` folder — the collection of all workflow, task, schema, webhook, and environment variable definitions for this project |
| **Registration** | The act of pushing the inventory to an Orkes instance via `make inventory-registration` |
| **conductor-python** | The official Python SDK for Orkes Conductor, used to build workflow definitions as Python objects and register them via the Orkes API |
