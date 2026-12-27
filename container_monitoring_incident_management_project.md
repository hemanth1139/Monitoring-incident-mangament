# Containerized Application Monitoring & Incident Management Platform

## 1. Project overview

**Project type:** DevOps / SRE / Cloud-native application\
**Primary goal:** Build and operate a containerized platform that
monitors application health, collects metrics, detects service failures,
records incidents, and supports operational troubleshooting.

This project is intended to be developed incrementally. It starts as a
locally running multi-container application and later evolves into an
AWS-hosted deployment with automated CI/CD, observability,
infrastructure as code, and reliability features.

### Problem statement

Applications can fail, become slow, or behave unexpectedly without an
operator noticing immediately. Logs, metrics, health checks, and alerts
are often spread across different systems. This project brings these
operational signals into one small platform.

The platform will periodically check configured services, collect their
health and performance information, identify threshold violations, store
incidents, and expose metrics and dashboards for investigation.

### Main outcomes

By completing the project, you should be able to demonstrate:

-   Building and running Docker images.
-   Designing multi-container applications with Docker Compose.
-   Container networking, volumes, environment variables, health checks,
    and persistent storage.
-   Building APIs and background workers.
-   Implementing metrics, logs, dashboards, and alerting.
-   Creating CI/CD pipelines with GitHub Actions.
-   Publishing images to Amazon Elastic Container Registry (ECR).
-   Deploying containers on Amazon ECS with Fargate.
-   Using AWS networking, IAM, RDS, CloudWatch, and SNS.
-   Provisioning infrastructure with Terraform.
-   Testing failure scenarios and improving application reliability.

------------------------------------------------------------------------

## 2. Functional scope

The platform will contain two main application components:

### 2.1 Monitoring API

A Python FastAPI service that provides endpoints for:

  -----------------------------------------------------------------------
  Endpoint                            Purpose
  ----------------------------------- -----------------------------------
  `GET /`                             Return application information.

  `GET /health`                       Report whether the API can serve
                                      requests.

  `GET /ready`                        Report whether required
                                      dependencies are ready.

  `GET /services`                     List services configured for
                                      monitoring and their latest status.

  `POST /services`                    Register a service to monitor.

  `GET /incidents`                    List recorded incidents.

  `GET /metrics`                      Expose Prometheus-compatible
                                      metrics.
  -----------------------------------------------------------------------

The exact endpoints and request formats can be refined during
implementation.

### 2.2 Background monitoring worker

A separate Python process that:

1.  Reads the list of services to monitor.
2.  Checks each service's health endpoint on a configured interval.
3.  Measures response time and records the result.
4.  Detects failures and threshold violations.
5.  Creates or updates incidents.
6.  Avoids creating a new incident on every polling cycle for the same
    continuing failure.
7.  Records recovery when a service becomes healthy again.

The worker runs independently from the API so that monitoring continues
even when no user is interacting with the dashboard or API.

### 2.3 Incident lifecycle

A basic incident lifecycle will be:

`HEALTHY → INCIDENT OPEN → RECOVERED`

Potential incident conditions include:

-   A monitored service is unreachable.
-   A health endpoint returns an unsuccessful response.
-   Response time exceeds a configured threshold.
-   A service repeatedly fails its health checks.

Store at least the service, incident type, severity, first detected
time, latest update time, status, and recovery time.

------------------------------------------------------------------------

## 3. Proposed technology stack

  -----------------------------------------------------------------------
  Layer                   Technology              Role
  ----------------------- ----------------------- -----------------------
  Programming language    Python                  Application and worker
                                                  logic

  API framework           FastAPI                 Monitoring and incident
                                                  API

  Database                PostgreSQL              Persistent service and
                                                  incident records

  Cache / queue           Redis                   Caching and optional
                                                  background-job
                                                  coordination

  Containerization        Docker                  Package applications
                                                  and dependencies

  Local orchestration     Docker Compose          Run and connect local
                                                  containers

  Metrics collection      Prometheus              Scrape and store
                                                  application metrics

  Dashboards              Grafana                 Visualize metrics

  CI/CD                   GitHub Actions          Test, build, scan,
                                                  publish, and deploy

  Image registry          Amazon ECR              Store versioned Docker
                                                  images

  Container runtime       Amazon ECS with Fargate Run containers in AWS

  Load balancing          Application Load        Route external traffic
                          Balancer                to the API

  Managed database        Amazon RDS for          Host the production
                          PostgreSQL              database

  Logging and alarms      Amazon CloudWatch       Centralized logs,
                                                  metrics, and alarms

  Notifications           Amazon SNS              Send alert
                                                  notifications

  Secrets                 AWS Secrets Manager     Store database
                                                  credentials and secrets

  Infrastructure as Code  Terraform               Provision AWS
                                                  infrastructure

  Image security          Trivy                   Scan container images
                                                  for vulnerabilities
  -----------------------------------------------------------------------

### Keep the first version small

Do not introduce every service at the beginning. The first working
version should use:

-   FastAPI
-   Python worker
-   PostgreSQL
-   Docker
-   Docker Compose

Add Redis, Prometheus, Grafana, AWS, and Terraform in later phases.
Redis is initially optional; introduce it when there is a clear queueing
or caching requirement.

------------------------------------------------------------------------

## 4. Target architecture

The following is the intended end-state architecture. It is a target,
not a requirement to build everything at once.

``` text
                         DEVELOPER
                             |
                             v
                      GitHub Repository
                             |
                             v
                      GitHub Actions
                             |
                 +-----------+-----------+
                 |           |           |
              Tests      Docker Build  Trivy Scan
                 |           |           |
                 +-----------+-----------+
                             |
                             v
                       Amazon ECR
                             |
                             v
                    Amazon ECS Fargate
                             |
                   Application Load Balancer
                             |
                             v
                       Monitoring API
                             |
              +--------------+--------------+
              |                             |
              v                             v
       RDS PostgreSQL                 Redis (if needed)
              ^
              |
       Monitoring Worker
              |
       Checks configured services
              |
              v
        Service health results

   API / Worker metrics ---> Prometheus ---> Grafana
   API / Worker logs ------> CloudWatch Logs
   CloudWatch alarms ------> SNS notifications

              Terraform
                 |
                 v
       Provisions AWS infrastructure
```

### Component responsibilities

-   **GitHub:** Source control and collaboration.
-   **GitHub Actions:** Automates tests, image creation, scanning, and
    deployment.
-   **ECR:** Stores immutable or versioned application images.
-   **ECS Fargate:** Runs the API and worker containers without
    requiring you to manage EC2 hosts.
-   **Application Load Balancer:** Exposes the API and routes requests
    to healthy targets.
-   **RDS PostgreSQL:** Stores persistent application data.
-   **Redis:** Supports caching or queue coordination where required.
-   **Prometheus:** Collects metrics from instrumented applications.
-   **Grafana:** Displays operational dashboards.
-   **CloudWatch:** Collects AWS and application logs and evaluates
    alarms.
-   **SNS:** Delivers notifications from configured alarms.
-   **Terraform:** Creates and updates infrastructure through code.

Prometheus and Grafana can initially run as containers for local
learning. For a small AWS deployment, evaluate their hosting and storage
costs before deciding whether to run them on ECS or use managed
alternatives.

------------------------------------------------------------------------

## 5. Docker learning objectives

Docker is a central part of this project. Learn each concept by applying
it to the application.

  -----------------------------------------------------------------------
  Docker concept                      How it is used in this project
  ----------------------------------- -----------------------------------
  Image                               Package the API and worker with
                                      their dependencies.

  Container                           Run the API, worker, database, and
                                      monitoring tools.

  Dockerfile                          Define how the API and worker
                                      images are built.

  Layers and cache                    Make repeated image builds more
                                      efficient.

  Ports                               Expose the API and local monitoring
                                      interfaces.

  Networks                            Allow containers to communicate by
                                      service name.

  Volumes                             Persist PostgreSQL data and
                                      selected monitoring data.

  Bind mounts                         Support local development where
                                      useful.

  Environment variables               Configure ports, database URLs, and
                                      thresholds.

  `.dockerignore`                     Exclude unnecessary files from
                                      build context.

  Multi-stage builds                  Reduce the final production image
                                      size.

  Health checks                       Detect whether a container's
                                      application is healthy.

  Compose                             Define and run the local
                                      multi-container system.

  Logs and inspection                 Troubleshoot containers and
                                      application failures.

  Resource limits                     Control container CPU and memory
                                      consumption.
  -----------------------------------------------------------------------

### Expected local containers

The initial Compose deployment will grow towards this set:

  Container / service   Responsibility
  --------------------- ------------------------------------------------
  `api`                 FastAPI monitoring endpoints
  `worker`              Periodic service checks and incident detection
  `postgres`            Persistent application database
  `redis`               Optional cache or queue
  `prometheus`          Metrics scraping and storage
  `grafana`             Dashboards

Use separate Dockerfiles or a shared Dockerfile with different commands
for the API and worker, depending on the final code structure.

------------------------------------------------------------------------

## 6. CI/CD design with GitHub Actions

The CI/CD pipeline should make a deployment repeatable and reduce manual
steps.

### Continuous integration

Triggered on pull requests and pushes to the development branch:

1.  Check out the repository.
2.  Set up the supported Python version.
3.  Install dependencies.
4.  Run formatting or lint checks.
5.  Run automated tests.
6.  Build the Docker image.
7.  Scan the image with Trivy.
8.  Report failures so unsafe or broken changes are not promoted.

### Continuous delivery / deployment

Triggered after changes are merged into the deployment branch:

1.  Authenticate to AWS using GitHub Actions OIDC where practical.
2.  Build the production image.
3.  Tag the image with the Git commit SHA.
4.  Scan the image.
5.  Push the image to ECR.
6.  Update the ECS task definition to use the new image.
7.  Deploy the updated ECS service.
8.  Wait for the service to stabilize.
9.  Verify the application health endpoint.
10. If deployment validation fails, execute a documented rollback
    procedure.

### Pipeline principles

-   Do not store long-lived AWS access keys in GitHub repository files.
-   Prefer GitHub OIDC with a narrowly scoped AWS IAM role.
-   Store secrets in GitHub Actions secrets only when they cannot be
    obtained securely another way.
-   Do not use `latest` as the only production image identifier.
-   Use commit-based image tags for traceability.
-   Separate test and production deployment permissions.
-   Require successful tests and image scanning before deployment.
-   Document rollback behavior and test it.

------------------------------------------------------------------------

## 7. AWS architecture and services

### Core AWS services

  -----------------------------------------------------------------------
  Service                             Planned use
  ----------------------------------- -----------------------------------
  Amazon VPC                          Isolated network for the deployment

  Public subnets                      Load balancer placement, subject to
                                      the selected network design

  Private subnets                     ECS tasks and database placement

  Security Groups                     Restrict traffic between components

  Amazon ECR                          Store API and worker images

  Amazon ECS                          Manage container services and tasks

  AWS Fargate                         Provide serverless container
                                      compute

  Application Load Balancer           Route incoming API traffic

  Amazon RDS PostgreSQL               Managed relational database

  AWS IAM                             Grant least-privilege service
                                      permissions

  AWS Secrets Manager                 Store database credentials

  Amazon CloudWatch                   Collect logs, metrics, and alarms

  Amazon SNS                          Deliver notifications
  -----------------------------------------------------------------------

### Networking design

A reasonable target design is:

-   An Application Load Balancer in public subnets.
-   ECS tasks in private subnets.
-   RDS in private subnets.
-   Security group rules that allow only required traffic.
-   No public database access.
-   A deliberate outbound network design for private tasks, such as NAT
    or appropriate VPC endpoints.

NAT gateways can add significant cost. Compare the cost and operational
trade-offs of NAT gateways and VPC endpoints before provisioning them.

### AWS deployment progression

1.  Create the ECR repositories.
2.  Build and push a test image.
3.  Create the VPC and networking.
4.  Create ECS cluster, task definitions, and services.
5.  Deploy the API and worker.
6.  Configure the load balancer and health checks.
7.  Configure RDS and secrets.
8.  Send application logs to CloudWatch.
9.  Configure alarms and SNS notifications.
10. Automate deployment from GitHub Actions.

------------------------------------------------------------------------

## 8. Monitoring and observability

The project should demonstrate three related but different operational
signals.

### Metrics

Use Prometheus to collect application-level metrics such as:

-   Total API requests.
-   Request count by endpoint and status.
-   API request latency.
-   Health-check success and failure counts.
-   Number of active incidents.
-   Background worker check duration.
-   Background worker failures.

Use Grafana to build dashboards for these metrics.

### Logs

Use structured application logs. Include useful fields such as:

-   Timestamp.
-   Log level.
-   Application or service name.
-   Request or correlation ID where available.
-   Event name.
-   Error details.

For AWS deployment, send container logs to CloudWatch Logs using an
ECS-compatible logging configuration.

### Alerts

Start with a small set of useful alerts:

-   Monitored service is unavailable.
-   API error rate exceeds a defined threshold.
-   API response time exceeds a defined threshold.
-   Background worker has stopped reporting successful checks.
-   ECS service has insufficient healthy tasks.

Use CloudWatch alarms and SNS for AWS-side notifications. Prometheus
alerting can be added separately if the project needs alert rules
managed in the Prometheus ecosystem.

------------------------------------------------------------------------

## 9. Reliability and advanced features

Add these after the core application and deployment work.

  -----------------------------------------------------------------------
  Feature                 Description             Priority
  ----------------------- ----------------------- -----------------------
  Container health checks Check application       Essential
                          health rather than only 
                          process existence.      

  ECS service health      Replace unhealthy tasks Essential
                          and maintain the        
                          desired task count.     

  Failure simulation      Stop a container or     High
                          make a test endpoint    
                          fail and verify         
                          detection.              

  Deployment rollback     Restore the previous    High
                          task definition or      
                          image after failed      
                          validation.             

  Auto scaling            Scale ECS tasks based   High
                          on suitable metrics.    

  Rate limiting           Protect API endpoints   Medium
                          from excessive          
                          requests.               

  Distributed tracing     Follow requests across  Medium
                          application components  
                          using OpenTelemetry.    

  AI incident analysis    Summarize incident logs Optional advanced
                          and suggest             
                          investigation steps     
                          using Amazon Bedrock.   

  Runbook links           Attach troubleshooting  Medium
                          instructions to         
                          incident types.         
  -----------------------------------------------------------------------

### Failure simulation scenarios

Create controlled tests for:

1.  Stop the monitoring API container.
2.  Stop the background worker.
3.  Make a monitored test service return HTTP 500.
4.  Introduce artificial response latency.
5.  Make the database temporarily unavailable in a local test
    environment.
6.  Deploy an intentionally unhealthy application version in a
    non-production environment.

For each scenario, document:

-   What failure was introduced.
-   Which metric or log indicated the problem.
-   Whether an incident was created.
-   How the system recovered.
-   What an operator would investigate next.

Never run destructive failure experiments against production resources
or systems you do not own.

------------------------------------------------------------------------

## 10. Infrastructure as Code with Terraform

Once the AWS deployment works, recreate the infrastructure using
Terraform.

Suggested structure:

``` text
terraform/
├── main.tf
├── providers.tf
├── variables.tf
├── outputs.tf
├── networking.tf
├── security_groups.tf
├── ecr.tf
├── ecs.tf
├── alb.tf
├── rds.tf
├── iam.tf
├── cloudwatch.tf
└── terraform.tfvars.example
```

Potential Terraform resources include:

-   VPC and subnets.
-   Route tables and security groups.
-   ECR repositories.
-   ECS cluster, task definitions, and services.
-   Application Load Balancer and target groups.
-   RDS PostgreSQL.
-   IAM roles and policies.
-   CloudWatch log groups and alarms.
-   SNS topics and subscriptions.

Later, learn remote state, state locking where supported by the selected
backend, reusable modules, and environment separation.

Do not commit Terraform state files, credentials, or secret values to
Git.

------------------------------------------------------------------------

## 11. Development roadmap

Build in the following order. Each phase should have a working outcome
before moving forward.

### Phase 1 --- Docker fundamentals and environment

**Tasks**

-   Verify Docker Desktop and WSL integration.
-   Create the repository and initial folder structure.
-   Build a simple FastAPI application.
-   Write a Dockerfile.
-   Build and run the API container.
-   Learn port mapping, logs, inspection, and container lifecycle.
-   Add environment variables and `.dockerignore`.

**Exit criteria:** The API runs reliably in a Docker container and its
health endpoint can be accessed from the host.

### Phase 2 --- Multi-container application

**Tasks**

-   Add the monitoring worker.
-   Add PostgreSQL.
-   Configure database persistence using a named volume.
-   Add Docker Compose.
-   Configure container networking.
-   Add Redis when queueing or caching is implemented.
-   Add tests for the API and worker logic.

**Exit criteria:** API, worker, and database run together locally and
communicate over the Compose network.

### Phase 3 --- Monitoring implementation

**Tasks**

-   Implement service registration.
-   Implement periodic health checks.
-   Record response times and failures.
-   Create and recover incidents.
-   Expose Prometheus metrics.
-   Add Prometheus and Grafana.
-   Create an initial dashboard.

**Exit criteria:** A controlled service failure appears in the API,
metrics, and dashboard.

### Phase 4 --- GitHub Actions CI/CD

**Tasks**

-   Create CI workflow.
-   Run tests and code quality checks.
-   Build Docker images.
-   Scan images using Trivy.
-   Configure AWS authentication using OIDC.
-   Push images to ECR.

**Exit criteria:** A repository change triggers an automated test,
build, scan, and image publishing workflow.

### Phase 5 --- AWS deployment

**Tasks**

-   Design VPC and subnet layout.
-   Create ECR repositories.
-   Deploy API and worker to ECS Fargate.
-   Configure ALB and health checks.
-   Configure RDS and Secrets Manager.
-   Configure CloudWatch logging.
-   Add CloudWatch alarms and SNS notifications.

**Exit criteria:** The application is accessible through the load
balancer and its operational signals are available in AWS.

### Phase 6 --- Advanced DevOps and Terraform

**Tasks**

-   Automate ECS deployment from GitHub Actions.
-   Add deployment validation and rollback.
-   Configure ECS auto scaling.
-   Provision infrastructure with Terraform.
-   Test failure and recovery scenarios.
-   Document operational runbooks.
-   Add optional distributed tracing or AI incident analysis.

**Exit criteria:** The environment can be recreated through Terraform,
deployed through CI/CD, monitored, and tested using documented failure
scenarios.

------------------------------------------------------------------------

## 12. Suggested repository structure

The repository will evolve. A possible later-stage structure is:

``` text
container-monitoring-platform/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── routes/
│   ├── services/
│   ├── models/
│   └── database/
│
├── worker/
│   ├── worker.py
│   └── checks/
│
├── tests/
│   ├── test_api.py
│   ├── test_health_checks.py
│   └── test_incidents.py
│
├── monitoring/
│   ├── prometheus/
│   │   └── prometheus.yml
│   └── grafana/
│       └── dashboards/
│
├── docker/
│
├── terraform/
│
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── deploy.yml
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .dockerignore
├── .env.example
├── .gitignore
└── README.md
```

Do not create every folder at the start. Introduce files when their
corresponding phase begins.

------------------------------------------------------------------------

## 13. Testing strategy

Testing should cover both application correctness and operational
behavior.

### Application tests

-   API returns the expected status codes.
-   Invalid service registrations are rejected.
-   Healthy checks are recorded correctly.
-   Failed checks create incidents.
-   Repeated failures do not create duplicate open incidents.
-   Recovery updates the existing incident.
-   Database errors are handled appropriately.

### Container tests

-   Images build successfully.
-   Containers start with the expected configuration.
-   Services communicate using Compose service names.
-   Database data persists after container recreation.
-   Health checks report unhealthy containers correctly.

### CI/CD tests

-   A failing test prevents image publication.
-   A vulnerability scan runs before publishing.
-   Images are tagged with the commit SHA.
-   Deployment waits for ECS service stability.
-   Failed deployment validation invokes the documented rollback
    procedure.

### Operational tests

-   Simulate API failure.
-   Simulate worker failure.
-   Check alert delivery.
-   Verify logs contain enough information to investigate failures.
-   Verify recovery after the failure is removed.

------------------------------------------------------------------------

## 14. Security considerations

-   Use non-root users in application containers where practical.
-   Keep images small and use trusted base images.
-   Pin dependency versions and update them deliberately.
-   Scan images for known vulnerabilities.
-   Never bake secrets into Docker images.
-   Keep `.env` files out of Git.
-   Use Secrets Manager for production credentials.
-   Apply least-privilege IAM roles.
-   Restrict database access to application components that require it.
-   Keep RDS private.
-   Use HTTPS for public API access.
-   Avoid exposing PostgreSQL, Redis, Prometheus, or Grafana directly to
    the public internet.
-   Keep dependencies and base images patched.

------------------------------------------------------------------------

## 15. Cost and deployment considerations

The project can be developed locally for most of its lifecycle.

AWS resources that may incur ongoing costs include:

-   ECS Fargate tasks.
-   Application Load Balancer.
-   RDS PostgreSQL.
-   NAT Gateway.
-   EBS or other persistent storage, depending on the design.
-   CloudWatch log ingestion and retention.
-   Public IPv4 addresses and data transfer.
-   Managed monitoring services, if selected.

### Cost-control approach

1.  Develop and test locally with Docker Compose.
2.  Deploy to AWS only after the local version works.
3.  Use small resource allocations for learning environments.
4.  Avoid running unused ECS tasks and databases.
5.  Set CloudWatch log retention.
6.  Configure AWS Budgets and billing alerts.
7.  Destroy resources when they are no longer needed.
8.  Check current regional pricing and Free Tier eligibility before
    deployment.

A resource being stopped does not necessarily mean all associated
charges stop. Check the billing behavior of each resource before leaving
it provisioned.

------------------------------------------------------------------------

## 16. Resume description

Use this only after implementing the corresponding features.

### Containerized Application Monitoring and Incident Management Platform

-   Developed a multi-container application monitoring platform using
    Python, FastAPI, Docker, Docker Compose, PostgreSQL, and Redis to
    track service health and manage operational incidents.
-   Implemented CI/CD using GitHub Actions to automate testing, Docker
    image builds, vulnerability scanning, and deployment to AWS ECS
    Fargate through Amazon ECR.
-   Integrated Prometheus, Grafana, and AWS CloudWatch for application
    metrics, dashboards, centralized logging, and operational alerts.
-   Provisioned AWS infrastructure using Terraform and implemented
    deployment health checks, failure simulations, and recovery
    procedures.

### Skills demonstrated

Docker, Docker Compose, Python, FastAPI, PostgreSQL, Redis, GitHub
Actions, CI/CD, AWS ECR, ECS Fargate, VPC, IAM, RDS, CloudWatch, SNS,
Prometheus, Grafana, Terraform, Trivy.

Do not claim technologies or features that have not been implemented and
tested.

------------------------------------------------------------------------

## 17. Definition of project completion

The project is complete when you can demonstrate all of the following:

-   [ ] The API and worker run in separate containers.
-   [ ] PostgreSQL data persists across container restarts.
-   [ ] Docker Compose starts the local application stack.
-   [ ] The worker checks configured services automatically.
-   [ ] Failed checks create incidents and recovery closes them.
-   [ ] Prometheus collects application metrics.
-   [ ] Grafana displays useful operational dashboards.
-   [ ] GitHub Actions runs automated tests.
-   [ ] GitHub Actions builds and scans Docker images.
-   [ ] Images are published to ECR.
-   [ ] ECS Fargate runs the application.
-   [ ] The API is reachable through an ALB.
-   [ ] RDS credentials are handled securely.
-   [ ] CloudWatch receives application logs.
-   [ ] Alarms can trigger SNS notifications.
-   [ ] Terraform can provision the required infrastructure.
-   [ ] A deployment failure and rollback have been tested.
-   [ ] Failure scenarios and recovery steps are documented.

------------------------------------------------------------------------

## 18. Recommended starting point

Start with **Phase 1 only**.

Your first deliverable is a small FastAPI application running inside a
Docker container on your local Windows + WSL Ubuntu development
environment.

Do not start with AWS, Terraform, Prometheus, or Grafana. First
understand Docker images, containers, Dockerfiles, ports, logs, volumes,
networks, and Compose. Once the local application is working, build on
it phase by phase.

The goal is not simply to finish a project. It is to be able to explain
the architecture, write the configuration yourself, troubleshoot
failures, and demonstrate the deployment pipeline in a technical
interview.
