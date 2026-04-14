# GitHub Ecosystem Setup — Execution Record

**Date:** 2026-04-14
**Executed by:** Claude Code (github-ecosystem-expert agent)
**Repository:** `kevin-korir/orkes-inventory`
**Project:** Orkes Conductor code-as-config inventory (Python 3.13)

---

## Overview

This document records the full setup of the `kevin-korir/orkes-inventory` GitHub repository and CI/CD ecosystem under the `kevin-korir` personal GitHub account. A fresh `git init` was used to produce a clean initial commit on `main`, discarding the prior working-tree state.

---

## Pre-requisites

- `gh` CLI authenticated (`gh auth status` shows `kevin-korir` as the active account with `repo` and `workflow` scopes)
- `git` configured with user name and email
- Python 3.13 available locally

---

## Phase 1: Project File Updates

### 1a. `.gitignore`

Added `orkes-env/` (Python venv directory that lives inside the project folder). Removed the `/docs` entry so project documentation is tracked in git. Final ignored entries:

```
.DS_Store
.vscode/
.idea
*.pyc

# Env file
.env
.venv/
orkes-env/

#claude doc
CLAUDE.md
```

### 1b. `README.md`

Changes made:
- Removed the entire `## AI Studio` section (AI Studio-specific workflows, Knative/CloudEvents, job callbacks — no longer applicable)
- Removed reference to `tools/init-local-orkes.sh` (tools folder was removed during cleanup)
- Added `## CI/CD` section summarising all six GitHub Actions workflows and required secrets
- Updated repo URL reference to `kevin-korir/orkes-inventory`
- SonarCloud badges retained (project key: `orkes`, org: `cloudfactory`)

### 1c. Action SHA Pinning

All workflow files pin actions to immutable commit SHAs. SHAs were resolved on 2026-04-14 using:

```bash
# Each command uses gh api without a leading slash (required on Windows to avoid path rewriting)
gh api "repos/actions/checkout/git/ref/tags/v4" --jq '.object.sha,.object.type'
gh api "repos/actions/setup-python/git/ref/tags/v5" --jq '.object.sha,.object.type'
gh api "repos/astral-sh/ruff-action/git/ref/tags/v3" --jq '.object.sha,.object.type'
# ruff-action v3 is an annotated tag object — dereference it:
gh api "repos/astral-sh/ruff-action/git/tags/146cd51f235777a9bc491eead18e0d5a4b05406a" --jq '.object.sha'
gh api "repos/SonarSource/sonarqube-scan-action/git/ref/tags/v6.0.0" --jq '.object.sha,.object.type'
```

**Resolved SHAs:**

| Action | Tag | Commit SHA | Tag type |
| ------ | --- | ---------- | -------- |
| `actions/checkout` | `v4` | `34e114876b0b11c390a56381ad16ebd13914f8d5` | direct commit |
| `actions/setup-python` | `v5` | `a26af69be951a213d495a4c3e4e4022e16d87065` | direct commit |
| `astral-sh/ruff-action` | `v3` | `4919ec5cf1f49eff0871dbcea0da843445b837e6` | annotated tag (dereferenced) |
| `SonarSource/sonarqube-scan-action` | `v6.0.0` | `fd88b7d7ccbaefd23d8f36f73b59db7a3d246602` | direct commit |

**Files updated:**
- `.github/workflows/inventory-registration.yml` — `actions/checkout`, `actions/setup-python`
- `.github/workflows/inventory-validation.yml` — `actions/checkout`, `actions/setup-python`
- `.github/workflows/python-validation.yml` — `actions/checkout`, `astral-sh/ruff-action`
- `.github/workflows/ci-sonar.yaml` — `actions/checkout`, `SonarSource/sonarqube-scan-action`
- `.github/workflows/json-validation.yml` — `actions/checkout`
- `.github/workflows/unit-tests.yml` — `actions/checkout`, `actions/setup-python`

### 1d. `.github/workflows/unit-tests.yml`

New workflow added to run `pytest` against `helpers/test_tag_validator.py`. Triggers on push to `main` and PRs touching `helpers/**`, `inventory/**`, or `requirements.txt`. Uses SHA-pinned actions and a `concurrency` group to cancel in-progress runs on new pushes. Job name is `Unit tests` — this is the exact string used as the required status check context in branch protection.

### 1e. `.github/dependabot.yml`

Dependabot configured for two ecosystems:
- **`github-actions`** — weekly, Mondays 09:00 Europe/London, grouped into a single `actions` group PR covering `actions/*`, `astral-sh/*`, `SonarSource/*`
- **`pip`** — weekly, Mondays 09:00 Europe/London, `lockfile-only` strategy (avoids unexpected major version bumps)

Both use `chore(deps)` commit prefix and the matching labels (`dependencies` + `github-actions` or `python`).

### 1f. `.github/CODEOWNERS`

Single owner `@kevin-korir` for all paths (personal account — no org teams available):
- `*` — default owner for everything
- `inventory/workflows/` — explicit ownership
- `.github/` — explicit ownership (CI/CD changes require review)

### 1g. `.github/PULL_REQUEST_TEMPLATE.md`

PR template with checklist covering: `make inventory-validation`, `make check-python-code`, tag validity, workflow registration, and unit tests.

---

## Phase 2: Git Reset

**Rationale:** The repository had no prior commits (freshly initialised during cleanup). All files were already staged. No history was discarded.

Pre-wipe inspection results:
- `git log --oneline -5` returned: `fatal: your current branch 'main' does not have any commits yet`
- `git status` showed all project files staged as new files, no prior commits

**Commands executed:**

```bash
cd "C:/Users/kevin.korir_cloudfac/Documents/Orkes/orkes"

# Stage the two files edited after initial staging
git add .github/CODEOWNERS docs/github-setup-execution.md

# Initial commit
git commit -m "Initial commit: Orkes Conductor inventory"
```

Result: `[main (root-commit) 33d0ed1] Initial commit: Orkes Conductor inventory` — 40 files changed, 3486 insertions.

---

## Phase 3: Repository Creation and Initial Push

**Commands executed:**

```bash
# Create private repo under kevin-korir personal account
gh repo create kevin-korir/orkes-inventory \
  --private \
  --description "Code-as-config inventory for Orkes Conductor — workflow, task, schema, webhook, and environment-variable definitions"

# Add remote and push
cd "C:/Users/kevin.korir_cloudfac/Documents/Orkes/orkes"
git remote add origin https://github.com/kevin-korir/orkes-inventory.git
git push -u origin main
```

**Result:** Repository created and initial commit pushed to `https://github.com/kevin-korir/orkes-inventory`

---

## Phase 4: Repository Settings

The `gh repo edit` `--disable-merge-commit` and `--disable-rebase-merge` flags do not exist in this version of the `gh` CLI. The boolean form is required instead.

**Command executed:**

```bash
gh repo edit kevin-korir/orkes-inventory \
  --delete-branch-on-merge \
  --enable-squash-merge \
  --enable-merge-commit=false \
  --enable-rebase-merge=false \
  --enable-auto-merge
```

**Settings confirmed (via `gh repo view --json`):**

| Setting | Value |
| ------- | ----- |
| `squashMergeAllowed` | `true` |
| `mergeCommitAllowed` | `false` |
| `rebaseMergeAllowed` | `false` |
| `deleteBranchOnMerge` | `true` |
| `visibility` | `PRIVATE` |
| `defaultBranchRef.name` | `main` |

> Note: `autoMergeAllowed` is not returned by `gh repo view --json` but was enabled by the `--enable-auto-merge` flag.

---

## Phase 5: Labels

**Commands executed:**

```bash
gh label create "dependencies"   --repo kevin-korir/orkes-inventory --color "0075ca" --description "Dependency update" --force
gh label create "github-actions" --repo kevin-korir/orkes-inventory --color "e4e669" --description "GitHub Actions change" --force
gh label create "python"         --repo kevin-korir/orkes-inventory --color "3572A5" --description "Python code change" --force
gh label create "inventory"      --repo kevin-korir/orkes-inventory --color "d93f0b" --description "Orkes inventory change" --force
gh label create "ci"             --repo kevin-korir/orkes-inventory --color "006b75" --description "CI/CD change" --force
```

**Labels created (confirmed via `gh label list`):**

| Label | Colour | Purpose |
| ----- | ------ | ------- |
| `dependencies` | `#0075ca` | Dependabot PRs (both ecosystems) |
| `github-actions` | `#e4e669` | Actions workflow changes |
| `python` | `#3572A5` | Python dependency updates |
| `inventory` | `#d93f0b` | Orkes inventory changes |
| `ci` | `#006b75` | CI/CD infrastructure changes |

---

## Phase 6: GitHub Environments

> **Plan limitation:** Environment protection rules (wait timer, required reviewers, deployment branch policy) require **GitHub Team or Enterprise** plan. They are not available on the free personal plan. Both environments were created without protection rules.

**Commands executed:**

```bash
gh api repos/kevin-korir/orkes-inventory/environments/dev --method PUT
gh api repos/kevin-korir/orkes-inventory/environments/prod --method PUT
```

**Result (confirmed via `gh api repos/kevin-korir/orkes-inventory/environments`):**

- `dev` environment created (id: 14121026224)
- `prod` environment created (id: 14121053791)

Both have `protection_rules: []` and `deployment_branch_policy: null`.

**Manual steps when upgraded to GitHub Team:**
1. Go to https://github.com/kevin-korir/orkes-inventory/settings/environments
2. Click `prod` > configure:
   - Wait timer: 10 minutes
   - Deployment branch policy: Protected branches only
   - Required reviewers: add `kevin-korir` or collaborators

---

## Phase 7: Branch Protection

> **Plan limitation:** Both the modern Rulesets API and the legacy branch protection API return HTTP 403 for private repositories on the free personal GitHub plan. An upgrade to **GitHub Pro** (or making the repository public) is required to apply branch protection programmatically.

**Attempted commands (both failed with HTTP 403):**

```bash
# Attempt 1: Rulesets API (modern)
gh api repos/kevin-korir/orkes-inventory/rulesets --method POST --input - <<'EOF'
{ ... }
EOF
# Error: "Upgrade to GitHub Pro or make this repository public to enable this feature."

# Attempt 2: Legacy branch protection API
gh api repos/kevin-korir/orkes-inventory/branches/main/protection --method PUT --input - <<'EOF'
{ ... }
EOF
# Error: "Upgrade to GitHub Pro or make this repository public to enable this feature."
```

**Manual setup required** — go to https://github.com/kevin-korir/orkes-inventory/settings/branches and add a branch protection rule for `main` with:

| Rule | Setting |
| ---- | ------- |
| Require a pull request before merging | Enabled |
| Required approving reviews | 1 |
| Dismiss stale pull request approvals | Enabled |
| Require review from Code Owners | Enabled |
| Require approval of the most recent reviewable push | Enabled |
| Require status checks to pass | Enabled (strict) |
| Required status checks | `Lint & Format check`, `Inventory validation`, `Validate JSON files`, `Unit tests`, `Scan` |
| Require linear history | Enabled |
| Allow force pushes | Disabled |
| Allow deletions | Disabled |

**Required status check contexts (must match job `name:` fields exactly):**

| Check context | Workflow file | Job `name:` field |
| ------------- | ------------- | ----------------- |
| `Lint & Format check` | `python-validation.yml` | `validate-python` |
| `Inventory validation` | `inventory-validation.yml` | `validate` |
| `Validate JSON files` | `json-validation.yml` | `validate-json` |
| `Unit tests` | `unit-tests.yml` | `test` |
| `Scan` | `ci-sonar.yaml` | `run-scan` |

> The `context` value must match the job's `name:` field in the workflow YAML, not the workflow name or job ID.

**Alternative: use a Ruleset if you upgrade to GitHub Pro**

```bash
gh api repos/kevin-korir/orkes-inventory/rulesets \
  --method POST \
  --input - <<'EOF'
{
  "name": "protect-main",
  "target": "branch",
  "enforcement": "active",
  "conditions": {
    "ref_name": {
      "include": ["refs/heads/main"],
      "exclude": []
    }
  },
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "required_linear_history"},
    {
      "type": "pull_request",
      "parameters": {
        "required_approving_review_count": 1,
        "dismiss_stale_reviews_on_push": true,
        "require_code_owner_review": true,
        "require_last_push_approval": true,
        "required_review_thread_resolution": false
      }
    },
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": true,
        "required_status_checks": [
          {"context": "Lint & Format check"},
          {"context": "Inventory validation"},
          {"context": "Validate JSON files"},
          {"context": "Unit tests"},
          {"context": "Scan"}
        ]
      }
    }
  ]
}
EOF
```

---

## Manual Steps Remaining

The following items cannot be automated and must be completed via the GitHub UI or by running `gh secret set` with the actual credential values.

### Branch Protection (requires GitHub UI — free plan limitation)

- [ ] Go to https://github.com/kevin-korir/orkes-inventory/settings/branches
- [ ] Add branch protection rule for `main` with the settings listed in Phase 7 above

### Secrets

**Repository-level secret** (Settings > Secrets and variables > Actions):
- [ ] `SONAR_TOKEN` — SonarCloud authentication token (from https://sonarcloud.io/account/security)

**`dev` environment secrets** (Settings > Environments > dev > Environment secrets):
- [ ] `CONDUCTOR_SERVER_URL` — Orkes Conductor API URL for dev (e.g. `https://orkes-dev.example.com/api`)
- [ ] `CONDUCTOR_AUTH_KEY` — Orkes application key for dev
- [ ] `CONDUCTOR_AUTH_SECRET` — Orkes application secret for dev

**`prod` environment secrets** (Settings > Environments > prod > Environment secrets):
- [ ] `CONDUCTOR_SERVER_URL` — Orkes Conductor API URL for prod
- [ ] `CONDUCTOR_AUTH_KEY` — Orkes application key for prod
- [ ] `CONDUCTOR_AUTH_SECRET` — Orkes application secret for prod

**CLI commands (once you have the values):**

```bash
gh secret set SONAR_TOKEN --repo kevin-korir/orkes-inventory

gh secret set CONDUCTOR_SERVER_URL --repo kevin-korir/orkes-inventory --env dev
gh secret set CONDUCTOR_AUTH_KEY   --repo kevin-korir/orkes-inventory --env dev
gh secret set CONDUCTOR_AUTH_SECRET --repo kevin-korir/orkes-inventory --env dev

gh secret set CONDUCTOR_SERVER_URL --repo kevin-korir/orkes-inventory --env prod
gh secret set CONDUCTOR_AUTH_KEY   --repo kevin-korir/orkes-inventory --env prod
gh secret set CONDUCTOR_AUTH_SECRET --repo kevin-korir/orkes-inventory --env prod
```

### Environment Protection for `prod` (requires GitHub Team — upgrade required)

- [ ] Go to https://github.com/kevin-korir/orkes-inventory/settings/environments
- [ ] Click `prod` > set wait timer to 10 minutes
- [ ] Set deployment branch policy to "Protected branches only"
- [ ] Add required reviewers (`kevin-korir` or collaborators)

### SonarCloud Connection

- [ ] Go to https://sonarcloud.io and log in with your GitHub account
- [ ] Link the `kevin-korir/orkes-inventory` repository to the SonarCloud project
- [ ] Confirm the project key is `orkes` and the org is `cloudfactory` (as referenced in `sonar-project.properties` and README badges)
- [ ] If the project key or org needs changing, update `sonar-project.properties` accordingly

> The `Scan` status check will fail on every PR until `SONAR_TOKEN` is set and SonarCloud is linked.

---

## Current Repository State

| Item | Status |
| ---- | ------ |
| Repository | `https://github.com/kevin-korir/orkes-inventory` (private) |
| Default branch | `main` |
| Merge strategy | Squash only (merge commits and rebase disabled) |
| Branch auto-delete | Enabled |
| Auto-merge | Enabled |
| Environments | `dev` and `prod` created (no protection rules — free plan) |
| Branch protection | **Pending** — requires GitHub UI (free plan limitation) |
| CODEOWNERS | `.github/CODEOWNERS` — `@kevin-korir` |
| PR template | `.github/PULL_REQUEST_TEMPLATE.md` |
| Dependabot | Weekly for `github-actions` and `pip` |
| Labels | 5 custom labels created |
| SonarCloud | Configured in code — requires `SONAR_TOKEN` secret and project link |

---

## Verification Checklist

Use this checklist to confirm everything is working after completing the manual steps:

- [ ] Repository visible at `https://github.com/kevin-korir/orkes-inventory`
- [ ] `main` branch shown as default
- [ ] Initial commit present with no `.env` file committed
- [ ] `orkes-env/` not present in the repository
- [ ] `CLAUDE.md` absent from the repository (gitignored)
- [ ] `docs/` folder present and tracked
- [ ] All 6 workflow files present under `.github/workflows/`
- [ ] All action `uses:` lines reference SHAs (no bare `@v4` style tags)
- [ ] `.github/dependabot.yml` present
- [ ] `.github/CODEOWNERS` present with `@kevin-korir`
- [ ] `.github/PULL_REQUEST_TEMPLATE.md` present
- [ ] Repository settings: squash-only merge, delete branch on merge, auto-merge enabled
- [ ] Environment `dev` created (Settings > Environments)
- [ ] Environment `prod` created (Settings > Environments)
- [ ] Branch protection rule applied to `main` (Settings > Branches) — manual
- [ ] Labels created: `dependencies`, `github-actions`, `python`, `inventory`, `ci`
- [ ] `SONAR_TOKEN` repo secret added — manual
- [ ] `dev` environment secrets added — manual
- [ ] `prod` environment secrets added — manual
- [ ] SonarCloud project linked to `kevin-korir/orkes-inventory` — manual
- [ ] Open a test PR — confirm all 5 status checks run
- [ ] Trigger `inventory-registration.yml` (workflow_dispatch) against `dev` — confirm it succeeds
