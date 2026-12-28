# Containerized Application Monitoring & Incident Management Platform — Cloud Architecture

This repository houses a containerized monitoring and incident management platform deployed on **AWS ECS (Fargate)** behind an **Application Load Balancer (ALB)**, backed by a private **Amazon RDS PostgreSQL** database, automated with a **GitHub Actions** CI/CD pipeline (using **OIDC**, **Trivy**, and **Amazon ECR**), and monitored via **Amazon CloudWatch** and **Amazon SNS**.

---

## 1. End-to-End Architecture Diagram

```mermaid
flowchart LR
    Dev["Push to main"] --> GHA["GitHub Actions (CI + CD)"]
    GHA -->|"1. Lint, Test, Build, Trivy Scan"| ECR["Amazon ECR (monitoring-app)"]
    GHA -->|"2. OIDC Auth + Rolling Update"| ECS

    Internet["Client / Browser"] -->|"HTTP :80"| ALB["Application Load Balancer (monitoring-alb)"]
    ALB -->|"Target Group: monitoring-api-tg (:8000 /health)"| API

    subgraph VPC["AWS VPC"]
        ALB
        subgraph ECS["Amazon ECS Cluster: monitoring-cluster (Fargate)"]
            API["monitoring-td-service (API)"]
            Worker["monitoring-worker-service (Background Worker)"]
        end
        RDS["Amazon RDS PostgreSQL (monitoring-db :5432, Private, SSL)"]
    end

    API -->|"PostgreSQL :5432 (SSL)"| RDS
    Worker -->|"PostgreSQL :5432 (SSL)"| RDS
    Worker -->|"Outbound HTTP Health Checks"| Targets["Monitored Services"]

    SM["AWS Secrets Manager (monitoring/database-url)"] -.->|"Injects DATABASE_URL"| API
    SM -.->|"Injects DATABASE_URL"| Worker
    IAM["IAM: ecsTaskExecutionRole"] -.->|"Pulls Image, Reads Secret, Writes Logs"| ECS

    API -->|"Logs"| CW["Amazon CloudWatch Logs & Alarms"]
    Worker -->|"Logs"| CW
    ALB -->|"HTTP / Target Metrics"| CW
    CW -->|"Alarm Triggered"| SNS["Amazon SNS (monitoring-alerts) -> Email"]
```

---

## 2. Network & Security Architecture

The runtime infrastructure is layered inside an **AWS VPC** across multiple Availability Zones using **least-privilege Security Groups**:

```text
Internet ──(:80)──► [alb-sg] ALB ──(:8000)──► [ecs-sg] ECS Tasks ──(:5432)──► [rds-sg] RDS
```

| Security Group | Attached To | Inbound Rule | Purpose |
| :--- | :--- | :--- | :--- |
| **`alb-sg`** | `monitoring-alb` | HTTP `80` from `0.0.0.0/0` | Allows public client traffic to reach only the Load Balancer |
| **`ecs-sg`** | `monitoring-td-service` & `monitoring-worker-service` | TCP `8000` from **`alb-sg`** only | Ensures containers cannot be accessed directly from the internet, bypassing the ALB |
| **`rds-sg`** | `monitoring-db` | PostgreSQL `5432` from **`ecs-sg`** only | Isolates the database so only the API and Worker containers can connect |

- **Private Database:** `monitoring-db` has **Public access = No** and enforces encrypted connections (`?sslmode=require`).
- **Load Balancer & Target Group:** `monitoring-alb` is internet-facing across 2+ Availability Zones and forwards traffic to `monitoring-api-tg` (target type: **IP addresses**, port `8000`, health check path: `/health`).

---

## 3. Compute & Container Architecture (ECS Fargate + ECR)

- **Single Image Blueprint in Amazon ECR (`monitoring-app`):**
  One container image is built, scanned, and stored in ECR. Both ECS services run from this same image with different startup commands:
  - **`monitoring-td-service` (Task Definition: `monitoring-td`):** Runs the API server on port `8000` behind `monitoring-alb` to serve incoming HTTP traffic.
  - **`monitoring-worker-service` (Task Definition: `monitoring-worker`):** Overrides the container command (`python -m worker.worker`) to run as a background worker that periodically checks registered services and records incidents in RDS. It does not sit behind the ALB because it serves no inbound user traffic.
- **Serverless Compute:** Both services run on **AWS Fargate** (`0.25 vCPU / 0.5 GB`, `Linux/X86_64`), eliminating EC2 server management.

---

## 4. Database, Secrets & IAM Architecture

- **Amazon RDS (`monitoring-db`):** Managed PostgreSQL database (`monitoring`) storing monitored service definitions and incident history.
- **AWS Secrets Manager (`monitoring/database-url`):** Stores the full `DATABASE_URL` connection string (`postgresql+psycopg://...sslmode=require`). ECS injects this at container startup via `ValueFrom` so credentials are never stored in code or task definition plain text.
- **IAM Roles:**
  - **`ecsTaskExecutionRole`:** Grants ECS permission to pull images from ECR, write logs to CloudWatch (`AmazonECSTaskExecutionRolePolicy`), and read `monitoring/database-url` (`AllowMonitoringSecretRead`).
  - **GitHub OIDC Role (`AWS_ROLE_ARN`):** Uses OpenID Connect (short-lived tokens instead of static AWS keys) with `AllowGitHubECSDeploy` permissions to push to ECR and roll out updates to ECS.

---

## 5. CI/CD Pipeline Architecture (GitHub Actions)

1. **Continuous Integration ([.github/workflows/ci.yml](.github/workflows/ci.yml)):**
   - Runs on every push and pull request to `main` and `develop`.
   - Executes linting (`ruff`), automated tests (`pytest`), builds the Docker image, and runs **Trivy** (`aquasecurity/trivy-action@v0.36.0`) to block any fixable `HIGH` or `CRITICAL` vulnerabilities (`exit-code: "1"`, `ignore-unfixed: true`).
2. **Continuous Deployment ([.github/workflows/deploy.yml](.github/workflows/deploy.yml)):**
   - Runs on every push to `main`.
   - Re-runs tests, authenticates to AWS via **OIDC**, builds and scans the production image with Trivy, and pushes it to **Amazon ECR** tagged with `${{ github.sha }}`.
   - Automatically downloads the active `monitoring-td` and `monitoring-worker` task definitions from ECS, injects the new ECR image URI, registers new task definition revisions, and performs a **zero-downtime rolling deployment** on both `monitoring-td-service` and `monitoring-worker-service` (`wait-for-service-stability: true`).

### GitHub Configuration
- **Secrets:** `AWS_ROLE_ARN` (IAM role ARN for OIDC)
- **Variables:** `AWS_REGION` (e.g., `ap-southeast-2`), `ECR_REPOSITORY` (`monitoring-app`)

---

## 6. Observability & Alerting Architecture

- **Centralized Logging (CloudWatch Logs):**
  - `/ecs/monitoring-api` — API startup, HTTP requests, and database readiness logs.
  - `/ecs/monitoring-worker` — Periodic health check cycles and incident state transitions.
- **Monitoring & Email Alerts (CloudWatch Alarms + SNS):**
  - CloudWatch Alarms evaluate ALB/target metrics (e.g., `UnHealthyHostCount`, `HTTPCode_Target_5XX_Count`) and publish state changes to the **Amazon SNS** topic **`monitoring-alerts`**, which delivers email notifications to subscribed operators.

---

## 7. Summary of What Was Implemented

- Containerized the API and background worker into a single non-root `python:3.12-slim` image.
- Hardened dependencies and enforced `CRITICAL`/`HIGH` CVE gating in CI/CD via Trivy.
- Configured passwordless GitHub-to-AWS authentication using OIDC and automated ECR image publishing.
- Provisioned the AWS runtime stack: VPC Security Groups (`alb-sg`, `ecs-sg`, `rds-sg`), private Amazon RDS PostgreSQL, Secrets Manager secret, IAM roles, ALB + Target Group, and two ECS Fargate services.
- Enabled automated zero-downtime ECS rolling deployments from GitHub Actions on every push to `main`.
- Configured CloudWatch Log Groups, CloudWatch Alarms, and SNS email alerting.

---

## 8. Deployment Screenshots

### ECS Cluster & Running Services (`monitoring-cluster`)
![ECS Clusters and Services](Screenshots/ECS%20clusters%20and%20services.png)

### Live API via Application Load Balancer (`monitoring-alb`)
![ALB FastAPI Page](Screenshots/ALB%20Fast%20api%20page.png)

### GitHub OIDC Role & IAM Permissions
![GitHub OIDC Permissions in IAM](Screenshots/Github%20%20OIDC%20permissions%20in%20IAM.png)

### CloudWatch Alarms
![CloudWatch Alarms](Screenshots/CloudWatch%20alarms.png)
