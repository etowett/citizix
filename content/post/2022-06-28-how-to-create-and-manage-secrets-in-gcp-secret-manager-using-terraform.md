---
title: "Manage Secrets in GCP Secret Manager Using Terraform"
author: Eutychus Towett
type: post
date: 2022-06-28T14:22:08+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-create-and-manage-secrets-in-gcp-secret-manager-using-terraform/
description: "GCP Secret Manager with Terraform creates and manages secrets as code: enable the API, grant IAM, set replication, add versions, and read with data sources."
categories:
  - GCP
  - Terraform
tags:
  - gcp
  - terraform
  - secret-manager
---
Use **Terraform** to create and manage secrets in **Google Cloud Secret Manager**—so API keys, passwords, and certificates live in a central, auditable store instead of config files or code.

**GCP Secret Manager** is a secure storage service for sensitive data. It gives you a single place to manage, access, and audit secrets across Google Cloud. **Terraform** lets you define that setup as code (HCL or JSON) and apply it consistently across projects and environments.

> **Important:** Terraform stores secret values in the state file in plain text. Use [remote state with encryption](https://www.terraform.io/docs/language/state/sensitive-data.html), restrict access to state, and consider [external secret injection](/how-to-use-external-secrets-with-gcp-secrets-manager/) for production.

**Related reading:**

- [How to Create a Service Account for Terraform in GCP](/how-to-create-a-service-account-for-terraform-in-gcp/ "How to Create a Service Account for Terraform in GCP")
- [How to Use External Secrets with GCP Secrets Manager](/how-to-use-external-secrets-with-gcp-secrets-manager/)
- [How to Use Terraform to Create a VPC and Cloud SQL in GCP](/how-to-use-terraform-to-create-a-vpc-network-and-a-cloud-sql-in-gcp/)
- [How to Use Terraform to Create a VPC and GKE in GCP](/how-to-use-terraform-to-create-a-vpc-network-and-a-gke-in-gcp/)
- [How to Use Terraform to Create a VPC and Compute Instance in GCP](/how-to-use-terraform-to-create-a-vpc-network-and-a-compute-instance-in-gcp/)
- [How to Use Terraform to Create a Redis Instance in GCP](/how-to-use-terraform-to-create-a-redis-instance-in-gcp/)

## Prerequisites

You need:

- A **GCP account** with a project. If you don’t have one, create a free account at [cloud.google.com](https://cloud.google.com/).
- A **GCP service account** for Terraform. See [How to Create a Service Account for Terraform in GCP](/how-to-create-a-service-account-for-terraform-in-gcp/ "How to Create a Service Account for Terraform in GCP").
- An existing **GCP project** where you will store secrets.

Log in to Google Cloud with the Cloud SDK:

```sh
gcloud auth login
gcloud auth application-default login
```

## 1. Enable the Secret Manager API

Enable the **Secret Manager API** for your project (required). In the GCP Console, search for **Secret Manager** and click **Enable** if it isn’t already. You only need to do this once per project.

With the `gcloud` CLI:

```sh
gcloud services enable secretmanager.googleapis.com
```

Or with Terraform:

```hcl
resource "google_project_service" "secretmanager" {
  service = "secretmanager.googleapis.com"
}
```

## 2. Grant the Service Account Secret Manager Permissions

Your Terraform service account needs permission to manage secrets. In the GCP Console: **IAM & Admin** → **IAM**, find the service account, click the pencil icon (**Edit**), and add the **Secret Manager Admin** role.

With `gcloud`:

```sh
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:SERVICE_ACCOUNT@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.admin" \
  --condition="None"
```

## 3. Add Terraform Provider and Create a Secret

Configure the **Google provider** and a **Secret Manager secret** with automatic replication and a first version.

**Provider and locals:**

```hcl
locals {
  gcp_project      = "citizix-one"
  credentials_path = "../terraform-user-xxxx.json"
  region           = "europe-west6"
}

terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 4.20"
    }
  }
}

provider "google" {
  credentials = file(local.credentials_path)
  project     = local.gcp_project
  region      = local.region
}
```

**Create a secret** named `live-app-password` with automatic replication and a secret version:

```hcl
resource "google_secret_manager_secret" "secret" {
  secret_id = "live-app-password"

  replication {
    automatic = true
  }

  depends_on = [google_project_service.secretmanager]
}

resource "google_secret_manager_secret_version" "secret-version-basic" {
  secret      = google_secret_manager_secret.secret.id
  secret_data = "Secr37P4s5word"
}
```

**Grant access** to a user or service account:

```hcl
resource "google_secret_manager_secret_iam_member" "live-app" {
  secret_id = google_secret_manager_secret.secret.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "user:foo@bar.com" # or serviceAccount:my-app@...
}
```

### Optional: Secret with User-Managed Replication

To control exactly where secrets are replicated, use **user-managed replication** and list the locations. Example: replicate only in `europe-west1` and `europe-west2`:

```hcl
resource "google_secret_manager_secret" "secret_regional" {
  secret_id = "live-app-password-regional"

  labels = {
    label = "citizix"
  }

  replication {
    user_managed {
      replicas {
        location = "europe-west1"
      }
      replicas {
        location = "europe-west2"
      }
    }
  }
}

resource "google_secret_manager_secret_version" "secret-version-regional" {
  secret      = google_secret_manager_secret.secret_regional.id
  secret_data = "Secr37P4s5word"
}
```

## 4. Read Secret Data in Terraform

Use a **data source** to read a secret version. Specify a version to get that version; omit it to use the latest.

**Specific version (e.g. version 1):**

```hcl
data "google_secret_manager_secret_version" "secret" {
  secret  = "live-app-password"
  version = "1"
}
```

**Latest version:**

```hcl
data "google_secret_manager_secret_version" "secret" {
  secret = "live-app-password"
}
```

## 5. Use the Secret in Outputs (or Other Resources)

Reference the data source to expose the secret value (e.g. in an output). Avoid outputting secrets in production; use them only in resources that need them.

```hcl
output "live-app-password" {
  value     = data.google_secret_manager_secret_version.secret.secret_data
  sensitive = true
}
```

Setting `sensitive = true` prevents the value from appearing in plan/apply logs.

## Summary and Next Steps

You now use **Terraform** to create **GCP Secret Manager** secrets, set replication (automatic or user-managed), create versions, grant IAM access, and read secret data via data sources.

**Next steps:**

- Use **remote state** (e.g. GCS backend) with encryption and access controls so the state file isn’t stored locally.
- Prefer **least-privilege roles** (e.g. `roles/secretmanager.secretAccessor` for apps) instead of Secret Manager Admin where possible.
- To sync Secret Manager into **Kubernetes**, use [External Secrets with GCP Secret Manager](/how-to-use-external-secrets-with-gcp-secrets-manager/).
