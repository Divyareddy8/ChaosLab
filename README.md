# ChaosLab — Intelligent Chaos Engineering & Self-Healing Platform

A Software Production Engineering project that demonstrates **chaos engineering, fault injection, service recovery, and resilience monitoring** through a distributed microservices architecture.

ChaosLab combines three microservices with a FastAPI control plane, a monitoring dashboard, automated testing, and CI/CD workflows.

## Features

- **Microservices architecture:** Catalog, Orders, and Payments services.
- **Chaos engineering:** Inject controlled latency and HTTP errors into services.
- **Fault management:** Clear injected faults or allow them to expire automatically.
- **Resilience tracking:** Record experiment events and generate resilience reports.
- **Monitoring:** Prometheus metrics and Grafana dashboards.
- **CI/CD:** Jenkins pipeline for testing, Docker image builds, publishing, and Kubernetes deployment.
- **Containerization:** Docker and Docker Compose.
- **Orchestration:** Kubernetes Deployments, Services, health probes, and Horizontal Pod Autoscaling.
- **Automation:** Ansible deployment playbooks.
- **Advanced experiments:** LitmusChaos experiment templates.
- **Centralized logging:** Optional ELK stack integration.

## Architecture

```text
                  ┌──────────────────────┐
                  │   Frontend Dashboard │
                  └──────────┬───────────┘
                             │
                  ┌──────────▼───────────┐
                  │   FastAPI Control    │
                  │        Plane         │
                  └──────────┬───────────┘
                             │
             ┌───────────────┼────────────────┐
             │               │                │
       ┌─────▼─────┐   ┌─────▼─────┐   ┌──────▼────┐
       │  Catalog  │   │   Orders  │   │ Payments  │
       │  Service  │   │  Service  │   │  Service  │
       └───────────┘   └───────────┘   └───────────┘

       Monitoring: Prometheus + Grafana
       CI/CD: Jenkins
       Deployment: Docker + Kubernetes + Ansible
       Logging: ELK Stack (Optional)
```

## Prerequisites

- Docker Desktop or Docker Engine
- Docker Compose v2
- Git

For Kubernetes deployment, you will also need:
- Kubernetes cluster (Minikube is suitable for local development)
- `kubectl`
- Metrics Server for HPA

## Run Locally with Docker Compose

**1. Clone the repository**

```bash
git clone https://github.com/Divyareddy8/ChaosLab.git
cd ChaosLab
```

**2. Configure environment variables**

```bash
cp .env.example .env
```

Review `.env` and configure the required values.

**3. Start the application**

```bash
docker compose up --build -d
```

**4. Access the services**

| Component | URL |
|---|---|
| Dashboard | http://localhost:8080 |
| API Documentation | http://localhost:8080/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |

Grafana's example default credentials are `admin/admin`. Change them before sharing or exposing the deployment.

## Run a Chaos Experiment

Follow this workflow to demonstrate service resilience.

1. Place a baseline order.
2. Inject a fault into the Payments service.
3. Place another order and observe the failure.
4. Clear the fault or wait for automatic expiry.
5. Place an order again and inspect the recovery events and resilience report.

**Place an order**

```bash
curl -X POST http://localhost:8080/api/orders \
  -H "Content-Type: application/json" \
  -d '{"product_id":"SKU-1","quantity":1}'
```

**Inject an HTTP error into Payments**

```bash
curl -X POST http://localhost:8080/api/chaos/experiments \
  -H "Content-Type: application/json" \
  -d '{"service":"payments","fault":"http_error","duration_seconds":30,"intensity":1000}'
```

**Clear active faults**

```bash
curl -X POST http://localhost:8080/api/chaos/clear
```

**View the latest resilience report**

```bash
curl http://localhost:8080/api/reports/latest
```

## Run Tests

Create and activate a Python virtual environment.

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies and execute the tests:

```bash
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pytest -q
```

## Project Structure

```text
ChaosLab/
├── backend/              # FastAPI control plane and experiment management
├── services/
│   ├── catalog/          # Catalog microservice
│   ├── orders/           # Orders microservice
│   └── payments/         # Payments microservice
├── frontend/             # Web dashboard
├── observability/        # Prometheus and Grafana configuration
├── deploy/
│   ├── k8s/              # Kubernetes manifests
│   └── litmus/           # LitmusChaos experiment templates
├── ansible/              # Ansible deployment playbooks
├── jenkins/
│   └── Jenkinsfile       # CI/CD pipeline
├── docs/                 # Setup and deployment documentation
├── tests/                # Automated tests
├── docker-compose.yml
├── requirements-dev.txt
└── .env.example
```

## Monitoring

ChaosLab exposes application metrics for Prometheus to scrape.

- **Prometheus:** http://localhost:9090
- **Grafana:** http://localhost:3000

Use Prometheus to inspect service availability and application metrics. Grafana can be used to visualize monitoring data.

## Optional: ELK Stack Logging

The ELK stack provides centralized log collection and visualization. It is optional and requires additional system resources.

1. Configure the Logstash endpoint in `.env`:

```env
LOGSTASH_URL=http://logstash:8088
```

2. Start the ELK services:

```bash
docker compose --profile elk up --build -d
```

3. Open Kibana:

http://localhost:5601

Create a data view named `chaoslab-*` using `@timestamp` as the time field.

**Note:** Allocate at least 4 GB of RAM to Docker for the ELK stack.

## Kubernetes Deployment

Kubernetes manifests are available in:

```text
deploy/k8s/
```

Before deploying:

1. Configure the Docker Hub image namespace in the manifests.
2. Ensure the required container images are available.
3. Configure your Kubernetes context.
4. Install Metrics Server if you want to use HPA.

See [`docs/KUBERNETES_LITMUS.md`](docs/KUBERNETES_LITMUS.md) for Kubernetes and LitmusChaos instructions.

**Safety:** LitmusChaos experiment templates may need adjustments for the installed Litmus release. Test destructive experiments only in a disposable cluster with namespace-scoped permissions. Never run them against production systems.

## Jenkins CI/CD

The Jenkins pipeline is defined in:

```text
jenkins/Jenkinsfile
```

The pipeline is designed to:

1. Check out the source code.
2. Install dependencies and run tests.
3. Build Docker images for the control plane and microservices.
4. Push images to Docker Hub.
5. Deploy updated images to Kubernetes on the `main` branch.

### Required Jenkins Credentials

| Credential ID | Type | Purpose |
|---|---|---|
| `dockerhub-credentials` | Username with password | Docker Hub authentication |
| `dockerhub-namespace` | Secret text | Docker Hub username/namespace |
| `kubeconfig-chaoslab` | Secret file | Kubernetes deployment access |

Configure a GitHub webhook pointing to:

```text
http://<jenkins-host>/github-webhook/
```

See [`docs/JENKINS_SETUP.md`](docs/JENKINS_SETUP.md) for setup instructions.

**Important:** Never commit credentials, access tokens, or private configuration files to Git.

## Technologies Used

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Microservices | Python, REST APIs |
| Database | SQLite |
| Containers | Docker, Docker Compose |
| Orchestration | Kubernetes, Minikube |
| CI/CD | Jenkins, GitHub |
| Monitoring | Prometheus, Grafana |
| Automation | Ansible |
| Chaos Engineering | LitmusChaos |
| Logging | Elasticsearch, Logstash, Kibana |

## Project Goal

ChaosLab demonstrates how distributed applications behave under controlled failure conditions and how monitoring, automation, orchestration, and recovery mechanisms can improve system resilience.

It is intended for learning and experimentation in Software Production Engineering.

---

**Author:** [Divya Reddy](https://github.com/Divyareddy8)  
**Repository:** [ChaosLab on GitHub](https://github.com/Divyareddy8/ChaosLab)
