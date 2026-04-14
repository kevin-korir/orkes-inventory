# GitHub Repository Setup Plan: Orkes Conductor Inventory

**Date:** 2026-04-14
**Stack:** Python 3.13, conductor-python SDK, Ruff, Make, SonarCloud
**Validated against:** GitHub official docs (via Context7), GitHub ecosystem best practices

---

## Table of Contents

1. [Repository Creation](#1-repository-creation)
2. [Branch Strategy](#2-branch-strategy)
3. [Branch Protection Rules](#3-branch-protection-rules)
4. [GitHub Environments](#4-github-environments)
5. [Secrets and Variables Reference](#5-secrets-and-variables-reference)
6. [CI/CD Workflow Fixes](#6-cicd-workflow-fixes)
7. [Recommended Additional Workflows](#7-recommended-additional-workflows)
8. [Implementation Order](#8-implementation-order)

---

## 1. Repository Creation

### Recommended Settings

| Setting | Value | Rationale |
|---|---|---|
| **Name** | `orkes-inventory` | Matches `pyproject.toml` project name; unambiguous |
| **Visibility** | Private | Contains internal workflow logic and references to customer names |
| **Description** | `Code-as-config inventory for Orkes Conductor — workflow, task, schema, webhook, and environment-variable definitions` | |
| **Topics** | `orkes`, `conductor`, `python`, `code-as-config`, `ci-cd` | Enables GitHub org-level discovery |
| **Default branch** | `main` | Already used by current push triggers |
| **Auto-delete head branches** | Enabled | Keeps the branch list clean after PR merges |
| **Merge strategy** | Squash merge only | Keeps `main` history linear; each PR becomes one atomic commit |
| **Allow auto-merge** | Enabled | Allows Dependabot and bot PRs to self-merge once checks pass |
| **Wiki** | Disabled | Content lives in `README.md` and `.github/instructions/` |

### Configure via `gh` CLI (after creation)

```bash
gh repo edit cloudfactory/orkes-inventory \
  --default-branch main \
  --delete-branch-on-merge \
  --enable-squash-merge \
  --disable-merge-commit \
  --disable-rebase-merge \
  --enable-auto-merge
```

---

## 2. Branch Strategy

### Model: GitHub Flow (trunk-based)

This is the right fit because there is no versioned release artifact — the "release" is pushing definitions to an Orkes Conductor instance. Deployments are manual (`workflow_dispatch`) and environment-gated. All work happens in short-lived branches off `main`, merged via PR.

### Branch Naming Conventions

| Branch type | Pattern | Example |
|---|---|---|
| Feature / new workflow | `feat/<ticket>-<slug>` | `feat/OI-42-add-user-to-google-group` |
| Bug fix | `fix/<ticket>-<slug>` | `fix/OI-55-missing-platform-tag` |
| Chore / infra | `chore/<slug>` | `chore/pin-action-shas` |
| Hotfix to main | `hotfix/<slug>` | `hotfix/broken-schema-loader` |

---

## 3. Branch Protection Rules

Use **GitHub Rulesets** (the modern replacement for legacy branch protection, GA since 2024).
Navigate to: Settings > Rules > Rulesets > New ruleset.

> **Gotcha:** Multiple rulesets targeting the same branch are aggregated — the most restrictive version of any conflicting rule applies. Rulesets support **bypass actors** (specific users, teams, or Apps that can bypass the ruleset) — use this for release bots or Dependabot rather than disabling rules globally.
>
> **Gotcha for signed commits:** If `Require signed commits` is enabled, AI coding agents (e.g., GitHub Copilot) cannot push. Add them as a bypass actor if needed.

### Ruleset: `protect-main`

| Setting | Value |
|---|---|
| **Enforcement status** | Active |
| **Target branches** | Include: `main` |
| **Restrict deletions** | On |
| **Require linear history** | On (enforces squash merges) |
| **Require signed commits** | Enable once team has GPG/SSH signing set up |
| **Require a pull request before merging** | On |
| — Required approvals | 1 |
| — Dismiss stale pull request approvals when new commits are pushed | On |
| — Require review from Code Owners | On (once `CODEOWNERS` is added) |
| — Require approval of the most recent reviewable push | On |
| **Require status checks to pass** | On |
| — Required checks | See below |
| **Require branches to be up to date** | On |
| **Block force pushes** | On |

### Required Status Checks (exact names)

GitHub matches `<workflow name> / <job name>` exactly:

- `Validate Python Files / validate-python`
- `Validate Inventory Files / validate`
- `Validate JSON Files / validate-json`
- `Validate JavaScript Files / validate-js`
- `Unit Tests / test`
- `CI: Sonar / Scan`

Confirm these names after the workflow fixes in Section 6 are applied.

### `CODEOWNERS` file

Create `.github/CODEOWNERS`:

```
# Default owners for everything
*                    @cloudfactory/orkes-team

# Workflow definitions — require a second review from a domain expert
inventory/workflows/ @cloudfactory/orkes-team

# CI/CD configuration — require platform team sign-off
.github/             @cloudfactory/platform-team
```

---

## 4. GitHub Environments

### Create Two Environments

| Environment | Purpose | Protection |
|---|---|---|
| `dev` | Development Orkes Conductor instance | No required reviewers — allow feature branches |
| `prod` | Production Orkes Conductor instance | Required reviewers + `main` branch only |

> **How environments work:** Once a job references `environment: <name>`, GitHub gates the job on that environment's protection rules before exposing the environment's secrets and variables. Environment secrets take precedence over repo-level secrets of the same name.

### Environment: `dev`

- **Required reviewers:** None (frictionless dev deploys)
- **Deployment branches:** `main` and `feat/**` (allows testing from feature branches against dev)
- **Wait timer:** 0

### Environment: `prod`

- **Required reviewers:** At least 2 named reviewers or your platform team
- **Prevent self-review:** On
- **Deployment branches:** `main` only
- **Wait timer:** 10 minutes (window to cancel an accidental trigger)

### Create via `gh` CLI

```bash
# dev
gh api repos/cloudfactory/orkes-inventory/environments/dev \
  --method PUT \
  --field wait_timer=0

# prod (replace <team_id> with the GitHub team's numeric ID)
gh api repos/cloudfactory/orkes-inventory/environments/prod \
  --method PUT \
  --field wait_timer=10 \
  --field 'reviewers=[{"type":"Team","id":<team_id>}]' \
  --field 'deployment_branch_policy={"protected_branches":false,"custom_branch_policies":true}'

gh api repos/cloudfactory/orkes-inventory/environments/prod/deployment-branch-policies \
  --method POST \
  --field name=main \
  --field type=branch
```

---

## 5. Secrets and Variables Reference

### Scoping Principle

- **Environment-scoped** — values that differ between dev and prod, or that gate access to production systems.
- **Repository-scoped** — values used by workflows that do not run inside an environment context (e.g., SonarCloud).
- **Organization-scoped** — values shared across multiple repos in the org.

### Repository-Level Secrets

| Name | Description |
|---|---|
| `SONAR_TOKEN` | SonarCloud analysis token for the `orkes` project |

> **Action:** Remove `ORG_GITHUB_TOKEN` from `ci-sonar.yaml` and replace with the built-in `secrets.GITHUB_TOKEN`. The built-in token has all permissions the Sonar action needs for PR decoration.

### Environment: `dev` — Secrets

| Name | Description |
|---|---|
| `CONDUCTOR_SERVER_URL` | Dev Orkes cluster API URL (e.g. `https://dev.orkesconductor.io/api`) |
| `CONDUCTOR_AUTH_KEY` | Dev Orkes application key |
| `CONDUCTOR_AUTH_SECRET` | Dev Orkes application secret |

### Environment: `prod` — Secrets

| Name | Description |
|---|---|
| `CONDUCTOR_SERVER_URL` | Prod Orkes cluster API URL |
| `CONDUCTOR_AUTH_KEY` | Prod Orkes application key |
| `CONDUCTOR_AUTH_SECRET` | Prod Orkes application secret |

> **Note on other secrets in the existing code:** The current `inventory-registration.yml` also passes `NOTIFICATION_SINK` and `STUDIO_JOBS_WEBHOOK_AUTH_TOKEN`. These are carry-overs from the AI Studio project and are not needed for this foundational repo. Remove them from the workflow file when applying the fix in Section 6c.

---

## 6. CI/CD Workflow Fixes

### SHA-Pinning Reference

All actions must be pinned to a commit SHA, not a mutable tag. Verify these before applying:

| Action | Tag | SHA |
|---|---|---|
| `actions/checkout` | `v4` | `11bd71901bbe5b1630ceea73d27597364c9af683` |
| `actions/setup-python` | `v5` | `0b93645e9fea7318ecaed2b359559ac225c90a2f` |
| `SonarSource/sonarqube-scan-action` | `v5` | Verify on SonarSource repo |
| `astral-sh/ruff-action` | `v3` | Verify on astral-sh repo |

**To find a SHA:**
```bash
gh api /repos/actions/checkout/git/ref/tags/v4 --jq '.object.sha'
```

> **Note:** Dependabot handles SHA-pinned actions correctly — it will open PRs to update them to the latest commit SHA automatically (see Section 6f).

---

### 6a. `python-validation.yml` — add `pull_request` trigger

**Problem:** Only runs on `push`. PRs from feature branches get no lint feedback until after the commit is already on the branch.

```yaml
name: Validate Python Files

on:
  push:
    branches: [main]
    paths:
      - '**/*.py'
      - 'pyproject.toml'
  pull_request:
    paths:
      - '**/*.py'
      - 'pyproject.toml'

concurrency:
  group: ${{ github.workflow }}-${{ github.head_ref || github.run_id }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  validate-python:
    name: Lint & Format check
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout
        uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4
      - name: Install ruff
        uses: astral-sh/ruff-action@<SHA>  # v3
        with:
          version-file: "pyproject.toml"
      - name: Validate python files
        run: make check-python-code
```

**Changes from current:** Added `pull_request` trigger with path filter; scoped `push` to `main` only; added `concurrency`; removed unnecessary `id-token: write` and `pull-requests: read`; added `timeout-minutes`.

---

### 6b. `inventory-validation.yml` — add `pull_request` trigger + fix permissions

**Problem:** Only runs on `push`. Has `id-token: write` with no OIDC usage — this is an over-grant. Step is named "Deploy workflows" but only validates.

```yaml
name: Validate Inventory Files

on:
  push:
    branches: [main]
    paths:
      - 'inventory/**'
      - 'helpers/**'
      - 'main.py'
      - 'requirements.txt'
  pull_request:
    paths:
      - 'inventory/**'
      - 'helpers/**'
      - 'main.py'
      - 'requirements.txt'

concurrency:
  group: ${{ github.workflow }}-${{ github.head_ref || github.run_id }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  validate:
    name: Inventory validation
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - name: Checkout
        uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4
      - name: Set up Python
        uses: actions/setup-python@0b93645e9fea7318ecaed2b359559ac225c90a2f  # v5
        with:
          python-version: '3.13'
          cache: 'pip'
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
      - name: Validate inventory
        run: make inventory-validation
```

**Changes from current:** Added `pull_request` trigger; removed `id-token: write` and `pull-requests: read`; added `paths` filters; renamed step to "Validate inventory"; added `cache: 'pip'`.

---

### 6c. `inventory-registration.yml` — add environment scoping (critical fix)

**Problem:** Reads `CONDUCTOR_*` secrets from flat repo-level secrets with no environment gate and no way to target dev vs prod. Anyone who can trigger `workflow_dispatch` deploys to whichever cluster the repo-level secrets point to. It also passes two AI Studio-specific secrets (`NOTIFICATION_SINK`, `STUDIO_JOBS_WEBHOOK_AUTH_TOKEN`) that are not needed in this project.

```yaml
name: Deploy Workflows to Orkes Cluster

on:
  workflow_dispatch:
    inputs:
      environment:
        description: 'Target environment'
        required: true
        type: choice
        default: dev
        options:
          - dev
          - prod

permissions:
  contents: read

jobs:
  deploy:
    name: Register inventory on ${{ inputs.environment }}
    runs-on: ubuntu-latest
    timeout-minutes: 20
    environment: ${{ inputs.environment }}   # <-- KEY FIX: loads environment-scoped secrets
    steps:
      - name: Checkout
        uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4
      - name: Set up Python
        uses: actions/setup-python@0b93645e9fea7318ecaed2b359559ac225c90a2f  # v5
        with:
          python-version: '3.13'
          cache: 'pip'
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
      - name: Deploy workflows
        env:
          CONDUCTOR_SERVER_URL: ${{ secrets.CONDUCTOR_SERVER_URL }}
          CONDUCTOR_AUTH_KEY: ${{ secrets.CONDUCTOR_AUTH_KEY }}
          CONDUCTOR_AUTH_SECRET: ${{ secrets.CONDUCTOR_AUTH_SECRET }}
        run: make inventory-registration
```

**After applying this fix:** Move the three `CONDUCTOR_*` secrets from repo-level into both environment secret stores (`dev` and `prod`), then delete them from the repo-level secret store.

---

### 6d. `ci-sonar.yaml` — fix `GITHUB_TOKEN`, pin actions, fix `sonar.inclusions`

**Step 1 — fix `sonar-project.properties`:**

```properties
sonar.projectKey=orkes
sonar.organization=cloudfactory

# Include Python source and YAML inventory definitions
sonar.inclusions=**/*.py,**/*.yaml

# Exclude test infrastructure, caches, and virtual envs
sonar.exclusions=**/tests/**,**/__pycache__/**,**/orkes-env/**,.github/**

sonar.python.version=3.13
sonar.python.coverage.reportPaths=coverage.xml
```

**Step 2 — fix `ci-sonar.yaml`:**

```yaml
name: 'CI: Sonar'

on:
  pull_request:
  push:
    branches: [main]

concurrency:
  group: ${{ github.workflow }}-${{ github.head_ref || github.run_id }}
  cancel-in-progress: true

permissions:
  contents: read
  pull-requests: read  # required for Sonar to post PR comments

jobs:
  run-scan:
    name: Scan
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - name: Checkout
        uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4
        with:
          fetch-depth: 0
      - name: SonarCloud Scan
        uses: SonarSource/sonarqube-scan-action@<SHA>  # pin to latest v5 SHA
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}   # built-in token — no PAT needed
          SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
```

---

### 6e. New workflow: `unit-tests.yml`

**Problem:** `helpers/test_tag_validator.py` exists but no CI job runs it. The unit tests require only the conductor SDK (no live Orkes connection) and are safe to run on every PR.

> **Note:** Add `pytest` to `requirements.txt` (or a `requirements-dev.txt`).

```yaml
name: Unit Tests

on:
  push:
    branches: [main]
    paths:
      - 'helpers/**'
      - 'inventory/**'
      - 'requirements.txt'
  pull_request:
    paths:
      - 'helpers/**'
      - 'inventory/**'
      - 'requirements.txt'

concurrency:
  group: ${{ github.workflow }}-${{ github.head_ref || github.run_id }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  test:
    name: Unit tests
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - name: Checkout
        uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4
      - name: Set up Python
        uses: actions/setup-python@0b93645e9fea7318ecaed2b359559ac225c90a2f  # v5
        with:
          python-version: '3.13'
          cache: 'pip'
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
      - name: Run unit tests
        working-directory: helpers
        run: python -m pytest test_tag_validator.py -v --tb=short
```

> **Integration tests** (`inventory/workflows/tests/`) require a live Orkes connection — do NOT run them in PR CI. They are appropriate as a post-deploy smoke test (see Section 8a).

---

### 6f. `json-validation.yml` — remove Docker container

**Problem:** The workflow runs inside a `node:24-bullseye` container and installs `jq` via apt. `jq` is pre-installed on `ubuntu-latest` — the container adds 30–60 seconds of startup overhead with no benefit.

Remove the `container` key and the apt install step. The `jq empty` validation command works identically on the bare runner.

---

### 6g. Add Dependabot configuration

Create `.github/dependabot.yml`:

```yaml
version: 2
updates:
  # Keep GitHub Actions versions up to date
  # NOTE: For github-actions, directory "/" is correct — Dependabot automatically
  # looks under .github/workflows/. Do NOT set directory to /.github/workflows/
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
      day: "monday"
      time: "09:00"
      timezone: "Europe/London"
    groups:
      actions:
        patterns:
          - "actions/*"
          - "astral-sh/*"
          - "SonarSource/*"
    commit-message:
      prefix: "chore(deps)"
    labels:
      - "dependencies"
      - "github-actions"

  # Keep Python dependencies up to date
  - package-ecosystem: "pip"
    directory: "/"
    schedule:
      interval: "weekly"
      day: "monday"
      time: "09:00"
      timezone: "Europe/London"
    commit-message:
      prefix: "chore(deps)"
    labels:
      - "dependencies"
      - "python"
    # Use lockfile-only to bump pinned versions rather than adding loose ranges
    versioning-strategy: lockfile-only
```

> **Note:** Dependabot correctly handles SHA-pinned actions — it opens PRs to update the pinned SHA when a new release is available. This is the secure + fresh pattern.

---

### 6h. Add PR template

Create `.github/PULL_REQUEST_TEMPLATE.md`:

```markdown
## What does this PR do?

<!-- One sentence description -->

## Type of change

- [ ] New workflow or task definition
- [ ] Schema change
- [ ] Bug fix (existing workflow/task/schema)
- [ ] Infrastructure / CI change
- [ ] Documentation

## Checklist

- [ ] `make inventory-validation` passes locally
- [ ] `make check-python-code` passes locally
- [ ] All mandatory tags are present and valid (`wf.has_valid_tags()` returns `[]`)
- [ ] New workflow is registered in `inventory/workflows/__init__.py`
- [ ] Unit tests added or updated where applicable

## Linked issues

Closes #
```

---

## 7. Recommended Additional Workflows

### 7a. Post-deploy smoke test

Run integration tests in `inventory/workflows/tests/` after a successful registration deploy, to confirm the just-registered workflows actually execute correctly.

```yaml
name: Post-Deploy Smoke Tests

on:
  workflow_run:
    workflows: ["Deploy Workflows to Orkes Cluster"]
    types: [completed]

permissions:
  contents: read

jobs:
  smoke-test:
    name: Smoke tests
    runs-on: ubuntu-latest
    timeout-minutes: 20
    if: ${{ github.event.workflow_run.conclusion == 'success' }}
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4
      - uses: actions/setup-python@0b93645e9fea7318ecaed2b359559ac225c90a2f  # v5
        with:
          python-version: '3.13'
          cache: 'pip'
      - run: pip install -r requirements.txt
      - name: Run integration smoke tests
        env:
          CONDUCTOR_SERVER_URL: ${{ secrets.CONDUCTOR_SERVER_URL }}
          CONDUCTOR_AUTH_KEY: ${{ secrets.CONDUCTOR_AUTH_KEY }}
          CONDUCTOR_AUTH_SECRET: ${{ secrets.CONDUCTOR_AUTH_SECRET }}
        working-directory: inventory/workflows/tests
        run: python -m pytest . -v --tb=short
```

### 7b. PR auto-labeler

Automatically label PRs based on which `inventory/` subdirectory they touch. Create `.github/labeler.yml` and add the `actions/labeler` workflow.

### 7c. Stale PR manager

Close PRs with no activity after 37 days (30 days stale + 7 days grace). Use `actions/stale`.

---

## 8. Implementation Order

Apply changes in this sequence to avoid blocking the team:

| Priority | Change | Effort | Impact |
|---|---|---|---|
| 1 | Fix `inventory-registration.yml` — add environment scoping, remove AI Studio secrets, rename options to `dev`/`prod` | Medium | Critical — production safety |
| 2 | Create `dev` and `prod` GitHub Environments, add `CONDUCTOR_*` secrets to each | Low | Required for priority 1 to work |
| 3 | Fix `sonar-project.properties` to include `**/*.py` | Trivial | High — Sonar currently scans no Python |
| 4 | Fix `ci-sonar.yaml` to use `GITHUB_TOKEN` instead of `ORG_GITHUB_TOKEN` | Trivial | Security |
| 5 | Add `pull_request` triggers to `inventory-validation.yml` and `python-validation.yml` | Low | High — enables PR gates |
| 6 | Add `unit-tests.yml` workflow + add `pytest` to `requirements.txt` | Medium | Closes the most obvious CI gap |
| 7 | Pin all action SHAs across all workflows | Low | Supply-chain security |
| 8 | Add `.github/dependabot.yml` | Trivial | Keeps action SHAs current automatically |
| 9 | Configure branch protection Ruleset on `main` | Low | Enforces gates — do after new checks are verified working |
| 10 | Remove Docker container from `json-validation.yml` | Trivial | Faster CI runs |
| 11 | Add PR template, labeler, stale manager | Low | Quality of life |
