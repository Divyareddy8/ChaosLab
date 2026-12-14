# Kubernetes and LitmusChaos

## Deploy
Replace `YOUR_DOCKERHUB_NAMESPACE` in the manifests with your Docker Hub namespace, push the four images, then:
```bash
kubectl apply -f deploy/k8s/namespace.yaml
kubectl apply -f deploy/k8s/catalog.yaml -f deploy/k8s/orders.yaml -f deploy/k8s/payments.yaml
kubectl apply -f deploy/k8s/control-plane.yaml
kubectl apply -f deploy/k8s/catalog-hpa.yaml -f deploy/k8s/orders-hpa.yaml -f deploy/k8s/payments-hpa.yaml
kubectl -n chaoslab get pods,svc,hpa
```
Metrics Server is required for HPA. Port-forward dashboard if needed: `kubectl -n chaoslab port-forward svc/chaoslab-control 8080:8080`.

## Litmus
Use the matching Litmus documentation and experiment catalog for the version installed. Review `deploy/litmus/*.yaml`, install the experiment, create least-privilege namespace-scoped RBAC and apply one engine at a time:
```bash
kubectl apply -f deploy/litmus/pod-delete-chaosengine.yaml
kubectl -n chaoslab get chaosengine,chaosresult
kubectl delete -f deploy/litmus/pod-delete-chaosengine.yaml
```
A pod-delete test intentionally terminates a pod; the Deployment controller should recreate it. Use only a disposable cluster and namespace. The included files are templates, not guaranteed drop-in manifests across Litmus versions.
