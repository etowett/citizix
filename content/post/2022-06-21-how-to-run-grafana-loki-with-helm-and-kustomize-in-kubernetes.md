---
title: "Run Grafana Loki with Helm and Kustomize in Kubernetes"
description: "Grafana Loki on Kubernetes: deploy the log aggregation backend with a Helm chart and kustomize, then connect Promtail and query streams with LogQL in Grafana."
author: Eutychus Towett
type: post
date: 2022-06-21T18:44:20+00:00
lastmod: 2026-07-28T09:46:24+00:00
url: /how-to-run-grafana-loki-with-helm-and-kustomize-in-kubernetes/
categories:
  - Kubernetes
  - Monitoring
tags:
  - grafana
  - loki
  - prometheus

---
In this guide we will set up grafana loki for log aggregation on kubernetes using helm chart. 

Loki is a Prometheus-inspired logging service for cloud native infrastructure. It is a logging backend optimized for users running Prometheus and Kubernetes with great logs search and visualization. It is designed to be very cost effective and easy to operate. It does not index the contents of the logs, but rather a set of labels for each log stream.

Unlike other logging systems, Loki is built around the idea of only indexing metadata about your logs: labels (just like Prometheus labels). Log data itself is then compressed and stored in chunks in object stores such as S3 or GCS, or even locally on the filesystem. A small index and highly compressed chunks simplifies the operation and significantly lowers the cost of Loki.

An agent (also called a client) acquires logs, turns the logs into streams, and pushes the streams to Loki through an HTTP API. The Promtail agent is designed for Loki installations, but many other Agents such as fluentd, docker driver, fluentbit and logstash seamlessly integrate with Loki.

> **Promtail is end of life** as of March 2, 2026 and gets no further updates; Grafana Alloy replaces it. To ship pod logs with an Alloy DaemonSet, see [How to Export Kubernetes Logs to Grafana Loki with Helm](/how-to-export-kubernetes-logs-to-grafana-loki/) (see its Grafana Alloy section).

Loki indexes streams. Each stream identifies a set of logs associated with a unique set of labels. A quality set of labels is key to the creation of an index that is both compact and allows for efficient query execution.

LogQL is the query language for Loki.

Related content:

  * [How to run Prometheus with docker and docker-compose](/how-to-run-prometheus-with-docker-and-docker-compose/ "How to run Prometheus with docker and docker-compose")
  * [How to Setup Promtail, Grafana and Loki for free Log Management in Debian 11](/how-to-setup-promtail-grafana-and-loki-for-free-log-management-in-debian-11/)
  * [How to Ship Logs to Loki With Grafana Alloy on Debian 12/13](/how-to-ship-logs-to-loki-with-grafana-alloy-on-debian/)
  * [How to install and set up Grafana in Ubuntu 20.04 using Ansible](/how-to-install-and-set-up-grafana-in-ubuntu-20-04-using-ansible/)
  * [How To Install and Configure Prometheus On a Linux Server](/how-to-install-and-configure-prometheus-on-a-linux-server/)

## Prerequisites {#prerequisites}

Before proceeding with this guide, ensure that you have the following:[][1]

  * Helm, kubectl installed and working on local machine
  * Kustomize (Optional)
  * A running Kubernetes cluster.

## Deploy a loki cluster

A typical Loki stack consists of:

  * **Loki**&nbsp;itself, the log database (this would be the equivalent of Elasticsearch);
  * **Grafana**, the visualisation web interface (equivalent of Kibana);
  * **Promtail**, that allows to scrape log files and send the logs to Loki (equivalent of Logstash).

First add the loki helm chart using this command:

```sh
helm repo add grafana https://grafana.github.io/helm-charts
```

Then update the repository

```sh
helm repo update
```

You can&#xA0;**install the complete stack**&#xA0;in a dedicated namespace. Deploy with the default configuration in a custom Kubernetes cluster namespace

```sh
helm upgrade --install loki --namespace=loki grafana/loki-stack
```

If you have custom configs, use this command:

```sh
helm upgrade --install loki grafana/loki-distributed --set "key1=val1,key2=val2,..."
```

## Deploy Grafana to your Kubernetes cluster[][2] {#deploy-grafana-to-your-kubernetes-cluster}

Grafana is available in the same repo that we set up. Install it using this command:

```sh
helm install grafana grafana/grafana
```

To get the admin password for the Grafana pod, run the following command:

```sh
kubectl get secret --namespace <YOUR-NAMESPACE> loki-grafana -o jsonpath="{.data.admin-password}" | base64 --decode ; echo
```

To access the Grafana UI, run the following command to port forward then navigate to localhost port 3000:

```sh
kubectl port-forward --namespace <YOUR-NAMESPACE> service/loki-grafana 3000:80
```

We can use Kustomize to achieve the above functionality. The advantage of this is that the deployment can be added as code. Kustomize is&#xA0;**a command-line configuration manager for Kubernetes objects**. Integrated with kubectl since 1.14, it allows you to make declarative changes to your configurations without touching a template.

Save the following as `kustomization.yaml`.

```yaml
---
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

resources:
  - namespace.yaml

helmCharts:
  - name: loki-stack
    repo: https://grafana.github.io/helm-charts
    version: v2.6.5
    releaseName: loki-stack
    namespace: grafana-loki
  - name: grafana
    repo: https://grafana.github.io/helm-charts
    version: v6.30.2
    releaseName: grafana
    namespace: grafana-loki
```

For the `namespace.yaml`

```yaml
---
apiVersion: v1
kind: Namespace
metadata:
  name: grafana-loki
```

Now you can apply the changes:

```sh
kustomize build . --enable-helm | kubectl apply -f -
```

You should now see the Loki stack installed in your cluster. With the stack being installed you should find the following components present in your cluster.

## Accessing Grafana

The default installation settings of the loki stack are pretty complete:

  * the data source is correctly configured in Grafana
  * promtail is configured to scrape the logs of the pods running on your cluster

This means you can directly head to the `Explore` menu to check the logs of your pods:

  1. click on the compass on the left;
  2. at the top of the screen, select the `loki`;
  3. the main field at the top allows to type a LogQL query.

Navigate to `http://localhost:3000` and login with `admin` and the password output above. If for some reason the datasource is not working, you can add it using the URL `http://<helm-installation-name>.<namespace>.svc.cluster.local:3100` for Loki (with `<helm-installation-name>` and `<namespace>` replaced by the installation and namespace, respectively, of your deployment).

## Exploring the logs

Before we explore the logs, we should first understand LogQL.LogQL is Loki’s PromQL-inspired query language. Queries act as if they are distributed `grep` to aggregate log sources. LogQL uses labels and operators for filtering. Example LogQL query

```text
{container="query-frontend",namespace="grafana-loki"} |= "metrics.go" | logfmt | duration > 10s and throughput_mb < 500
```

So we can see the logs, let us create a sample deployment that would echo hello world in a loop

```sh
kubectl create deploy logs-example --image=busybox -- sh -c 'for run in $(seq 1 10000); do echo "Hello $run"; sleep 2; done'
```

Let us now go back to the Loki log explorer and give this LogQL query.

```text
{app="logs-example",namespace="default"}
```

Where the app is one of the deployment’s labels and namespace is the name of the namespace.

You also have the split option to view multiple LogQL queries from the same Grafana Console.

You should now see the logs from all the namespaces in your cluster and from all the pods within your cluster. You can use various LogQL queries to aggregate the data and also stream then live from the log viewer console.

Here are a few more logql examples…

To show the&nbsp;**number of requests received per minute**&nbsp;(for pods in the `default` namespace):

  * type: time series
  * query: `count_over_time({namespace="default"}[1m])`

To show the&nbsp;**number of login attempts per minute**:

  * type: time series
  * query: `count_over_time({namespace="default"}|="POST /login"[1m])`

To show the requests that caused a&nbsp;**server error (code 5xx)**:

  * type: logs
  * query: `{namespace="default"}|~" 5.. "`
  * [][3]

## Clean up

If you no longer interested in grafana loki, you can clean up with these commands:

```sh
helm delete loki 
helm delete grafana 
```

 [1]: https://grafana.com/docs/loki/latest/setup/install/helm/
 [2]: https://grafana.com/docs/loki/latest/setup/install/helm/
 [3]: https://cylab.be/storage/blog/197/files/iE0Tbx3oY9qoHcyW/grafana-apache.png
