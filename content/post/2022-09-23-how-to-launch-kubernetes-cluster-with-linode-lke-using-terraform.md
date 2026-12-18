---
title: How to launch kubernetes cluster with Linode (LKE) Using Terraform
description: "Launch a Kubernetes cluster on Linode LKE using Terraform: configure the linode provider, define a linode_lke_cluster resource with node pools, then apply it."
author: Eutychus Towett
type: post
date: 2024-10-12T00:00:00+00:00
lastmod: 2026-07-27T17:13:30+00:00
draft: true
url: /how-to-launch-kubernetes-cluster-with-linode-lke-using-terraform/
categories:
  - Kubernetes
  - Terraform
tags:
  - kubernetes
  - terraform
  - linode
---
setting up the provider

```sh
terraform {
  #   backend "pg" {  #     conn_str = "postgres://postgres:tfbackend123@localhost/terraform_backend?sslmode=disable"  #   }

  required_version = "=v1.3.0"

  required_providers {
    linode = {
      source  = "linode/linode"
      version = "1.29.2"
    }
  }
}

provider "linode" {
  token = "a34c87537a4419f13bb94ef7e280558118df6f2a919af8b7e47e61dda55fde64"
}
```

We have confirmed that our API key works, we can build out our cluster. Add the following to your&nbsp;_main.tf_&nbsp;file.

```tf
resource "linode_lke_cluster" "cluster" {
  label       = "live-main"
  k8s_version = "1.23"
  region      = "eu-west"
  tags        = ["prod"]

  pool {
    type  = "g6-standard-2"
    count = 2
  }
}
```
