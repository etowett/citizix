---
title: How to install Velero for backups using GCP provider
description: "Velero on GCP: install the Velero CLI and server, create a GCS bucket and service account, then deploy with velero install or its Helm chart to back up k8s."
author: Eutychus Towett
type: post
date: 2023-06-30T03:38:48+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-velero-for-backups-using-gcp-provider/
categories:
  - Disaster Recovery
  - Kubernetes
tags:
  - disaster-recovery
  - kubernetes
  - velero
---

Velero is an open source tool to safely backup and restore, perform disaster recovery, and migrate Kubernetes cluster resources and persistent volumes.

Velero has two main components: a CLI, and a server-side Kubernetes deployment.

## Prerequisites

- Access to a Kubernetes cluster, v1.16 or later, with DNS and container networking enabled.
- `kubectl` installed locally

Velero uses object storage to store backups and associated artifacts. It also optionally integrates with supported block storage systems to snapshot your persistent volumes. Before beginning the installation process, you should identify the object storage provider and optional block storage provider(s) you'll be using from the list of compatible providers.

Velero supports storage providers for both cloud-provider environments and on-premises environments.

## Related Content

- [Velero Life cycle commands - Backup and restore scenarios](/velero-life-cycle-commands-backup-and-restore-scenarios/ "Velero Life cycle commands - Backup and restore scenarios")
- [How to set up Kubernetes Cluster on Debian 11 with kubeadm and CRI-O](/how-to-set-up-kubernetes-cluster-on-debian-11-with-kubeadm-and-cri-o/)
- [How to set up Kubernetes Cluster on Ubuntu 22.04 with kubeadm and CRI-O](/how-to-set-up-kubernetes-cluster-on-ubuntu-22-04-with-kubeadm-and-cri-o/)
- [Deploy to Google Kubernetes Engine Using GitHub Actions](/how-to-deploy-to-google-kubernetes-engine-using-github-actions/)
- [Terraform: Create a GCP VPC Network and Compute Instance](/how-to-use-terraform-to-create-a-vpc-network-and-a-compute-instance-in-gcp/)

## Install the CLI

### MacOS - Homebrew

On macOS, you can use Homebrew to install the velero client:

```sh
brew install velero
```

### GitHub release

Download the [latest release's](https://github.com/vmware-tanzu/velero/releases/latest) tarball for your client platform.

Extract the tarball:

```sh
tar -xvf <RELEASE-TARBALL-NAME>.tar.gz -C /dir/to/extract/to
```

Move the extracted `velero` binary to somewhere in your `$PATH` (`/usr/local/bin` for most users).

## Install and configure the server components

There are two supported methods for installing the Velero server components:

- the `velero install` CLI command
  the `Helm chart`

Velero uses storage provider plugins to integrate with a variety of storage systems to support backup and snapshot operations. The steps to install and configure the Velero server components along with the appropriate plugins are specific to your chosen storage provider.

## Cloud provider {#cloud-provider}

The Velero client includes an `install` command to specify the settings for each supported cloud provider. You can install Velero for the included cloud providers using the following command:

```sh
velero install \
    --provider <YOUR_PROVIDER> \
    --bucket <YOUR_BUCKET> \
    --secret-file <PATH_TO_FILE> \
    [--backup-location-config]
    [--snapshot-location-config]
    [--namespace]
    [--use-volume-snapshots]
    [--use-restic]
```

## Run Velero on GCP

You can run Kubernetes on Google Cloud Platform in either:

- Kubernetes on Google Compute Engine virtual machines
- Google Kubernetes Engine

If you do not have the gcloud and gsutil CLIs locally installed, follow the [user guide](https://cloud.google.com/sdk/docs/) to set them up.

### Create GCS bucket {#create-gcs-bucket}

Velero requires an object storage bucket in which to store backups, preferably unique to a single Kubernetes cluster (see the [FAQ](https://velero.io/docs/v1.0.0/faq/) for more details). Create a GCS bucket, replacing the `<YOUR_BUCKET>` placeholder with the name of your bucket:

```sh
BUCKET=<YOUR_BUCKET>

gsutil mb gs://$BUCKET/
```

### Create service account

To integrate Velero with GCP, create a Velero-specific [Service Account](https://cloud.google.com/compute/docs/access/service-accounts):

View your current config settings:

```sh
gcloud config list
```

Store the project value from the results in the environment variable `$PROJECT_ID`.

```sh
PROJECT_ID=$(gcloud config get-value project)
```

Create a service account:

```sh
gcloud iam service-accounts create velero \
    --display-name "Velero service account"
```

If you'll be using Velero to backup multiple clusters with multiple GCS buckets, it may be desirable to create a unique username per cluster rather than the default velero.

Then list all accounts and find the `velero` account you just created:

```sh
gcloud iam service-accounts list
```

Set the `$SERVICE_ACCOUNT_EMAIL` variable to match its email value.

```sh
SERVICE_ACCOUNT_EMAIL=$(gcloud iam service-accounts list \
  --filter="displayName:Velero service account" \
  --format 'value(email)')
```

Attach policies to give velero the necessary permissions to function:

```sh
ROLE_PERMISSIONS=(
    compute.disks.get
    compute.disks.create
    compute.disks.createSnapshot
    compute.snapshots.get
    compute.snapshots.create
    compute.snapshots.useReadOnly
    compute.snapshots.delete
    compute.zones.get
)

gcloud iam roles create velero.server \
    --project $PROJECT_ID \
    --title "Velero Server" \
    --permissions "$(IFS=","; echo "${ROLE_PERMISSIONS[*]}")"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member serviceAccount:$SERVICE_ACCOUNT_EMAIL \
    --role projects/$PROJECT_ID/roles/velero.server

gsutil iam ch serviceAccount:$SERVICE_ACCOUNT_EMAIL:objectAdmin gs://${BUCKET}
```

Create a service account key, specifying an output file (credentials-velero) in your local directory:

```sh
gcloud iam service-accounts keys create credentials-velero.json \
    --iam-account $SERVICE_ACCOUNT_EMAIL
```

### Credentials and configuration

If you run Google Kubernetes Engine (GKE), make sure that your current IAM user is a cluster-admin. This role is required to create RBAC objects. See the [GKE documentation](https://cloud.google.com/kubernetes-engine/docs/how-to/role-based-access-control#iam-rolebinding-bootstrap) for more information.

## Install and start Velero

Install Velero, including all prerequisites, into the cluster and start the deployment. This will create a namespace called `velero`, and place a deployment named `velero` in it.

```sh
velero install \
    --provider gcp \
    --plugins velero/velero-plugin-for-gcp:v1.0.0 \
    --bucket $BUCKET \
    --secret-file ./credentials-velero.json
```

Additionally, you can specify `--use-restic` to enable restic support, and `--wait` to wait for the deployment to be ready.
(Optional) Specify `-snapshot-location-config snapshotLocation=<YOUR_LOCATION>` to keep snapshots in a specific availability zone.

For more complex installation needs, use either the Helm chart, or add `--dry-run -o yaml` options for generating the YAML representation for the installation.

## Installing with the Helm chart

When installing using the Helm chart, the provider's credential information will need to be appended into your values.

The easiest way to do this is with the `--set-file` argument, available in Helm 2.10 and higher.

Add helm chart and update helm repos:

```sh
helm repo add vmware-tanzu https://vmware-tanzu.github.io/helm-charts
helm repo update
```

Note: You may add the flag -`-set cleanUpCRDs=true` if you want to delete the Velero CRDs after deleting a release. Please note that cleaning up CRDs will also delete any CRD instance, such as BackupStorageLocation and VolumeSnapshotLocation, which would have to be reconfigured when reinstalling Velero. The backup data in object storage will not be deleted, even though the backup instances in the cluster will.

```sh
helm install --set-file credentials.secretContents.cloud=./credentials-velero stable/velero
```

Specify the necessary values using the `--set key=value[,key=value]` argument to helm install. For example,

```sh
helm install velero vmware-tanzu/velero \
    --namespace <YOUR NAMESPACE> \
    --create-namespace \
    --set-file credentials.secretContents.cloud=<FULL PATH TO FILE> \
    --set configuration.backupStorageLocation[0].name=<BACKUP STORAGE LOCATION NAME> \
    --set configuration.backupStorageLocation[0].provider=<PROVIDER NAME> \
    --set configuration.backupStorageLocation[0].bucket=<BUCKET NAME> \
    --set configuration.backupStorageLocation[0].config.region=<REGION> \
    --set configuration.volumeSnapshotLocation[0].name=<VOLUME SNAPSHOT LOCATION NAME> \
    --set configuration.volumeSnapshotLocation[0].provider=<PROVIDER NAME> \
    --set configuration.volumeSnapshotLocation[0].config.region=<REGION> \
    --set initContainers[0].name=velero-plugin-for-<PROVIDER NAME> \
    --set initContainers[0].image=velero/velero-plugin-for-<PROVIDER NAME>:<PROVIDER PLUGIN TAG> \
    --set initContainers[0].volumeMounts[0].mountPath=/target \
    --set initContainers[0].volumeMounts[0].name=plugins
```

## Removing Velero

If you would like to completely uninstall Velero from your cluster, the following commands will remove all resources created by velero install:

```sh
kubectl delete namespace/velero clusterrolebinding/velero
kubectl delete crds -l component=velero
```

For helm installed velero

```sh
helm uninstall velero -n velero

kubectl delete namespace velero

kubectl delete crds -l component=velero
```

The last command is necessary because Velero's CRDs are not uninstalled during helm uninstall.

## Conclusion

In this article, we learnt how to install Velero with gcp provider using the `velero install` command and also using its Helm chart.
In future articles, we will try our hands on a simple backup & restore scenario.
