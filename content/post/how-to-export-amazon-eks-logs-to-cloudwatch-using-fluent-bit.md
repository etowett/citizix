---
title: "How to Export Amazon EKS Logs to CloudWatch Using Fluent Bit"
description: "Export Amazon EKS container logs to CloudWatch using Fluent Bit with IRSA auth, a Helm DaemonSet deployment, and namespace-based log routing, all step by step."
keywords:
  [
    "amazon eks",
    "cloudwatch logs",
    "fluent bit",
    "kubernetes logging",
    "eks observability",
    "aws for fluent bit",
    "irsa",
    "container logs",
    "eks monitoring",
    "helm charts",
    "daemonset",
    "log aggregation",
    "aws eks charts",
  ]
url: /how-to-export-amazon-eks-logs-to-cloudwatch-using-fluent-bit/
type: post
author: Eutychus Towett
date: 2026-02-09T10:09:45+00:00
categories:
  - Kubernetes
  - AWS
  - DevOps
tags:
  - amazon-eks
  - cloudwatch
  - fluent-bit
  - kubernetes
  - logging
  - observability
  - helm
  - irsa
  - aws
---

Observability is a critical component of running production workloads on Kubernetes. When running Amazon Elastic Kubernetes Service (EKS), you need a reliable way to collect, aggregate, and analyze logs from all your containers. In this comprehensive guide, I'll walk you through setting up Fluent Bit to export your EKS container logs to Amazon CloudWatch Logs.

By the end of this tutorial, you'll have a production-ready logging pipeline that automatically collects logs from all containers in your EKS cluster and routes them to organized CloudWatch Log Groups based on Kubernetes namespaces.

## Table of Contents

1. [What is Fluent Bit?](#what-is-fluent-bit)
2. [Why Use Fluent Bit with Amazon EKS?](#why-use-fluent-bit-with-amazon-eks)
3. [Architecture Overview](#architecture-overview)
4. [Prerequisites](#prerequisites)
5. [Setting Up IAM Roles for Service Accounts (IRSA)](#setting-up-iam-roles-for-service-accounts-irsa)
6. [Creating the Helm Values Configuration](#creating-the-helm-values-configuration)
7. [Deploying Fluent Bit with Helmfile](#deploying-fluent-bit-with-helmfile)
8. [Verifying the Deployment](#verifying-the-deployment)
9. [Understanding the Log Routing](#understanding-the-log-routing)
10. [Troubleshooting Common Issues](#troubleshooting-common-issues)
11. [Best Practices and Recommendations](#best-practices-and-recommendations)
12. [Conclusion](#conclusion)

## What is Fluent Bit?

[Fluent Bit](https://fluentbit.io/) is a lightweight, high-performance log processor and forwarder. It's part of the Fluentd ecosystem but is designed specifically for containerized environments where resource efficiency is critical.

### Key Features of Fluent Bit

- **Lightweight**: Written in C, with a minimal memory footprint (~450KB)
- **High Performance**: Can handle millions of records per second
- **Pluggable Architecture**: Supports multiple inputs, filters, and outputs
- **Kubernetes Native**: Built-in support for Kubernetes metadata enrichment
- **Cloud Native**: Native integration with AWS, Azure, GCP, and other cloud providers

### Fluent Bit vs Fluentd

| Feature          | Fluent Bit             | Fluentd             |
| ---------------- | ---------------------- | ------------------- |
| Memory Footprint | ~450KB                 | ~40MB               |
| Language         | C                      | Ruby                |
| Plugin Ecosystem | Growing                | Extensive           |
| Use Case         | Edge/Container logging | Central aggregation |
| Performance      | Higher throughput      | Good throughput     |

For container logging in Kubernetes, Fluent Bit is the preferred choice due to its efficiency and native Kubernetes support.

## Why Use Fluent Bit with Amazon EKS?

Amazon EKS doesn't provide built-in container log collection. By default, container logs are stored on individual nodes in `/var/log/containers/` and are lost when nodes are terminated or replaced. This is problematic for several reasons:

1. **Ephemeral Nodes**: EKS nodes can be replaced at any time (especially with Karpenter or Cluster Autoscaler)
2. **Distributed Logs**: Logs are scattered across multiple nodes
3. **No Centralized Search**: You can't search across all container logs
4. **No Retention**: Logs are lost when pods restart or nodes terminate

### Benefits of CloudWatch Logs Integration

- **Centralized Logging**: All logs in one place
- **Retention Policies**: Configure how long to keep logs
- **CloudWatch Logs Insights**: Powerful query language for log analysis
- **Alarms and Metrics**: Create alarms based on log patterns
- **Integration**: Works with AWS services like Lambda, SNS, and EventBridge

## Architecture Overview

Here's how the logging architecture works:

```
┌─────────────────────────────────────────────────────────────────┐
│                         EKS Cluster                              │
│                                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Node 1     │  │   Node 2     │  │   Node 3     │          │
│  │              │  │              │  │              │          │
│  │ ┌──────────┐ │  │ ┌──────────┐ │  │ ┌──────────┐ │          │
│  │ │Container │ │  │ │Container │ │  │ │Container │ │          │
│  │ │  Logs    │ │  │ │  Logs    │ │  │ │  Logs    │ │          │
│  │ └────┬─────┘ │  │ └────┬─────┘ │  │ └────┬─────┘ │          │
│  │      │       │  │      │       │  │      │       │          │
│  │ ┌────▼─────┐ │  │ ┌────▼─────┐ │  │ ┌────▼─────┐ │          │
│  │ │Fluent Bit│ │  │ │Fluent Bit│ │  │ │Fluent Bit│ │          │
│  │ │DaemonSet │ │  │ │DaemonSet │ │  │ │DaemonSet │ │          │
│  │ └────┬─────┘ │  │ └────┬─────┘ │  │ └────┬─────┘ │          │
│  └──────┼───────┘  └──────┼───────┘  └──────┼───────┘          │
│         │                 │                 │                   │
│         └────────────────┼─────────────────┘                   │
│                          │                                      │
│                          │ IRSA Authentication                  │
└──────────────────────────┼──────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                    Amazon CloudWatch Logs                         │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ Log Group: /aws/eks/{cluster-name}/prod                     │ │
│  │   └── Log Stream: pod-{name}.{namespace}.{container}        │ │
│  ├─────────────────────────────────────────────────────────────┤ │
│  │ Log Group: /aws/eks/{cluster-name}/stage                    │ │
│  │   └── Log Stream: pod-{name}.{namespace}.{container}        │ │
│  ├─────────────────────────────────────────────────────────────┤ │
│  │ Log Group: /aws/eks/{cluster-name}/application              │ │
│  │   └── Log Stream: pod-{name}.{namespace}.{container}        │ │
│  └─────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
```

### How It Works

1. **Container Logs**: Kubernetes writes all container stdout/stderr to `/var/log/containers/`
2. **Fluent Bit DaemonSet**: A Fluent Bit pod runs on every node, reading log files
3. **Metadata Enrichment**: Fluent Bit adds Kubernetes metadata (pod name, namespace, labels)
4. **Log Routing**: Logs are routed to different CloudWatch Log Groups based on namespace
5. **IRSA Authentication**: Fluent Bit authenticates to CloudWatch using IAM Roles for Service Accounts

## Prerequisites

Before starting, ensure you have the following:

### Tools Required

```bash
# AWS CLI v2
aws --version
# aws-cli/2.x.x

# kubectl
kubectl version --client
# Client Version: v1.28.x

# Helm v3
helm version
# version.BuildInfo{Version:"v3.x.x"}

# Helmfile (optional but recommended)
helmfile --version
# helmfile version v0.x.x

# eksctl (for IRSA setup)
eksctl version
# 0.x.x
```

### AWS Requirements

- An existing EKS cluster with OIDC provider enabled
- AWS account permissions to create IAM roles and policies
- Access to create CloudWatch Log Groups

### Verify EKS OIDC Provider

IRSA (IAM Roles for Service Accounts) requires an OIDC provider. Verify it's configured:

```bash
# Get your cluster's OIDC provider
aws eks describe-cluster \
  --name YOUR_CLUSTER_NAME \
  --query "cluster.identity.oidc.issuer" \
  --output text

# Should return something like:
# https://oidc.eks.us-west-2.amazonaws.com/id/EXAMPLED539D4633E53DE1B71EXAMPLE
```

If no OIDC provider exists, create one:

```bash
eksctl utils associate-iam-oidc-provider \
  --cluster YOUR_CLUSTER_NAME \
  --approve
```

## Setting Up IAM Roles for Service Accounts (IRSA)

IRSA allows Kubernetes pods to assume IAM roles without needing to store AWS credentials. This is the secure, recommended way to grant AWS permissions to pods.

### Step 1: Create the IAM Policy

First, create an IAM policy that grants CloudWatch Logs permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "FluentBitCloudWatchLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents",
        "logs:DescribeLogGroups",
        "logs:DescribeLogStreams"
      ],
      "Resource": "*"
    }
  ]
}
```

Save this as `iam-policy.json` and create the policy:

```bash
aws iam create-policy \
  --policy-name FluentBitCloudWatchLogsPolicy \
  --policy-document file://iam-policy.json \
  --description "Allows Fluent Bit to write logs to CloudWatch"
```

Note the policy ARN from the output (e.g., `arn:aws:iam::123456789012:policy/FluentBitCloudWatchLogsPolicy`).

### Step 2: Create the IAM Role with OIDC Trust

Using Terraform (recommended for production):

```hcl
# terraform-iam.tf

# Data source to get the EKS cluster OIDC provider
data "aws_eks_cluster" "cluster" {
  name = var.cluster_name
}

# Extract OIDC provider URL without https://
locals {
  oidc_provider = replace(data.aws_eks_cluster.cluster.identity[0].oidc[0].issuer, "https://", "")
}

# Data source for the OIDC provider ARN
data "aws_iam_openid_connect_provider" "cluster" {
  url = data.aws_eks_cluster.cluster.identity[0].oidc[0].issuer
}

# IAM Role for Fluent Bit
resource "aws_iam_role" "fluent_bit_cloudwatch" {
  name = "${var.cluster_name}-fluent-bit-cloudwatch-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Federated = data.aws_iam_openid_connect_provider.cluster.arn
        }
        Action = "sts:AssumeRoleWithWebIdentity"
        Condition = {
          StringEquals = {
            "${local.oidc_provider}:aud" = "sts.amazonaws.com"
            "${local.oidc_provider}:sub" = "system:serviceaccount:amazon-cloudwatch:aws-for-fluent-bit"
          }
        }
      }
    ]
  })

  tags = {
    Purpose = "Fluent Bit CloudWatch logging"
    Cluster = var.cluster_name
  }
}

# Attach the CloudWatch Logs policy
resource "aws_iam_role_policy_attachment" "fluent_bit_cloudwatch" {
  role       = aws_iam_role.fluent_bit_cloudwatch.name
  policy_arn = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:policy/FluentBitCloudWatchLogsPolicy"
}

# Output the role ARN for use in Helm values
output "fluent_bit_role_arn" {
  description = "IAM role ARN for Fluent Bit service account"
  value       = aws_iam_role.fluent_bit_cloudwatch.arn
}
```

Alternatively, using eksctl:

```bash
eksctl create iamserviceaccount \
  --cluster=YOUR_CLUSTER_NAME \
  --namespace=amazon-cloudwatch \
  --name=aws-for-fluent-bit \
  --attach-policy-arn=arn:aws:iam::YOUR_ACCOUNT_ID:policy/FluentBitCloudWatchLogsPolicy \
  --approve \
  --override-existing-serviceaccounts
```

### Understanding the Trust Relationship

The trust policy is critical for security. Let's break it down:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::123456789012:oidc-provider/oidc.eks.us-west-2.amazonaws.com/id/EXAMPLE"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "oidc.eks.us-west-2.amazonaws.com/id/EXAMPLE:aud": "sts.amazonaws.com",
          "oidc.eks.us-west-2.amazonaws.com/id/EXAMPLE:sub": "system:serviceaccount:amazon-cloudwatch:aws-for-fluent-bit"
        }
      }
    }
  ]
}
```

- **Federated Principal**: Only the specific EKS cluster's OIDC provider can assume this role
- **aud Condition**: Ensures the token is intended for AWS STS
- **sub Condition**: Restricts to only the specific service account (`aws-for-fluent-bit` in the `amazon-cloudwatch` namespace)

This means even if another pod in the same cluster tries to use this role, it will be denied unless it's running as the exact service account specified.

## Creating the Helm Values Configuration

AWS provides an official Helm chart for Fluent Bit: `aws-for-fluent-bit`. We'll configure it with comprehensive settings for production use.

### Step 1: Create the Helmfile

Create `helmfile.yaml`:

```yaml
# helmfile.yaml
repositories:
  - name: aws-eks-charts
    url: https://aws.github.io/eks-charts

releases:
  - name: aws-for-fluent-bit
    namespace: amazon-cloudwatch
    createNamespace: true
    chart: aws-eks-charts/aws-for-fluent-bit
    version: "0.2.0"
    timeout: 300
    values:
      - values-{{ requiredEnv "CLUSTER_ENV" }}-{{ requiredEnv "CLUSTER_REGION" }}.yml
```

### Step 2: Create the Values File

Create a values file for your environment. Here's a comprehensive example for a staging cluster in `us-west-2`:

```yaml
# values-stage-us-west-2.yml

# Global settings
global:
  namespaceOverride: "amazon-cloudwatch"

# Container image configuration
image:
  repository: public.ecr.aws/aws-observability/aws-for-fluent-bit
  tag: "2.32.2"
  pullPolicy: IfNotPresent

# Service Account configuration with IRSA
serviceAccount:
  create: true
  name: aws-for-fluent-bit
  annotations:
    # Replace with your IAM role ARN
    eks.amazonaws.com/role-arn: "arn:aws:iam::123456789012:role/staging-us-west-2-fluent-bit-cloudwatch-role"

# Environment variables
env:
  - name: AWS_REGION
    value: "us-west-2"
  - name: CLUSTER_NAME
    value: "staging-us-west-2"

# Resource limits and requests
resources:
  limits:
    memory: 250Mi
  requests:
    cpu: 100m
    memory: 100Mi

# Tolerations - ensure Fluent Bit runs on ALL nodes
tolerations:
  - operator: Exists
    effect: NoSchedule

# Fluent Bit Configuration
config:
  # Service configuration
  service: |
    [SERVICE]
        Daemon Off
        Flush 5
        Log_Level info
        Parsers_File /fluent-bit/etc/parsers.conf
        HTTP_Server On
        HTTP_Listen 0.0.0.0
        HTTP_Port 2020
        Health_Check On

  # Input configuration - read container logs
  inputs: |
    [INPUT]
        Name tail
        Tag kube.*
        Path /var/log/containers/*.log
        Parser docker
        DB /var/fluent-bit/state/flb_container.db
        Mem_Buf_Limit 5MB
        Skip_Long_Lines On
        Refresh_Interval 10

  # Filters for Kubernetes metadata enrichment
  filters: |
    [FILTER]
        Name kubernetes
        Match kube.*
        Kube_URL https://kubernetes.default.svc:443
        Kube_CA_File /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
        Kube_Token_File /var/run/secrets/kubernetes.io/serviceaccount/token
        Kube_Tag_Prefix kube.var.log.containers.
        Merge_Log On
        Merge_Log_Key log_processed
        K8S-Logging.Parser On
        K8S-Logging.Exclude Off
        Labels On
        Annotations Off

    [FILTER]
        Name nest
        Match kube.*
        Operation lift
        Nested_under kubernetes
        Add_prefix k8s_

    [FILTER]
        Name modify
        Match kube.*
        Add cluster_name ${CLUSTER_NAME}

  # CloudWatch outputs - route by namespace
  outputs: |
    # Production namespace logs
    [OUTPUT]
        Name cloudwatch_logs
        Match kube.*
        region ${AWS_REGION}
        log_group_name /aws/eks/${CLUSTER_NAME}/prod
        log_stream_prefix pod-
        log_stream_template $kubernetes['pod_name'].$kubernetes['namespace_name'].$kubernetes['container_name']
        auto_create_group true
        log_key log
        log_format json/emf
        Retry_Limit 2
        Match_Regex kube\.var\.log\.containers\..+_prod_.+

    # Staging namespace logs
    [OUTPUT]
        Name cloudwatch_logs
        Match kube.*
        region ${AWS_REGION}
        log_group_name /aws/eks/${CLUSTER_NAME}/stage
        log_stream_prefix pod-
        log_stream_template $kubernetes['pod_name'].$kubernetes['namespace_name'].$kubernetes['container_name']
        auto_create_group true
        log_key log
        log_format json/emf
        Retry_Limit 2
        Match_Regex kube\.var\.log\.containers\..+_stage_.+

    # All other namespaces (default)
    [OUTPUT]
        Name cloudwatch_logs
        Match kube.*
        region ${AWS_REGION}
        log_group_name /aws/eks/${CLUSTER_NAME}/application
        log_stream_prefix pod-
        log_stream_template $kubernetes['pod_name'].$kubernetes['namespace_name'].$kubernetes['container_name']
        auto_create_group true
        log_key log
        log_format json/emf
        Retry_Limit 2

# Disable other outputs (we only want CloudWatch)
cloudWatchLogs:
  enabled: false # We define custom outputs above

firehose:
  enabled: false

kinesis:
  enabled: false

elasticsearch:
  enabled: false

# DaemonSet specific settings
hostNetwork: false

# Volume mounts for log access
volumes:
  - name: varlog
    hostPath:
      path: /var/log
  - name: varlibdockercontainers
    hostPath:
      path: /var/lib/docker/containers
  - name: fluent-bit-state
    hostPath:
      path: /var/fluent-bit/state

volumeMounts:
  - name: varlog
    mountPath: /var/log
    readOnly: true
  - name: varlibdockercontainers
    mountPath: /var/lib/docker/containers
    readOnly: true
  - name: fluent-bit-state
    mountPath: /var/fluent-bit/state
```

### Understanding the Configuration

Let's break down the key sections:

#### Service Configuration

```ini
[SERVICE]
    Daemon Off           # Run in foreground (required for containers)
    Flush 5              # Flush logs every 5 seconds
    Log_Level info       # Logging verbosity
    HTTP_Server On       # Enable metrics endpoint
    HTTP_Port 2020       # Metrics port for Prometheus scraping
    Health_Check On      # Enable health checks
```

#### Input Configuration

```ini
[INPUT]
    Name tail                           # Use the tail input plugin
    Tag kube.*                          # Tag all logs with kube prefix
    Path /var/log/containers/*.log      # Read all container log files
    Parser docker                       # Parse Docker JSON format
    DB /var/fluent-bit/state/flb_container.db  # State DB for tracking position
    Mem_Buf_Limit 5MB                   # Memory buffer limit per file
    Skip_Long_Lines On                  # Skip lines > 32KB
    Refresh_Interval 10                 # Check for new files every 10s
```

#### Kubernetes Filter

```ini
[FILTER]
    Name kubernetes                     # Kubernetes metadata filter
    Match kube.*                        # Apply to all kube-tagged logs
    Kube_URL https://kubernetes.default.svc:443  # K8s API endpoint
    Merge_Log On                        # Parse and merge JSON logs
    Labels On                           # Include pod labels
    Annotations Off                     # Exclude annotations (can be verbose)
```

#### CloudWatch Output

```ini
[OUTPUT]
    Name cloudwatch_logs                # CloudWatch Logs output plugin
    Match kube.*                        # Match all kube logs
    region ${AWS_REGION}                # AWS region (from env var)
    log_group_name /aws/eks/${CLUSTER_NAME}/application
    log_stream_template $kubernetes['pod_name']...  # Dynamic stream naming
    auto_create_group true              # Create log group if missing
    Retry_Limit 2                       # Retry failed writes twice
```

## Deploying Fluent Bit with Helmfile

### Create a Deployment Script

Create `deploy.sh` for easy deployment across environments:

```bash
#!/bin/bash
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Supported environments and regions
ENVIRONMENTS=("stage" "prod")
REGIONS=("us-west-2" "eu-west-1")

usage() {
    echo "Usage: $0 <environment> <region>"
    echo "       $0 all"
    echo "       $0 verify <environment> <region>"
    echo ""
    echo "Examples:"
    echo "  $0 stage us-west-2     # Deploy to staging US"
    echo "  $0 prod eu-west-1      # Deploy to prod EU"
    echo "  $0 all                 # Deploy to all clusters"
    echo "  $0 verify stage us-west-2  # Verify deployment"
    exit 1
}

deploy_cluster() {
    local env=$1
    local region=$2

    echo -e "${YELLOW}Deploying Fluent Bit to ${env}-${region}...${NC}"

    # Set kubectl context (adjust based on your context naming)
    kubectl config use-context "arn:aws:eks:${region}:${AWS_ACCOUNT_ID}:cluster/${env}-${region}"

    # Export environment variables for helmfile
    export CLUSTER_ENV="${env}"
    export CLUSTER_REGION="${region}"

    # Run helmfile
    helmfile apply

    echo -e "${GREEN}Successfully deployed to ${env}-${region}${NC}"
}

verify_deployment() {
    local env=$1
    local region=$2

    echo -e "${YELLOW}Verifying deployment in ${env}-${region}...${NC}"

    # Switch context
    kubectl config use-context "arn:aws:eks:${region}:${AWS_ACCOUNT_ID}:cluster/${env}-${region}"

    # Check DaemonSet status
    echo "DaemonSet Status:"
    kubectl get daemonset -n amazon-cloudwatch aws-for-fluent-bit

    # Check pods
    echo ""
    echo "Pod Status:"
    kubectl get pods -n amazon-cloudwatch -l app.kubernetes.io/name=aws-for-fluent-bit

    # Check logs from one pod
    echo ""
    echo "Recent logs from Fluent Bit:"
    kubectl logs -n amazon-cloudwatch -l app.kubernetes.io/name=aws-for-fluent-bit --tail=20
}

# Main logic
case "${1}" in
    "all")
        for env in "${ENVIRONMENTS[@]}"; do
            for region in "${REGIONS[@]}"; do
                deploy_cluster "$env" "$region"
            done
        done
        ;;
    "verify")
        if [[ -z "$2" || -z "$3" ]]; then
            usage
        fi
        verify_deployment "$2" "$3"
        ;;
    *)
        if [[ -z "$1" || -z "$2" ]]; then
            usage
        fi
        deploy_cluster "$1" "$2"
        ;;
esac
```

Make it executable:

```bash
chmod +x deploy.sh
```

### Deploy to Your Cluster

```bash
# Set your AWS account ID
export AWS_ACCOUNT_ID="123456789012"

# Deploy to a specific cluster
./deploy.sh stage us-west-2

# Or deploy to all clusters
./deploy.sh all
```

### Manual Deployment with Helm

If you prefer not to use Helmfile:

```bash
# Add the Helm repository
helm repo add aws-eks-charts https://aws.github.io/eks-charts
helm repo update

# Create the namespace
kubectl create namespace amazon-cloudwatch

# Install the chart
helm install aws-for-fluent-bit aws-eks-charts/aws-for-fluent-bit \
  --namespace amazon-cloudwatch \
  --values values-stage-us-west-2.yml
```

## Verifying the Deployment

After deployment, verify everything is working correctly.

### Check DaemonSet Status

```bash
kubectl get daemonset -n amazon-cloudwatch

# Expected output:
# NAME                 DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE   NODE SELECTOR   AGE
# aws-for-fluent-bit   3         3         3       3            3           <none>          5m
```

The DESIRED count should match your number of nodes, and all should be READY.

### Check Pod Status

```bash
kubectl get pods -n amazon-cloudwatch -o wide

# Expected output:
# NAME                       READY   STATUS    RESTARTS   AGE   IP            NODE
# aws-for-fluent-bit-abc12   1/1     Running   0          5m    10.0.1.50     ip-10-0-1-100.compute.internal
# aws-for-fluent-bit-def34   1/1     Running   0          5m    10.0.2.50     ip-10-0-2-100.compute.internal
# aws-for-fluent-bit-ghi56   1/1     Running   0          5m    10.0.3.50     ip-10-0-3-100.compute.internal
```

### Check Fluent Bit Logs

```bash
kubectl logs -n amazon-cloudwatch -l app.kubernetes.io/name=aws-for-fluent-bit --tail=50

# Look for successful CloudWatch connection:
# [2025/02/18 10:00:00] [ info] [output:cloudwatch_logs:cloudwatch_logs.0] Created log group /aws/eks/staging-us-west-2/application
```

### Verify Service Account IRSA

```bash
# Check service account annotations
kubectl get serviceaccount -n amazon-cloudwatch aws-for-fluent-bit -o yaml

# Should show:
# metadata:
#   annotations:
#     eks.amazonaws.com/role-arn: arn:aws:iam::123456789012:role/staging-us-west-2-fluent-bit-cloudwatch-role
```

### Check CloudWatch Log Groups

```bash
aws logs describe-log-groups --log-group-name-prefix /aws/eks/staging-us-west-2

# Expected output:
# {
#     "logGroups": [
#         {
#             "logGroupName": "/aws/eks/staging-us-west-2/application",
#             "creationTime": 1708251600000,
#             "storedBytes": 12345
#         }
#     ]
# }
```

### Test Log Delivery

Create a test pod that generates logs:

```bash
# Create a test pod
kubectl run log-test --image=busybox --restart=Never -- \
  sh -c "while true; do echo 'Test log message at $(date)'; sleep 5; done"

# Wait a minute, then check CloudWatch
aws logs filter-log-events \
  --log-group-name /aws/eks/staging-us-west-2/application \
  --filter-pattern "Test log message"

# Clean up
kubectl delete pod log-test
```

## Understanding the Log Routing

Our configuration routes logs to different CloudWatch Log Groups based on the Kubernetes namespace:

| Namespace  | Log Group                        |
| ---------- | -------------------------------- |
| `prod`     | `/aws/eks/{cluster}/prod`        |
| `stage`    | `/aws/eks/{cluster}/stage`       |
| All others | `/aws/eks/{cluster}/application` |

### Log Stream Naming

Each pod gets its own log stream with the naming pattern:

```
pod-{pod-name}.{namespace}.{container-name}
```

For example:

- `pod-myapp-7d9f8b6c5d-abc12.prod.myapp`
- `pod-redis-0.stage.redis`
- `pod-nginx-ingress-controller-xyz.kube-system.controller`

### Querying Logs with CloudWatch Logs Insights

Once logs are in CloudWatch, you can use Logs Insights for powerful queries:

```sql
# Find all errors in the prod namespace
fields @timestamp, @message, k8s_pod_name
| filter @logGroup = '/aws/eks/staging-us-west-2/prod'
| filter @message like /error|Error|ERROR/
| sort @timestamp desc
| limit 100
```

```sql
# Count logs by pod in the last hour
fields @timestamp, k8s_pod_name
| filter @logGroup = '/aws/eks/staging-us-west-2/application'
| stats count(*) by k8s_pod_name
| sort count desc
| limit 20
```

```sql
# Find slow API requests (assuming JSON logs with duration field)
fields @timestamp, @message, duration
| filter @logGroup = '/aws/eks/staging-us-west-2/prod'
| filter duration > 1000
| sort duration desc
| limit 50
```

## Troubleshooting Common Issues

### Issue 1: Pods in CrashLoopBackOff

**Symptoms:**

```bash
kubectl get pods -n amazon-cloudwatch
# NAME                       READY   STATUS             RESTARTS   AGE
# aws-for-fluent-bit-abc12   0/1     CrashLoopBackOff   5          10m
```

**Solution:**
Check logs for configuration errors:

```bash
kubectl logs -n amazon-cloudwatch aws-for-fluent-bit-abc12 --previous

# Common causes:
# - Invalid Fluent Bit configuration syntax
# - Missing environment variables
# - Invalid IAM role ARN
```

### Issue 2: No Logs in CloudWatch

**Symptoms:** Pods are running but no logs appear in CloudWatch.

**Debugging Steps:**

1. Check Fluent Bit metrics:

```bash
kubectl port-forward -n amazon-cloudwatch svc/aws-for-fluent-bit 2020:2020 &
curl http://localhost:2020/api/v1/metrics/prometheus
```

1. Check for AWS errors:

```bash
kubectl logs -n amazon-cloudwatch -l app.kubernetes.io/name=aws-for-fluent-bit | grep -i error
```

1. Verify IRSA is working:

```bash
# Exec into a Fluent Bit pod
kubectl exec -it -n amazon-cloudwatch aws-for-fluent-bit-abc12 -- sh

# Try to get credentials (inside the pod)
aws sts get-caller-identity
```

### Issue 3: IRSA Not Working

**Symptoms:**

```
AccessDeniedException: User: arn:aws:sts::123456789012:assumed-role/... is not authorized
```

**Solution:**

1. Verify the service account annotation:

```bash
kubectl get sa -n amazon-cloudwatch aws-for-fluent-bit -o jsonpath='{.metadata.annotations}'
```

1. Verify the IAM role trust policy matches the OIDC provider and service account

2. Ensure the namespace and service account name match exactly

### Issue 4: High Memory Usage

**Symptoms:** Fluent Bit pods being OOMKilled.

**Solution:**

1. Increase memory limits:

```yaml
resources:
  limits:
    memory: 500Mi # Increase from 250Mi
```

1. Reduce buffer sizes:

```ini
[INPUT]
    Mem_Buf_Limit 2MB  # Reduce from 5MB
```

1. Enable more aggressive flushing:

```ini
[SERVICE]
    Flush 1  # Flush every second instead of 5
```

### Issue 5: Missing Kubernetes Metadata

**Symptoms:** Logs arrive in CloudWatch but without pod name, namespace, etc.

**Solution:**

Ensure the Kubernetes filter is correctly configured:

```ini
[FILTER]
    Name kubernetes
    Match kube.*
    Kube_URL https://kubernetes.default.svc:443
    Kube_CA_File /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
    Kube_Token_File /var/run/secrets/kubernetes.io/serviceaccount/token
```

Also verify the service account has permissions to query the Kubernetes API.

## Best Practices and Recommendations

### 1. Set Log Retention Policies

CloudWatch logs are retained indefinitely by default. Set retention policies to control costs:

```bash
# Set 30-day retention
aws logs put-retention-policy \
  --log-group-name /aws/eks/staging-us-west-2/application \
  --retention-in-days 30
```

Or use Terraform:

```hcl
resource "aws_cloudwatch_log_group" "eks_app_logs" {
  name              = "/aws/eks/${var.cluster_name}/application"
  retention_in_days = 30

  tags = {
    Environment = var.environment
    Cluster     = var.cluster_name
  }
}
```

### 2. Use Structured JSON Logging

Configure your applications to output structured JSON logs:

```json
{
  "timestamp": "2025-02-18T10:00:00Z",
  "level": "INFO",
  "message": "User logged in",
  "user_id": "12345",
  "duration_ms": 150
}
```

This enables powerful queries in CloudWatch Logs Insights:

```sql
fields @timestamp, message, user_id, duration_ms
| filter level = 'ERROR'
| sort @timestamp desc
```

### 3. Implement Log-Based Alarms

Create CloudWatch Alarms based on log patterns:

```bash
# Create a metric filter for errors
aws logs put-metric-filter \
  --log-group-name /aws/eks/staging-us-west-2/prod \
  --filter-name ErrorCount \
  --filter-pattern "ERROR" \
  --metric-transformations \
    metricName=ErrorCount,metricNamespace=EKSLogs,metricValue=1

# Create an alarm
aws cloudwatch put-metric-alarm \
  --alarm-name "EKS-Prod-High-Errors" \
  --metric-name ErrorCount \
  --namespace EKSLogs \
  --statistic Sum \
  --period 300 \
  --threshold 10 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 1 \
  --alarm-actions arn:aws:sns:us-west-2:123456789012:alerts
```

### 4. Exclude Noisy Logs

Filter out verbose or unnecessary logs to reduce costs:

```ini
[FILTER]
    Name grep
    Match kube.*
    Exclude log healthcheck
    Exclude log kube-probe
```

### 5. Use Separate IAM Roles Per Cluster

For security and blast radius reduction, use separate IAM roles for each cluster:

- `staging-us-west-2-fluent-bit-role`
- `prod-us-west-2-fluent-bit-role`

This allows you to:

- Revoke access to one cluster without affecting others
- Apply different permissions per environment
- Track CloudWatch API calls per cluster

### 6. Monitor Fluent Bit Itself

Create a dashboard to monitor Fluent Bit health:

```bash
# Expose metrics for Prometheus
# The Helm chart already enables this on port 2020

# Create a ServiceMonitor for Prometheus Operator
cat <<EOF | kubectl apply -f -
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: fluent-bit
  namespace: amazon-cloudwatch
spec:
  selector:
    matchLabels:
      app.kubernetes.io/name: aws-for-fluent-bit
  endpoints:
    - port: http
      interval: 30s
      path: /api/v1/metrics/prometheus
EOF
```

Key metrics to monitor:

- `fluentbit_input_records_total` - Records read
- `fluentbit_output_retries_total` - CloudWatch retries
- `fluentbit_output_errors_total` - Output errors

### 7. Plan for Multi-Cluster

If you have multiple clusters, standardize your log group naming:

```
/aws/eks/{environment}-{region}/{namespace}
```

This enables cross-cluster queries in CloudWatch Logs Insights by selecting multiple log groups.

## Conclusion

You now have a production-ready logging pipeline that:

- Collects logs from all containers in your EKS cluster
- Enriches logs with Kubernetes metadata (pod name, namespace, labels)
- Routes logs to organized CloudWatch Log Groups
- Uses secure IRSA authentication (no static credentials)
- Scales automatically with your cluster (DaemonSet)

This setup provides the foundation for observability in your EKS clusters. You can extend it by:

- Adding CloudWatch Alarms for error detection
- Creating dashboards in CloudWatch
- Setting up log-based anomaly detection
- Exporting logs to S3 for long-term archival

Fluent Bit's efficiency makes it ideal for high-throughput logging scenarios, and its tight integration with AWS services through the official `aws-for-fluent-bit` chart makes it the recommended choice for EKS logging to CloudWatch.

### Next Steps

1. **Set up CloudWatch Dashboards**: Create visualizations for your log data
2. **Configure Alarms**: Alert on error patterns and anomalies
3. **Implement Log Insights Queries**: Save common queries for your team
4. **Consider Log Archival**: Export to S3 for long-term, cost-effective storage
5. **Explore Container Insights**: Enable full observability with metrics and traces

Have questions or run into issues? Feel free to reach out in the comments below!
