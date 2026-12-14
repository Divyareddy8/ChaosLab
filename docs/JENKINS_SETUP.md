# Jenkins CI/CD
1. Install Jenkins on an agent with Docker CLI and Python 3 available; install kubectl if deploying to Kubernetes.
2. Create a Pipeline job using `jenkins/Jenkinsfile` as the script path.
3. Add credentials: `dockerhub-credentials` (username + Docker Hub access token), `dockerhub-namespace` (Secret text with your namespace), and optionally `kubeconfig-chaoslab` (Secret file).
4. Add GitHub webhook URL `https://YOUR_JENKINS_HOST/github-webhook/`; enable GitHub hook trigger in the Pipeline job.
5. Confirm the Jenkins agent can build and push Docker images. Push to `main` after the K8s namespace/deployments exist.
6. Do not commit credentials or kubeconfig. Run the build/test/push stages first; enable deployment only for your disposable cluster.
