---
title: "How to Merge Multiple Kubeconfig Files in Kubernetes"
description: "Merge multiple kubeconfig files into one in Kubernetes using kubectl config view in this step-by-step guide, so you can manage many clusters from one config."
keywords:
  [
    "merge kubeconfig files",
    "kubernetes merge config",
    "kubectl config view",
    "combine kubeconfig",
    "multiple kubernetes clusters",
    "kubeconfig merge",
  ]
author: Eutychus Towett
type: post
url: /how-to-merge-multiple-kubeconfig-files-into-one/
date: 2024-03-18T21:43:26+03:00
lastmod: 2025-08-09T07:43:48+00:00
categories:
  - Kubernetes
tags:
  - kubernetes
---

Since kubectl needs a kubeconfig to authenticate and connect to a cluster, it’s often easier to merge them into a single kubeconfig file for convenience.

In this guide, you’ll learn how to merge multiple kubeconfig files into one file, step-by-step, so you can seamlessly manage multiple clusters from one configuration.
Ideally, kubernetes has this feature out of the box. If you supply e.g. `export KUBECONFIG="${KUBECONFIG}:config-file-1:config-file-2` it will merge those three files. But it can be cumbersome so we will learn how to combine them into a single file.

## What is a Kubeconfig File?

A kubeconfig file is where Kubernetes stores:

- Cluster connection details
- Authentication credentials
- Namespaces
- User contexts

By default, Kubernetes looks for the kubeconfig file at:

```sh
$HOME/.kube/config
```

You can have multiple clusters defined inside one kubeconfig, or use separate files and point kubectl to them using:

- The `KUBECONFIG` environment variable
- The `--kubeconfig` flag

## Why Merge Kubeconfig Files?

You might need to merge kubeconfigs when:

- You’ve just created or imported a new cluster and want it accessible alongside existing clusters.
- You want to avoid remembering which kubeconfig file to use for each cluster.
- You want a single file to back up or share.

## Prerequisites

- `kubectl` installed
- At least two kubeconfig files (e.g., `~/.kube/config` and `~/.kube/new.yml`)
- Access to the clusters defined in them

## Step-by-Step: Merging Kubeconfig Files

### Backup Your Existing Kubeconfig

Always create a backup before making changes:

```sh
cp ~/.kube/config ~/.kube/config.bk
```

This temporarily merges them in-memory, so kubectl can see both.

### Export the KUBECONFIG Environment Variable

Tell kubectl to load both kubeconfig files:

```sh
export KUBECONFIG=~/.kube/config:~/.kube/new.yml
```

This temporarily merges them in-memory, so kubectl can see both.

### Verify the Current Configuration

Check what kubectl sees right now:

```sh
kubectl config view
```

You should see clusters from both files.

### Flatten the Configuration into One File

Combine them into a single, permanent file:

```sh
kubectl config view --flatten > /tmp/all-in-one-kubeconfig.yml
```

The `--flatten` flag removes duplicate and relative path references, producing a clean standalone file.

### Replace the Old Kubeconfig

Move the merged file into place:

```sh
mv /tmp/all-in-one-kubeconfig.yml ~/.kube/config
```

### Fix Permissions

Ensure your kubeconfig file is readable only by you:

```sh
chmod 600 ~/.kube/config
```

### Remove the Backup (Optional)

If everything works fine:

```sh
rm ~/.kube/config.bk
```

### Set the Active Context

Switch to your new cluster context:

```sh
kubectl config use-context $(kubectl config get-contexts --output=name | tail -n1)
```

Or manually select one:

```sh
kubectl config use-context <context-name>
```

### Verify Your Clusters

List all clusters in the merged config:

```sh
kubectl config get-clusters
```

You should now see all clusters from both original files.

## Quick Reference Commands

```sh
# Backup existing config
cp ~/.kube/config ~/.kube/config.bk

# Merge and flatten
export KUBECONFIG=~/.kube/config:~/.kube/new.yml
kubectl config view --flatten > /tmp/all-in-one-kubeconfig.yml

# Replace old config
mv /tmp/all-in-one-kubeconfig.yml ~/.kube/config
chmod 600 ~/.kube/config

# Verify
kubectl config get-clusters
```

## Final Thoughts

Kubernetes makes it easy to merge kubeconfig files using the KUBECONFIG variable and kubectl config view --flatten.
By keeping all your clusters in one file, you can save time, reduce mistakes, and simplify management.

If you frequently work with multiple clusters, consider using tools like kubectx and kubens to switch between contexts and namespaces quickly.
