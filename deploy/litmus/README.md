# LitmusChaos extension

The local Compose demo uses bounded, reversible application-level faults. These manifests demonstrate the separate Kubernetes infrastructure-level path.

1. Install Litmus in a disposable Kubernetes cluster using the official docs for your chosen release.
2. Install/register `pod-delete` and `pod-network-latency` experiments in namespace `chaoslab`.
3. Create a dedicated service account and narrowly scoped RBAC. Do not use cluster-admin.
4. Confirm the experiment image, runner configuration and environment variable names against that Litmus release.
5. Run one experiment at a time, inspect ChaosResult, then delete the ChaosEngine.

Litmus APIs and experiment configuration are release-dependent. The sample ChaosEngine manifests are templates marked for review; validate them before applying. Never run destructive experiments against production.
