# Selera Corner – Python IaC & CI/CD Pipeline

## Project Overview

This individual DevOps project builds on the Selera Corner Flask restaurant menu application and its Python Infrastructure as Code (IaC) setup script.

The project implements an automated Continuous Integration and Continuous Delivery (CI/CD) pipeline using GitHub Actions.

The pipeline automatically runs application tests whenever code is pushed to the `main` branch. Deployment is permitted only when the automated tests pass.

## Project Objectives

- Automate application testing using Pytest.
- Implement push-triggered CI/CD using GitHub Actions.
- Execute the Python IaC setup script as the deployment stage.
- Prevent deployment when automated tests fail.
- Verify application availability through its health endpoint.
- Demonstrate repeatable and idempotent deployment.
- Maintain deployment logs as workflow artifacts.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application and automation |
| Flask | Web application |
| Pytest | Automated testing |
| GitHub Actions | CI/CD automation |
| YAML | Pipeline configuration |
| Python IaC | Environment provisioning and application startup |
| GitHub | Version control |

## CI/CD Workflow

Workflow configuration:

`.github/workflows/ci-cd.yml`

The pipeline contains two sequential jobs:

### 1. Application Testing

- Checks out the repository.
- Sets up Python 3.12.
- Installs application and development dependencies.
- Executes automated tests using Pytest.

### 2. IaC Deployment

Runs only after the testing job succeeds.

- Executes `scripts/setup.py`.
- Starts the Flask application.
- Checks the `/health` endpoint.
- Executes the setup script again to verify idempotency.
- Stops the application.
- Uploads available deployment logs as a GitHub Actions artifact.

## Deployment Protection

The deployment job uses the GitHub Actions dependency:

`needs: test`

This ensures that deployment is skipped when the application testing job fails.

## Application Verification

The application health endpoint is:

`http://127.0.0.1:5000/health`

Expected response:

```json
{"status":"ok"}
```

## Repository Structure

```text
python-iac-cicd-pipeline/
│
├── .github/
│   └── workflows/
│       └── ci-cd.yml
│
├── config/
├── scripts/
│   └── setup.py
├── static/
├── templates/
├── tests/
│
├── app.py
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
├── .gitignore
└── README.md
```

## Verification Scenarios

The pipeline is verified using three scenarios:

1. **Successful execution:** Automated tests pass and the IaC deployment executes.
2. **Failure handling:** An intentional test failure causes the testing job to fail and deployment to be skipped.
3. **Recovery:** The temporary failing test is removed, the pipeline passes again, and deployment executes successfully.

## Execution Environment

The GitHub Actions workflow uses a Windows-hosted runner with Python 3.12.

No paid cloud infrastructure is required for the CI/CD demonstration.

## Project Repository

GitHub: https://github.com/Bagavan12/python-iac-cicd-pipeline

Workflow: `.github/workflows/ci-cd.yml`
