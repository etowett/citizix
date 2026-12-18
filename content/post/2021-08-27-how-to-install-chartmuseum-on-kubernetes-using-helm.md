---
title: How to Install Chartmuseum on Kubernetes Using Helm
description: "Install ChartMuseum on Kubernetes using Helm: add the stable repo, set a values file with ingress, cert-manager TLS, and local storage, then deploy and add it."
author: Eutychus Towett
type: post
date: 2021-08-27T13:24:35+00:00
url: /how-to-install-chartmuseum-on-kubernetes-using-helm/
categories:
  - Kubernetes
tags:
  - helm
  - kubernetes
---

ChartMuseum is an open-source Helm Chart Repository server written in Go (Golang), with support for cloud storage backends, including Google Cloud Storage, Amazon S3, Microsoft Azure Blob Storage, Alibaba Cloud OSS Storage and Openstack Object Storage.

Add stable repo

```sh
helm repo add stable https://charts.helm.sh/stable
helm repo add stable https://charts.helm.sh/stable --force-update
```

Create values file:

```yaml
ingress:
  enabled: true
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod-issuer
    kubernetes.io/tls-acme: "true"
  hosts:
    - name: museum.dev.citizix.com
      path: /
  tls:
      - secretName: chartmuseum-tls-tooling
        hosts:
          - museum.dev.citizix.com

env:
  open:
    DEBUG: "true"
    DISABLE_API: "false"
    STORAGE: "local"
    STORAGE_LOCAL_ROOTDIR: "/charts"
    BASIC_AUTH_USER: admin
    BASIC_AUTH_PASS: <password>
```

Install:

```sh
helm upgrade -i museum stable/chartmuseum -f museum/values.yaml -n tooling
```

#$ Adding the repo

```sh
helm repo add --username admin --password <password> citizix http://museum.dev.citizix.com
```
