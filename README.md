# Orkes Conductor Inventory

Code-as-config inventory for Orkes Conductor — workflow, task, schema, webhook, and environment-variable definitions for CloudFactory.

## SonarQube Quality Status

| **Component**           | **Status**                                                                                                                                                                                                                |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Quality Gate Status** | [![Quality Gate Status](https://sonarcloud.io/api/project_badges/measure?project=orkes&metric=alert_status&token=658f5c006ce0f6997701d2354697ba3583d0f596)](https://sonarcloud.io/summary/new_code?id=orkes)              |
| **Code Coverage**       | [![Coverage](https://sonarcloud.io/api/project_badges/measure?project=orkes&metric=coverage&token=658f5c006ce0f6997701d2354697ba3583d0f596)](https://sonarcloud.io/summary/new_code?id=orkes)                             |
| **Code Smells**         | [![Code Smells](https://sonarcloud.io/api/project_badges/measure?project=orkes&metric=code_smells&token=658f5c006ce0f6997701d2354697ba3583d0f596)](https://sonarcloud.io/summary/new_code?id=orkes)                       |
| **Security Rating**     | [![Security Rating](https://sonarcloud.io/api/project_badges/measure?project=orkes&metric=security_rating&token=658f5c006ce0f6997701d2354697ba3583d0f596)](https://sonarcloud.io/summary/new_code?id=orkes)               |
| **Duplicated Lines**    | [![Duplicated Lines (%)](https://sonarcloud.io/api/project_badges/measure?project=orkes&metric=duplicated_lines_density&token=658f5c006ce0f6997701d2354697ba3583d0f596)](https://sonarcloud.io/summary/new_code?id=orkes) |
| **Bugs**                | [![Bugs](https://sonarcloud.io/api/project_badges/measure?project=orkes&metric=bugs&token=658f5c006ce0f6997701d2354697ba3583d0f596)](https://sonarcloud.io/summary/new_code?id=orkes)                                     |
| **Reliability Rating**  | [![Reliability Rating](https://sonarcloud.io/api/project_badges/measure?project=orkes&metric=reliability_rating&token=658f5c006ce0f6997701d2354697ba3583d0f596)](https://sonarcloud.io/summary/new_code?id=orkes)         |
| **Vulnerabilities**     | [![Vulnerabilities](https://sonarcloud.io/api/project_badges/measure?project=orkes&metric=vulnerabilities&token=658f5c006ce0f6997701d2354697ba3583d0f596)](https://sonarcloud.io/summary/new_code?id=orkes)               |

## Index

- [Development](#development)
- [Inventory](#inventory)
  - [Webhooks](#webhooks)
- [CI/CD](#cicd)

## Development

### Spinning up a local Orkes instance

1. Follow the [instructions](https://orkes.io/content/get-orkes-conductor#orkes-conductor--local-setup) and pull the orkes docker image locally:

```
$ export orkes_access_key=<ACCESS_KEY_PROVIDED_BY_ORKES>
$ echo $orkes_access_key | docker login --username orkesdocker --password-stdin
```

The access key to fetch the Orkes local copy from DockerHub can be found from here: https://github.com/cloudfactory/orkes-inventory/settings/variables/actions

2. Log in back to your CloudFactory docker account and run the local image:

```
$ docker volume create postgres
$ docker volume create redis
$ docker run -i -p 8090:8080 -p 3000:5000 \
    --mount source=redis,target=/redis \
    --mount source=postgres,target=/pgdata \
    --add-host=host.docker.internal:host-gateway \
    orkesio/orkes-conductor-standalone:latest
```

3. Load the inventory into your local instance:

```
$ make inventory-registration
```

4. Use the web interface for managing your workflows http://localhost:3000/.

For resetting the local Orkes instance reinitialise docker volumes by removing them and creating again.

## Inventory

The `inventory` folder contains definitions for the respective Orkes objects.

### Webhooks

The `inventory/webhooks` folder contains webhook definitions to integrate with external systems. These webhooks can be used within workflows to trigger actions or send data to other services.

Webhooks need a UUID as id. That UUID is also used to form the webhook URL:

```
https://<your-orkes-domain>/webhook/<webhook-uuid>
```

For example, the webhook defined in `inventory/webhooks/sample_webhook.py` has the id `123e4567-e89b-12d3-a456-426614174000`, so the webhook URL will be:

```
https://<your-orkes-domain>/webhook/123e4567-e89b-12d3-a456-426614174000
```

> The advantage of pre-defining the UUID is that in case of disaster recovery or moving between Orkes instances, the webhook URLs remain the same (as long as the host is not changed).

## CI/CD

GitHub Actions workflows in `.github/workflows/`:

| Workflow | Trigger | Purpose |
| -------- | ------- | ------- |
| `python-validation.yml` | Push/PR on `*.py` changes | Lint and format check via ruff |
| `inventory-validation.yml` | Push/PR on `inventory/**`, `helpers/**` | Validate workflow tag compliance and detect unused schemas |
| `json-validation.yml` | Push/PR on `inventory/**/*.json` | Validate JSON syntax |
| `unit-tests.yml` | Push/PR on `helpers/**`, `inventory/**` | Run unit tests for helper utilities |
| `ci-sonar.yaml` | Push to `main`, all PRs | SonarCloud code quality scan |
| `inventory-registration.yml` | Manual (`workflow_dispatch`) | Deploy inventory to `dev` or `prod` Orkes instance |

### Required Secrets

Each environment (`dev`, `prod`) needs these secrets configured in GitHub Settings > Environments:

- `CONDUCTOR_SERVER_URL` — Orkes API endpoint (e.g. `https://orkes.example.com/api`)
- `CONDUCTOR_AUTH_KEY` — Orkes application key
- `CONDUCTOR_AUTH_SECRET` — Orkes application secret

Repository-level secret (Settings > Secrets and variables > Actions):

- `SONAR_TOKEN` — SonarCloud authentication token
