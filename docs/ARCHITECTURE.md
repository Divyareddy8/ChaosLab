# Architecture

Browser dashboard → FastAPI control plane → Catalog / Payments / Orders. The control plane orchestrates a three-step order transaction, triggers reversible service-level faults, records events and calculates a health snapshot. Prometheus scrapes the control plane and service metrics; Grafana provisions a dashboard.

## Score definition
The teaching score is `success_rate × 50 + max(0, 1 - recovery_seconds/60) × 30 + (1 - error_rate) × 20`, clamped to 0–100. The current live snapshot measures health status; it is not a production SLO or a statistically rigorous resilience benchmark.

## Fault safety
Local faults are app-level, bounded to 5–300 seconds, and auto-cleared. Kubernetes Litmus experiments are separate infrastructure-level examples and require manual review and a disposable cluster.
