# 8–10 minute evaluation demonstration
1. Explain the control plane and Catalog/Orders/Payments microservices.
2. Show all three services healthy and place a baseline order.
3. Inject a 30-second HTTP 503 fault into Payments.
4. Place an order; show the failed transaction and error event.
5. Wait for automatic expiry or click Clear all faults; place an order successfully.
6. Show resilience snapshot, experiment history and Prometheus metrics.
7. Show Jenkins stages: checkout, tests, Docker build, Docker Hub push and Kubernetes rollout.
8. Show Kubernetes probes/HPA and Litmus templates; explain safe namespace-scoped chaos.
Expected: baseline and recovered order succeed; order during payment fault fails; the fault auto-clears after configured duration.
