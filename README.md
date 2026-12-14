# ChaosLab — Intelligent Chaos Engineering & Self-Healing Platform

A course-ready Software Production Engineering project: three microservices, a FastAPI control plane, controlled failure injection, recovery tracking, resilience scoring, Prometheus/Grafana, Jenkins CI/CD, Ansible, Kubernetes HPA and LitmusChaos experiment templates.

## Run locally
Prerequisite: Docker Desktop / Docker Engine + Compose v2.
```bash
cp .env.example .env
docker compose up --build -d
```
Open Dashboard http://localhost:8080 · API docs http://localhost:8080/docs · Prometheus http://localhost:9090 · Grafana http://localhost:3000 (admin/admin; change before sharing).

Demo: place a baseline order → inject `payments` latency or HTTP 503 → place an order and observe failure → clear faults (or wait for auto-expiry) → place order again → inspect report/events.

```bash
curl -X POST localhost:8080/api/orders -H 'Content-Type: application/json' -d '{"product_id":"SKU-1","quantity":1}'
curl -X POST localhost:8080/api/chaos/experiments -H 'Content-Type: application/json' -d '{"service":"payments","fault":"http_error","duration_seconds":30,"intensity":1000}'
curl -X POST localhost:8080/api/chaos/clear
curl localhost:8080/api/reports/latest
```

## Run tests
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
```

## Components
- `backend/`: control plane, experiment manager, SQLite event history and resilience report.
- `services/`: catalog, orders and payments microservices.
- `frontend/`: responsive dashboard.
- `observability/`: Prometheus scrape config and Grafana provisioning.
- `jenkins/Jenkinsfile`: test, build, Docker Hub push and optional K8s rollout.
- `deploy/k8s/`: Deployments, Services, probes and HPA.
- `deploy/litmus/`: LitmusChaos pod-delete and network-latency templates.
- `ansible/`: Compose deployment playbook.

## ELK logging (optional, resource intensive)\nSet `LOGSTASH_URL=http://logstash:8088` in `.env`, then run `docker compose --profile elk up --build -d`. Open Kibana at http://localhost:5601 and create a data view `chaoslab-*` using `@timestamp`. Allocate at least 4 GB RAM to Docker.\n\n## Kubernetes/Litmus
See `docs/KUBERNETES_LITMUS.md`. Replace the Docker Hub namespace in manifests. Install Metrics Server for HPA. Litmus ChaosEngine schemas and experiment runner images vary by Litmus release: review the templates against the exact version installed. Use a disposable cluster and namespace-scoped RBAC only. Never run destructive experiments against production.

## Jenkins
See `docs/JENKINS_SETUP.md`. Create Jenkins credentials `dockerhub-credentials` (username/password token), `dockerhub-namespace` (secret text), and optionally `kubeconfig-chaoslab` (secret file). Configure a GitHub webhook to `/github-webhook/`. Do not commit credentials.
