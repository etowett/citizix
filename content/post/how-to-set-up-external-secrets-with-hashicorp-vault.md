---
title: "How to Set Up External Secrets With Hashicorp Vault"
description: "External Secrets with HashiCorp Vault syncs secrets into Kubernetes. Install the operator via Helm or Helmfile, set up Vault, and create ExternalSecret CRDs."
date: 2024-06-04T07:51:48+03:00
url: /how-to-set-up-external-secrets-with-hashicorp-vault/
draft: true
---

is a Kubernetes controller that enables the synchronisation of secrets from external sources, such as HashiCorp Vault, AWS Secrets Manager or Google Cloud Secret Manager, into Kubernetes clusters. It monitors the cluster for the presence of custom resource definitions (CRDs) called ExternalSecrets. These CRDs contain metadata describing how the Secrets should be retrieved from the external source and stored in Kubernetes Secrets. The operator reads the configuration, retrieves the appropriate Secrets from the external source and creates Kubernetes Secrets containing these Secrets.

```sh
helm repo add external-secrets https://charts.external-secrets.io
helm repo update
helm install external-secrets external-secrets/external-secrets
```

Or using `helmfile.yaml`

```yml
helmDefaults:
  createNamespace: true
  timeout: 300
  wait: false

repositories:
  - name: external-secrets
    url: https://charts.external-secrets.io

releases:
  - name: external-secrets
    namespace: external-secrets
    chart: external-secrets/external-secrets
    version: "v0.9.19"
    set:
      - name: installCRDs
        value: true
```

Then sync

```yml
helmfile sync
```

Ensure pods are running

```sh
k get po -n external-secrets
```

## Set up vault

Install

`helmfile.yml`

```yml
helmDefaults:
  createNamespace: true
  timeout: 300
  wait: false

repositories:
  - name: hashicorp
    url: https://helm.releases.hashicorp.com

releases:
  - name: vault
    namespace: vault
    chart: hashicorp/vault
    version: "0.28.0"
    values:
      - ./values.yml
```

Values.yml

```yml
server:
  enabled: true
  resources:
    requests:
      memory: 256Mi
      cpu: 200m
    limits:
      memory: 4Gi
      cpu: 4000m

  dataStorage:
    enabled: true

  standalone:
    enabled: true

  ingress:
    enabled: true
    annotations:
      cert-manager.io/cluster-issuer: letsencrypt-prod-issuer
    ingressClassName: nginx
    pathType: ImplementationSpecific
    hosts:
      - host: vault.smsleopard.com
        paths:
          - /
    tls:
      - secretName: vault-tls
        hosts:
          - vault.smsleopard.com

ui:
  enabled: true
```

```sh
helmfile template

helmfile sync
```

Vault will have to be initialized before being used.

Exec into the container, won't start before we initialize

```sh
k get po -n vault

k exec -n vault -it vault-0 -- sh
```

Init operator

```sh
vault operator init
```

Example

```sh
$ k exec -n vault -it vault-0 -- sh

$ vault operator init
Unseal Key 1: <token1>
Unseal Key 2: <token2>
Unseal Key 3: <token3>
Unseal Key 4: <token4>
Unseal Key 5: <token5>

Initial Root Token: <root-token>
```

You will need to unseal before the service can start and you can use
Before doing any operation, you will need to unseal with at least 3 tokens and login with the root token:

```sh
vault operator unseal <token1>
vault operator unseal <token2>
vault operator unseal <token3>

vault login <root-secret>
```

Confirm

```sh
$ vault status

Key             Value
---             -----
...
Initialized     true
Sealed          false
...
```

We do use key-value vaults, enable kv version 2 using this command:

```sh
$ vault secrets enable -version=2 kv

Success! Enabled the kv secrets engine at: kv/
```

## Working with secrets

Creating secrets

```sh
vault kv put kv/<namespace>/name \
    key1=value1 \
    key2=value2

# e.g.
vault kv put kv/stage/backend-db-credentials \
    db-url="jdbc:postgresql://postgres-app.postgres:5432/stage_backend" \
    db-user=stage_backend \
    db-password=xxxx
```

Listing keys

```sh
vault kv list kv/stage
vault kv list kv/prod
vault kv list kv/infra
```

Getting secrets

```sh
vault kv get kv/stage/backend-db-credentials
```

## Working with ESO

Creating a readonly policy - used by external secrets to get credentials in the cluster

```sh
vault policy write external-secret-policy -<<EOF
path "*" {
  capabilities = ["read"]
}
EOF
```

Assign the policy to the ESO by creating an authentication token with the necessary permissions using the command below:

```sh
$ vault token create -policy="external-secret-policy"

token                hvs.REDACTED
token_accessor       qH6KCHObZ8sTYKlL7DK4dapG
```

Creating a Cluster Secret Store

```sh
kubectl create secret generic vault-token \
    -n external-secrets \
    --from-literal=token=hvs.REDACTED
```

Create cluster secret store

```sh
cat << EOF | kubectl apply -f -
apiVersion: external-secrets.io/v1beta1
kind: ClusterSecretStore
metadata:
  name: vault-backend
spec:
  provider:
    vault:
      server: http://vault.vault:8200
      path: kv
      version: v2
      auth:
        tokenSecretRef:
          name: vault-token
          key: token
          namespace: external-secrets
EOF
```

You can also create a `SecretStore` if you only care about a single namespace

As we can see, the store was successfully created. Let’s see if it works properly:

```sh
k get secretstore -n external-secret-test
```

Ref:

- https://b-nova.com/en/home/content/protect-your-crown-jewels-with-external-secrets-operator-in-k8s/
- https://blog.container-solutions.com/tutorialexternal-secrets-with-hashicorp-vault
- https://earthly.dev/blog/eso-with-hashicorp-vault/
