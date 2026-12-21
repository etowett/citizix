---
title: "Kubernetes TLS Secret: kubectl create secret tls and YAML"
description: "Create a Kubernetes TLS secret with kubectl create secret tls --cert --key, or as YAML with type kubernetes.io/tls. Plus OpenSSL test certs, Terraform, fixes."
author: Eutychus Towett
type: post
date: 2022-06-30T19:50:11+00:00
lastmod: 2026-12-21T15:43:26+00:00
url: /how-to-create-a-kubernetes-tls-ssl-secret/
categories:
  - Kubernetes
tags:
  - kubernetes
  - tls
  - ssl
  - ingress
  - secrets
  - terraform
---

To create a Kubernetes TLS secret from a certificate and private key that are already on disk, run:

```sh
kubectl create secret tls example-tls --cert=example.crt --key=example.key --namespace=default
```

The declarative equivalent is a Secret of `type: kubernetes.io/tls` with exactly two keys, `tls.crt` and `tls.key`:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: example-tls
  namespace: default
type: kubernetes.io/tls
stringData:
  tls.crt: |
    -----BEGIN CERTIFICATE-----
    ...
  tls.key: |
    -----BEGIN PRIVATE KEY-----
    ...
```

Create it in the **same namespace** as the Ingress or Pod that uses it, and reference it by name (`secretName: example-tls`). Everything below covers generating test certificates, inspecting the Secret, the full YAML and Terraform versions, and the common mistakes. To wire the Secret into an Ingress and serve HTTPS, see [Kubernetes Ingress TLS: Configure HTTPS With a TLS Secret](/how-to-configure-ingress-tls-ssl-certificates-in-kubernetes/).

## What a TLS Secret is

A **Secret** holds a small amount of sensitive data (tokens, keys, passwords) so you do not embed it in Pod specs or container images. Secrets can be managed and audited separately from workload manifests.

**ConfigMaps** hold non-secret configuration; **Secrets** are intended for confidential data. Kubernetes defines several built-in Secret types. The **`kubernetes.io/tls`** type stores a **TLS certificate** and **private key**, typically for **Ingress** TLS termination or for mounting into an application that speaks TLS directly.

This guide shows how to:

1. Generate a **self-signed** certificate for labs (production should use a **public CA**, internal PKI, or automation such as **[cert-manager](https://cert-manager.io/)**).
2. Create a TLS Secret with **`kubectl`**, declarative **YAML** (`stringData` or `data`), and **Terraform**.
3. Reference the Secret from an **Ingress** and avoid common **base64** mistakes.

For the `kubernetes.io/tls` type, the API server only checks that both `tls.crt` and `tls.key` keys are present. It does not check that the certificate and key match or form a valid chain; bad material usually shows up when the Ingress controller or your app loads the cert. `kubectl create secret tls` is stricter: it refuses a key that does not match the certificate (see [Operations and troubleshooting](#operations-and-troubleshooting)).

## Prerequisites

- A running cluster and **`kubectl`** configured (`kubectl cluster-info`).
- **`openssl`** for the examples that generate local test keys.

## Generate test certificate and key (OpenSSL)

For learning, you can create a self-signed certificate. In production, keep private keys off shared laptops, use short-lived certs where possible, and rotate on compromise.

### Interactive (prompts for DN)

```sh
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout example.key -out example.crt
```

### Non-interactive with subject (Common Name)

```sh
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout example.key -out example.crt \
  -subj "/CN=app.example.com/O=Demo"
```

Modern clients and **Ingress** controllers often require **Subject Alternative Names (SANs)**. A minimal self-signed cert with SAN:

```sh
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout example.key -out example.crt \
  -subj "/CN=app.example.com" \
  -addext "subjectAltName=DNS:app.example.com"
```

`-addext` is available in OpenSSL 1.1.1 and later. On an older build, use a small config file with `[ v3_req ]` and `subjectAltName` instead.

You will pass **`example.crt`** (certificate) and **`example.key`** (private key) into the Secret. **Never commit real keys** to public Git repositories.

## Create a TLS Secret with kubectl

The TLS pair must exist on disk first.

```sh
kubectl create secret tls example-tls \
  --cert=example.crt \
  --key=example.key \
  --namespace=default
```

Verify:

```sh
kubectl get secret example-tls -o wide
```

```text
NAME          TYPE                DATA   AGE
example-tls   kubernetes.io/tls   2      0s
```

**`TYPE`** is `kubernetes.io/tls` and **`DATA`** is `2` (`tls.crt` and `tls.key`). `kubectl describe` shows the keys and their sizes without printing the values:

```sh
kubectl describe secret example-tls
```

```text
Name:         example-tls
Namespace:    default
Labels:       <none>
Annotations:  <none>

Type:  kubernetes.io/tls

Data
====
tls.crt:  1123 bytes
tls.key:  1704 bytes
```

Inspect the full object (values in `data` are base64-encoded on output; truncated here):

```sh
kubectl get secret example-tls -o yaml
```

```yaml
apiVersion: v1
data:
  tls.crt: LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCk1JSURFRENDQWZpZ0F3SUJBZ0lV...
  tls.key: LS0tLS1CRUdJTiBQUklWQVRFIEtFWS0tLS0tCk1JSUV2UUlCQURBTkJna3Foa2lH...
kind: Secret
metadata:
  name: example-tls
  namespace: default
type: kubernetes.io/tls
```

Remove:

```sh
kubectl delete secret example-tls
```

## Create the same Secret from YAML

You can use **`kubectl apply -f`** or **`kubectl create -f`**.

### Prefer `stringData` (PEM pasted as plain text)

Kubernetes encodes **`stringData`** to **`data`** for you. **Include the full PEM**, including the **`BEGIN`** / **`END`** lines—those lines are part of the standard PEM format.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: example-tls
  namespace: default
type: kubernetes.io/tls
stringData:
  tls.crt: |
    -----BEGIN CERTIFICATE-----
    ... paste certificate PEM here ...
    -----END CERTIFICATE-----
  tls.key: |
    -----BEGIN PRIVATE KEY-----
    ... paste private key PEM here ...
    -----END PRIVATE KEY-----
```

Apply:

```sh
kubectl apply -f tls-secret.yaml
```

**Git / security:** If you version this file, use a **private** repo, **SOPS**, **Sealed Secrets**, **External Secrets**, or sync from a vault—never store production keys in cleartext in shared revision control.

### Using `data` (base64-encoded PEM)

The **`data`** map must contain **base64-encoded** bytes of the **entire PEM file** (again including `BEGIN`/`END` lines). The easiest way to get a correct manifest is to let `kubectl` write it without touching the cluster:

```sh
kubectl create secret tls example-tls \
  --cert=example.crt --key=example.key --dry-run=client -o yaml > tls-secret.yaml
```

That produces a valid manifest with **`data`** populated; you can save and edit it. To encode manually:

```sh
base64 -w0 < example.crt   # GNU coreutils; on macOS: base64 -i example.crt | tr -d '\n'
base64 -w0 < example.key
```

Paste each output as a **single line** under `tls.crt` and `tls.key` in `data:`.

**Correction vs. older tutorials:** Kubernetes TLS Secrets store **PEM** material (as base64 in `data`). You do **not** strip the `-----BEGIN CERTIFICATE-----` / `-----END CERTIFICATE-----` lines, and you are **not** switching to “raw DER only” unless your material is actually DER.

## Use the Secret on an Ingress

An **Ingress** references the TLS secret by name in its `tls` block:

```yaml
spec:
  tls:
    - hosts:
        - app.example.com
      secretName: example-tls
```

The host in `tls.hosts` must also appear in the Ingress `rules`, and the Secret must live in the Ingress's namespace. The full walkthrough, with a working Ingress, controller install, and `curl`/`openssl` checks, is in [Kubernetes Ingress TLS: Configure HTTPS With a TLS Secret](/how-to-configure-ingress-tls-ssl-certificates-in-kubernetes/).

For production **Let's Encrypt**-style automation on Kubernetes, **cert-manager** usually creates and renews these Secrets for you—see [Kubernetes TLS Security Hardening Guide (Traefik & Nginx)](/kubernetes-tls-security-hardening-guide-traefik-nginx/) for related patterns.

## Create the TLS Secret with Terraform

In the **`hashicorp/kubernetes`** provider, the **`data`** argument takes **plain** strings and the provider base64-encodes them for you. Pass the PEM files with **`file()`**:

```hcl
terraform {
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 3.0"
    }
  }
}

provider "kubernetes" {
  config_path = "~/.kube/config"
}

resource "kubernetes_secret_v1" "example_tls" {
  metadata {
    name      = "example-tls"
    namespace = "default"
  }

  type = "kubernetes.io/tls"

  data = {
    "tls.crt" = file("${path.module}/example.crt")
    "tls.key" = file("${path.module}/example.key")
  }
}
```

**Notes:**

- Use **`type = "kubernetes.io/tls"`** (not a shortened alias) for clarity.
- **Do not** wrap the files in **`filebase64()`** or **`base64encode()`** inside **`data`**. That encodes them twice: the API accepts the Secret, but `tls.crt` then decodes to base64 text instead of a PEM certificate, and the controller cannot load it. If you already have base64 strings, put them in **`binary_data`** instead.
- **`kubernetes_secret_v1`** is the current resource name; the older **`kubernetes_secret`** still exists and takes the same arguments.
- The private key ends up in Terraform state in plain text. Protect the state backend accordingly.
- Point **`provider "kubernetes"`** at the right kubeconfig or in-cluster credentials for your environment.

## Operations and troubleshooting

| Topic                                  | Guidance                                                                                                                                           |
| -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Wrong namespace**                    | TLS Secrets are namespaced. Create the Secret in the **same namespace** as the Ingress (or the workload that mounts it).                           |
| **Certificate mismatch**               | `tls.crt` must match the **private key** in `tls.key`; hostname/SAN should match URLs clients use.                                                 |
| **`kubectl create secret tls` errors** | Check file paths. `error: tls: private key does not match public key` means the key belongs to a different certificate.                            |
| **`data[tls.key]: Required value`**    | A YAML Secret of type `kubernetes.io/tls` must contain both `tls.crt` and `tls.key`.                                                               |
| **Rotation**                           | Update cert/key and **replace** the Secret (same name) or create a new Secret and switch **`secretName`**, then roll Ingress/controller if needed. |
| **Immutability**                       | You can mark Secrets immutable for drift prevention (separate from TLS type); rotation then requires a name or version bump strategy.              |

To replace an existing Secret in place from new files, render it with `--dry-run=client` and apply:

```sh
kubectl create secret tls example-tls --cert=example.crt --key=example.key \
  --dry-run=client -o yaml | kubectl apply -f -
```

Decode what is stored (local shell only, handle with care):

```sh
kubectl get secret example-tls -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -subject -dates
```

```text
subject=CN=app.example.com
notBefore=Dec 21 15:33:09 2026 GMT
notAfter=Dec 21 15:33:09 2027 GMT
```

## Related content

- [Kubernetes Ingress TLS: Configure HTTPS With a TLS Secret](/how-to-configure-ingress-tls-ssl-certificates-in-kubernetes/)
- [Kubernetes TLS Security Hardening Guide (Traefik & Nginx)](/kubernetes-tls-security-hardening-guide-traefik-nginx/)
- [Creating and Managing Secrets in Kubernetes](/creating-and-managing-secrets-in-kubernetes/)
- [Getting started with Kubernetes – Kubernetes components](/getting-started-with-kubernetes-kubernetes-components/)
- [Manage Secrets in GCP Secret Manager Using Terraform](/how-to-create-and-manage-secrets-in-gcp-secret-manager-using-terraform/)
- [Kubernetes TLS Secrets documentation](https://kubernetes.io/docs/concepts/configuration/secret/#tls-secrets)

## Conclusion

**`kubernetes.io/tls`** Secrets bundle **`tls.crt`** and **`tls.key`** for Ingress and workloads. The fastest paths are **`kubectl create secret tls`** or YAML with **`stringData`** and full PEM blocks. In Terraform, pass the PEM files to **`data`** with **`file()`** and let the provider do the encoding. For production clusters, pair this knowledge with **cert-manager** or your PKI so issuance and renewal stay automated.
