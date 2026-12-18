---
title: "How to Setup Kube State Metrics on Kubernetes"
description: "Set up kube-state-metrics on Kubernetes to expose object-state metrics: deploy with manifests or Helm, then add a Prometheus scrape job for pods and nodes."
keywords:
  - kube-state-metrics
  - kubernetes
  - prometheus
  - monitoring
  - metrics
  - kubernetes metrics
  - prometheus kubernetes
  - grafana
author: Eutychus Towett
type: post
date: 2023-03-31T06:46:46+00:00
lastmod: 2026-01-31T18:34:45+00:00
url: /how-to-setup-kube-state-metrics-on-kubernetes/
categories:
  - Containers
  - Kubernetes
  - Monitoring
tags:
  - grafana
  - kubernetes
  - prometheus
  - kube-state-metrics
---

[kube-state-metrics](https://github.com/kubernetes/kube-state-metrics) is a service that watches the Kubernetes API and exposes **metrics about the state of objects** in your cluster (e.g. pod status, node capacity, deployment replicas, resource requests and limits). It does not report resource **usage** (CPU/memory usage); that is provided by the [Kubernetes metrics server](https://github.com/kubernetes-sigs/metrics-server) and is used for scaling (e.g. HPA). kube-state-metrics focuses on **object state** (e.g. desired vs. available replicas, pod phase, node conditions), which is useful for alerting and dashboards in Prometheus and Grafana.

In this guide you will:

- Understand what kube-state-metrics provides and how it fits with Prometheus
- Install kube-state-metrics using **manifests** (ServiceAccount, ClusterRole, ClusterRoleBinding, Deployment, Service) or **Helm**
- Optionally tune resources and limit exposed metrics
- Add a Prometheus scrape job so Prometheus can collect the metrics

**Prerequisites:** A Kubernetes cluster (1.20+) with `kubectl` configured. For Prometheus integration, Prometheus must be installed (e.g. [How to Setup Prometheus Monitoring on Kubernetes](/how-to-setup-prometheus-monitoring-on-kubernetes-cluster/)).

## What kube-state-metrics Provides

kube-state-metrics exposes metrics on an HTTP endpoint in **Prometheus exposition format**. Prometheus scrapes this endpoint and stores the metrics; you can then query them with PromQL and visualize them in Grafana.

**Examples of metrics (see [official docs](https://github.com/kubernetes/kube-state-metrics/tree/master/docs) for the full list):**

- **Nodes:** status, capacity (CPU, memory), allocatable
- **Pods:** status (waiting, running, ready), phase, restarts
- **Deployments / ReplicaSets:** desired, available, unavailable, updated replicas
- **StatefulSets / DaemonSets:** similar replica and status metrics
- **Jobs / CronJobs:** active, failed, succeeded, completion time
- **Ingress:** info, backend metrics
- **PersistentVolumes / PersistentVolumeClaims:** status, capacity, phase
- **Resource requests and limits** (from pod specs)
- **HorizontalPodAutoscalers, PodDisruptionBudgets,** and other API objects

**Benefits:**

- Metrics at an HTTP endpoint (e.g. `http://kube-state-metrics:8080/metrics`)
- Prometheus exposition format, so Prometheus can scrape without extra conversion
- Raw data derived from the Kubernetes API (list/watch)

You can open the `/metrics` URL in a browser, but the output is plain text; Prometheus and Grafana make it queryable and visual.

## Installing with Manifests

You can deploy kube-state-metrics by applying Kubernetes manifests. All resources below go in the **kube-system** namespace. You need: ServiceAccount, ClusterRole, ClusterRoleBinding, Deployment, and Service.

### 1. Service Account

**service-account.yaml:**

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: kube-state-metrics
  namespace: kube-system
  labels:
    app.kubernetes.io/component: exporter
    app.kubernetes.io/name: kube-state-metrics
    app.kubernetes.io/version: 2.8.2
automountServiceAccountToken: false
```

```bash
kubectl apply -f service-account.yaml
```

### 2. ClusterRole

**cluster-role.yaml:** (grants list/watch on the API resources kube-state-metrics needs)

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: kube-state-metrics
  labels:
    app.kubernetes.io/component: exporter
    app.kubernetes.io/name: kube-state-metrics
    app.kubernetes.io/version: 2.8.2
rules:
  - apiGroups: [""]
    resources:
      - configmaps
      - secrets
      - nodes
      - pods
      - services
      - serviceaccounts
      - resourcequotas
      - replicationcontrollers
      - limitranges
      - persistentvolumeclaims
      - persistentvolumes
      - namespaces
      - endpoints
    verbs: ["list", "watch"]
  - apiGroups: ["apps"]
    resources: ["statefulsets", "daemonsets", "deployments", "replicasets"]
    verbs: ["list", "watch"]
  - apiGroups: ["batch"]
    resources: ["cronjobs", "jobs"]
    verbs: ["list", "watch"]
  - apiGroups: ["autoscaling"]
    resources: ["horizontalpodautoscalers"]
    verbs: ["list", "watch"]
  - apiGroups: ["authentication.k8s.io"]
    resources: ["tokenreviews"]
    verbs: ["create"]
  - apiGroups: ["authorization.k8s.io"]
    resources: ["subjectaccessreviews"]
    verbs: ["create"]
  - apiGroups: ["policy"]
    resources: ["poddisruptionbudgets"]
    verbs: ["list", "watch"]
  - apiGroups: ["certificates.k8s.io"]
    resources: ["certificatesigningrequests"]
    verbs: ["list", "watch"]
  - apiGroups: ["discovery.k8s.io"]
    resources: ["endpointslices"]
    verbs: ["list", "watch"]
  - apiGroups: ["storage.k8s.io"]
    resources: ["storageclasses", "volumeattachments"]
    verbs: ["list", "watch"]
  - apiGroups: ["admissionregistration.k8s.io"]
    resources:
      ["mutatingwebhookconfigurations", "validatingwebhookconfigurations"]
    verbs: ["list", "watch"]
  - apiGroups: ["networking.k8s.io"]
    resources: ["networkpolicies", "ingressclasses", "ingresses"]
    verbs: ["list", "watch"]
  - apiGroups: ["coordination.k8s.io"]
    resources: ["leases"]
    verbs: ["list", "watch"]
  - apiGroups: ["rbac.authorization.k8s.io"]
    resources: ["clusterrolebindings", "clusterroles", "rolebindings", "roles"]
    verbs: ["list", "watch"]
```

```bash
kubectl apply -f cluster-role.yaml
```

### 3. ClusterRoleBinding

**cluster-role-binding.yaml:**

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: kube-state-metrics
  labels:
    app.kubernetes.io/component: exporter
    app.kubernetes.io/name: kube-state-metrics
    app.kubernetes.io/version: 2.8.2
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: kube-state-metrics
subjects:
  - kind: ServiceAccount
    name: kube-state-metrics
    namespace: kube-system
```

```bash
kubectl apply -f cluster-role-binding.yaml
```

### 4. Deployment

**deployment.yaml:**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: kube-state-metrics
  namespace: kube-system
  labels:
    app.kubernetes.io/component: exporter
    app.kubernetes.io/name: kube-state-metrics
    app.kubernetes.io/version: 2.8.2
spec:
  replicas: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: kube-state-metrics
  template:
    metadata:
      labels:
        app.kubernetes.io/component: exporter
        app.kubernetes.io/name: kube-state-metrics
        app.kubernetes.io/version: 2.8.2
    spec:
      serviceAccountName: kube-state-metrics
      automountServiceAccountToken: true
      nodeSelector:
        kubernetes.io/os: linux
      containers:
        - name: kube-state-metrics
          image: registry.k8s.io/kube-state-metrics/kube-state-metrics:v2.8.2
          ports:
            - name: http-metrics
              containerPort: 8080
            - name: telemetry
              containerPort: 8081
          livenessProbe:
            httpGet:
              path: /healthz
              port: 8080
            initialDelaySeconds: 5
            timeoutSeconds: 5
          readinessProbe:
            httpGet:
              path: /
              port: 8081
            initialDelaySeconds: 5
            timeoutSeconds: 5
          securityContext:
            allowPrivilegeEscalation: false
            capabilities:
              drop: ["ALL"]
            readOnlyRootFilesystem: true
            runAsUser: 65534
```

```bash
kubectl apply -f deployment.yaml
```

### 5. Service

**service.yaml:**

```yaml
apiVersion: v1
kind: Service
metadata:
  name: kube-state-metrics
  namespace: kube-system
  labels:
    app.kubernetes.io/component: exporter
    app.kubernetes.io/name: kube-state-metrics
    app.kubernetes.io/version: 2.8.2
spec:
  clusterIP: None
  ports:
    - name: http-metrics
      port: 8080
      targetPort: http-metrics
    - name: telemetry
      port: 8081
      targetPort: telemetry
  selector:
    app.kubernetes.io/name: kube-state-metrics
```

```bash
kubectl apply -f service.yaml
```

## Installing with Helm

You can install kube-state-metrics using the [prometheus-community](https://github.com/prometheus-community/helm-charts) Helm chart.

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm install kube-state-metrics prometheus-community/kube-state-metrics -n kube-system --create-namespace
```

To override settings (e.g. resources, replicas, metric allowlist), create a `values.yaml` and pass it to `helm install` or `helm upgrade`:

```bash
helm show values prometheus-community/kube-state-metrics
helm install -f values.yaml kube-state-metrics prometheus-community/kube-state-metrics -n kube-system
```

The chart installs the Deployment and Service in the namespace you specify (e.g. `kube-system`). Replace `values.yaml` with the path to your overrides file.

## Verifying the Installation

1. **Check that the pod is running:**

   ```bash
   kubectl get pods -n kube-system -l app.kubernetes.io/name=kube-state-metrics
   ```

2. **Port-forward and hit the metrics endpoint:**

   ```bash
   kubectl port-forward -n kube-system svc/kube-state-metrics 8080:8080
   ```

   In another terminal:

   ```bash
   curl http://127.0.0.1:8080/metrics
   ```

   You should see Prometheus-format metrics (e.g. `kube_node_info`, `kube_pod_status_phase`).

3. **Filter a specific metric (example):**

   ```bash
   curl -s http://127.0.0.1:8080/metrics | grep kube_node_status_capacity
   ```

## Configuring Prometheus to Scrape kube-state-metrics

Add a scrape job to your Prometheus configuration so Prometheus collects these metrics. If kube-state-metrics is in `kube-system` and the Service name is `kube-state-metrics`:

```yaml
scrape_configs:
  - job_name: "kube-state-metrics"
    static_configs:
      - targets: ["kube-state-metrics.kube-system.svc.cluster.local:8080"]
```

Reload or restart Prometheus after changing the config. Then you can query metrics (e.g. in Prometheus UI or Grafana). For a full Prometheus-on-Kubernetes setup, see [How to Setup Prometheus Monitoring on Kubernetes](/how-to-setup-prometheus-monitoring-on-kubernetes-cluster/).

## Scaling and Resource Tuning

As the cluster grows, the `/metrics` response can become larger and slower. Allocate enough CPU and memory so kube-state-metrics stays responsive.

**Suggested starting values:** around 250Mi memory and 0.1 cores (100m CPU). Increase as needed. Setting CPU too low can cause high latency or OOMs.

**Example override with Helm** (e.g. in `resources.yaml`):

```yaml
resources:
  limits:
    cpu: 500m
    memory: 768Mi
  requests:
    cpu: 200m
    memory: 512Mi
```

Apply with:

```bash
helm upgrade --reuse-values -f resources.yaml kube-state-metrics prometheus-community/kube-state-metrics -n kube-system
```

(Remove the trailing `.` from the chart name if you had it; the correct chart reference is `prometheus-community/kube-state-metrics`.)

## Limiting Exposed Metrics

To reduce cardinality and scrape size, you can expose only a subset of metrics using the chart’s **metric allowlist** (or the container’s `--metric-allowlist` if running from manifests).

**Example `values.yaml` for Helm:**

```yaml
metricAllowlist:
  - kube_node_info
  - kube_node_status_capacity
  - kube_job_status_active
```

Then:

```bash
helm upgrade --reuse-values -f values.yaml kube-state-metrics prometheus-community/kube-state-metrics -n kube-system
```

kube-state-metrics will then expose only the metrics in the allowlist. See the [chart values](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-state-metrics) and [kube-state-metrics docs](https://github.com/kubernetes/kube-state-metrics#metric-allowlisting) for options.

## Summary

- **kube-state-metrics** exposes Kubernetes **object state** metrics (pods, nodes, deployments, etc.) in Prometheus format on an HTTP endpoint. It does not report resource usage; use the metrics server for that.
- Install via **manifests** (ServiceAccount, ClusterRole, ClusterRoleBinding, Deployment, Service) in `kube-system` or via the **Helm** chart `prometheus-community/kube-state-metrics`.
- **Verify** with `kubectl get pods`, port-forward, and `curl .../metrics`. Add a **Prometheus scrape job** for `kube-state-metrics.kube-system.svc.cluster.local:8080`.
- **Scale** by increasing CPU/memory; use **metric allowlisting** to reduce cardinality.

To build full dashboards and alerts, combine kube-state-metrics with [Prometheus](https://prometheus.io/) and [Grafana](https://grafana.com/). For Prometheus on Kubernetes, see [How to Setup Prometheus Monitoring on Kubernetes](/how-to-setup-prometheus-monitoring-on-kubernetes-cluster/) and [Monitor Linux Server With Prometheus and Grafana](/monitor-linux-server-with-prometheus-and-grafana/).

## Related Posts

- [How to Setup Prometheus Monitoring on Kubernetes](/how-to-setup-prometheus-monitoring-on-kubernetes-cluster/) – Prometheus and scrape configs
- [Monitor Linux Server With Prometheus and Grafana](/monitor-linux-server-with-prometheus-and-grafana/) – Prometheus + Grafana on a host
- [Production-Ready Prometheus on Kubernetes](/production-ready-prometheus-on-kubernetes-complete-guide/) – Prometheus with auth and HA
- [How to Set up Prometheus Node Exporter in Kubernetes](/how-to-set-up-prometheus-node-exporter-in-kubernetes/) – Host metrics in the cluster
- [How To Monitor Linux Servers Using Prometheus Node Exporter](/how-to-monitor-linux-servers-using-prometheus-node-exporter/)
