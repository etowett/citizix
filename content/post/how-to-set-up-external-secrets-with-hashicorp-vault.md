---
title: "How to Set Up External Secrets Operator With HashiCorp Vault"
description: "Sync HashiCorp Vault secrets into Kubernetes with External Secrets Operator: Vault Kubernetes auth, a ClusterSecretStore, ExternalSecret, refresh and fixes."
author: Eutychus Towett
type: post
date: 2026-12-21T15:43:46+00:00
url: /how-to-set-up-external-secrets-with-hashicorp-vault/
categories:
  - Kubernetes
  - Security
tags:
  - external-secrets
  - hashicorp-vault
  - vault
  - kubernetes
  - helm
draft: false
---
To sync secrets from HashiCorp Vault into Kubernetes with the External Secrets Operator (ESO), you need four things:

1. ESO installed in the cluster (one Helm chart).
2. A Vault KV v2 secret, a read policy for it, and a Vault **Kubernetes auth role** bound to the ESO service account.
3. A `ClusterSecretStore` (or a namespaced `SecretStore`) that tells ESO where Vault is and how to log in.
4. An `ExternalSecret` per application that names the Vault keys to copy into a Kubernetes Secret, and how often to re-read them.

ESO then keeps the Kubernetes Secret in step with Vault: change the value in Vault and the Secret follows within `refreshInterval`.

The External Secrets Operator is a Kubernetes controller that copies secrets from external sources, such as HashiCorp Vault, AWS Secrets Manager or Google Cloud Secret Manager, into ordinary Kubernetes Secrets. It watches custom resources called `ExternalSecret`s, which describe what to fetch and where to store it, then reads the values from the provider and creates or updates the Secrets. Applications keep using `envFrom` and `secretKeyRef` as usual and never talk to Vault themselves.

Everything below was run on a single-node [kind](https://kind.sigs.k8s.io/) cluster (Kubernetes 1.37) with **ESO 3.0.0** (Helm chart `external-secrets` 3.0.0) and the Vault Helm chart **0.35.0** (Vault **2.2.2**). All the output shown is real.

If you are deciding between ESO and the Vault Agent Injector, or need a production Vault cluster with TLS, Raft and auto-unseal, read [HashiCorp Vault on Kubernetes: Production HA Setup Guide](/hashicorp-vault-kubernetes-production-guide/) first. This post goes deeper on the ESO side.

## What you need

- A Kubernetes cluster and `kubectl` access with cluster-admin rights.
- [Helm](https://helm.sh/) 3 or later.
- A Vault server the cluster can reach, and a token that can enable auth methods and write policies. For a test cluster, the dev-mode Vault in the next section is enough.

## Install External Secrets Operator

Add the chart repository and install ESO into its own namespace:

```bash
helm repo add external-secrets https://charts.external-secrets.io
helm repo update
helm install external-secrets external-secrets/external-secrets \
  -n external-secrets --create-namespace --wait
```

The chart installs the CRDs too. Three pods should be running:

```bash
kubectl -n external-secrets get pods
```

```text
NAME                                                READY   STATUS    RESTARTS   AGE
external-secrets-cert-controller-6cc45c7474-k4cxb   1/1     Running   0          5m27s
external-secrets-d6bcdd795-fwvlr                    1/1     Running   0          5m27s
external-secrets-webhook-64c79b7655-8pdgc           1/1     Running   0          5m27s
```

If you manage releases with [Helmfile](https://github.com/helmfile/helmfile), the equivalent `helmfile.yaml` is:

```yaml
repositories:
  - name: external-secrets
    url: https://charts.external-secrets.io

releases:
  - name: external-secrets
    namespace: external-secrets
    createNamespace: true
    chart: external-secrets/external-secrets
    version: "3.0.0"
```

Then run `helmfile sync`.

### Check the API version

ESO's resources are served as `external-secrets.io/v1`. Older tutorials (including the first version of this post) use `external-secrets.io/v1beta1`, which ESO 3.0 no longer serves at all. Check what your installed CRDs accept:

```bash
kubectl get crd externalsecrets.external-secrets.io clustersecretstores.external-secrets.io \
  -o jsonpath='{range .items[*]}{.metadata.name}{": "}{.spec.versions[*].name}{"\n"}{end}'
```

```text
externalsecrets.external-secrets.io: v1
clustersecretstores.external-secrets.io: v1
```

Applying an old `v1beta1` manifest fails with:

```text
error: resource mapping not found for name: "myapp-database" namespace: "myapp" from "STDIN": no matches for kind "ExternalSecret" in version "external-secrets.io/v1beta1"
ensure CRDs are installed first
```

Change the `apiVersion` to `external-secrets.io/v1`; the fields used in this post are the same.

## Set up Vault

To follow along on a test cluster, run Vault in dev mode. It starts unsealed, keeps everything in memory and uses the root token `root`, so **never use dev mode in production**:

```bash
helm repo add hashicorp https://helm.releases.hashicorp.com
helm install vault hashicorp/vault -n vault --create-namespace \
  --set server.dev.enabled=true \
  --set server.dev.devRootToken=root \
  --set injector.enabled=false --wait
```

For a real cluster, install Vault as described in the [production guide](/hashicorp-vault-kubernetes-production-guide/), then initialize and unseal it. The rest of this post works the same way against either.

Run the `vault` commands below from a shell in the Vault pod (`kubectl -n vault exec -it vault-0 -- sh`), logged in with a token that can manage auth methods and policies. In dev mode, `export VAULT_TOKEN=root`.

### Store a secret in KV v2

We keep application secrets in a KV version 2 engine. Enable one at `kv/` and write a secret for the app:

```bash
vault secrets enable -path=kv kv-v2

vault kv put kv/myapp/database \
  username=myapp \
  password=s3cr3t-v1 \
  host=postgres.db.svc
```

```text
Success! Enabled the kv-v2 secrets engine at: kv/
===== Secret Path =====
kv/data/myapp/database

======= Metadata =======
Key                Value
---                -----
created_time       2026-12-21T15:39:54.443377119Z
custom_metadata    <nil>
deletion_time      n/a
destroyed          false
version            1
```

Note the **Secret Path** line: the CLI writes to `kv/myapp/database`, but the API path is `kv/data/myapp/database`. KV v2 inserts `data/` (and `metadata/` for versions and listing). That matters for policies, below.

To organize secrets per environment, use prefixes such as `kv/stage/...` and `kv/prod/...`, and list them with `vault kv list kv/stage`.

### Write a read-only policy

ESO only needs to read. Write the policy against the **API** paths, with `data/` in them:

```bash
vault policy write external-secrets - <<EOF
path "kv/data/*" {
  capabilities = ["read"]
}
path "kv/metadata/*" {
  capabilities = ["read", "list"]
}
EOF
```

The `metadata` rule is only needed if you use `dataFrom.find` to search for secrets by name or tag. Narrow `kv/data/*` to a prefix such as `kv/data/myapp/*` when one store serves only one team.

### Enable Kubernetes auth and bind a role to ESO

The first version of this post gave ESO a long-lived Vault token stored in a Kubernetes Secret. That works, but the token has to be created, stored and rotated by hand. The Kubernetes auth method is better: ESO presents a short-lived service account token, Vault checks it with the Kubernetes API, and hands back a Vault token with the policy attached.

```bash
vault auth enable kubernetes
vault write auth/kubernetes/config \
  kubernetes_host=https://kubernetes.default.svc:443
```

When Vault runs in the same cluster, that is all the configuration it needs: it reviews tokens with its own service account, and the Vault chart grants it the `system:auth-delegator` role for that. For a Vault outside the cluster, also set `kubernetes_ca_cert` and `token_reviewer_jwt`.

Now bind a role to the `external-secrets` service account that the Helm chart created in the `external-secrets` namespace:

```bash
vault write auth/kubernetes/role/external-secrets \
  bound_service_account_names=external-secrets \
  bound_service_account_namespaces=external-secrets \
  policies=external-secrets \
  audience=vault \
  ttl=1h
```

`audience=vault` makes Vault accept only tokens issued for the audience `vault`, so a token minted for the Kubernetes API or another service cannot be replayed against Vault. The store below asks for exactly that audience.

## Create a ClusterSecretStore

A `ClusterSecretStore` is cluster-scoped, so `ExternalSecret`s in any namespace can use it. Save this as `cluster-secret-store.yaml`:

```yaml
apiVersion: external-secrets.io/v1
kind: ClusterSecretStore
metadata:
  name: vault-backend
spec:
  provider:
    vault:
      server: http://vault.vault.svc:8200
      path: kv
      version: v2
      auth:
        kubernetes:
          mountPath: kubernetes
          role: external-secrets
          serviceAccountRef:
            name: external-secrets
            namespace: external-secrets
            audiences:
              - vault
```

- `path: kv` is the KV mount, **without** `data/`, and `version: v2` tells ESO to add it.
- `serviceAccountRef` makes ESO request a token for that service account with the `vault` audience on every login.
- With a TLS-enabled Vault, use `https://` and add a `caProvider` (or `caBundle`) pointing at the Vault CA, as the [production guide](/hashicorp-vault-kubernetes-production-guide/) does.

```bash
kubectl apply -f cluster-secret-store.yaml
kubectl get clustersecretstore
```

```text
NAME            AGE   STATUS   CAPABILITIES   READY
vault-backend   5s    Valid    ReadWrite      True
```

`Valid` means ESO logged in to Vault successfully. If it says anything else, jump to [Troubleshooting](#troubleshooting).

Because any namespace can use a `ClusterSecretStore`, and its role can read all of `kv/`, limit who can reference it with `conditions`:

```yaml
spec:
  conditions:
    - namespaces:
        - myapp
        - payments
  provider:
    # ...
```

`namespaceSelector` (by label) and `namespaceRegexes` work too. An `ExternalSecret` in any other namespace fails with `using cluster store "vault-backend" is not allowed from namespace "...": denied by spec.condition`.

### Or a namespaced SecretStore

A `SecretStore` lives in one namespace and is used only by `ExternalSecret`s in that namespace. It is the better fit when each team should log in with its own identity and policy. Create a service account and a Vault role for the app:

```bash
kubectl create namespace myapp
kubectl -n myapp create serviceaccount myapp
```

```bash
vault policy write myapp-read - <<EOF
path "kv/data/myapp/*" {
  capabilities = ["read"]
}
EOF

vault write auth/kubernetes/role/myapp \
  bound_service_account_names=myapp \
  bound_service_account_namespaces=myapp \
  policies=myapp-read \
  audience=vault \
  ttl=1h
```

```yaml
apiVersion: external-secrets.io/v1
kind: SecretStore
metadata:
  name: vault
  namespace: myapp
spec:
  provider:
    vault:
      server: http://vault.vault.svc:8200
      path: kv
      version: v2
      auth:
        kubernetes:
          mountPath: kubernetes
          role: myapp
          serviceAccountRef:
            name: myapp
            audiences:
              - vault
```

`serviceAccountRef` has no `namespace` here; it is always the store's own namespace. Reference it from an `ExternalSecret` with `kind: SecretStore` and `name: vault`. The rest of this post uses the `ClusterSecretStore`.

## Sync a Vault secret with an ExternalSecret

Create the app namespace if you skipped the previous section (`kubectl create namespace myapp`), then save this as `external-secret.yaml`:

```yaml
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: myapp-database
  namespace: myapp
spec:
  refreshInterval: 1m
  secretStoreRef:
    name: vault-backend
    kind: ClusterSecretStore
  target:
    name: myapp-database
    creationPolicy: Owner
  data:
    - secretKey: DB_USER
      remoteRef:
        key: myapp/database
        property: username
    - secretKey: DB_PASSWORD
      remoteRef:
        key: myapp/database
        property: password
```

- `remoteRef.key` is the path inside the mount (`myapp/database`), not `kv/data/myapp/database`.
- `property` picks one field of the Vault secret; `secretKey` is the key it gets in the Kubernetes Secret.
- `creationPolicy: Owner` makes the `ExternalSecret` own the Secret, so deleting the `ExternalSecret` deletes the Secret too.
- `refreshInterval: 1m` is short so you can watch it work; an hour is a sensible production value.

```bash
kubectl apply -f external-secret.yaml
kubectl -n myapp get externalsecret
```

```text
NAME             STORETYPE            STORE           REFRESH INTERVAL   STATUS         READY   LAST SYNC
myapp-database   ClusterSecretStore   vault-backend   1m                 SecretSynced   True    8s
```

`SecretSynced` means the Secret exists and matches Vault. Decode a value to confirm:

```bash
kubectl -n myapp get secret myapp-database -o jsonpath='{.data.DB_PASSWORD}' | base64 -d
```

```text
s3cr3t-v1
```

Use it in a Deployment like any other Secret:

```yaml
envFrom:
  - secretRef:
      name: myapp-database
```

### Copy every field with dataFrom

To copy all the fields of a Vault secret without listing them, use `dataFrom.extract`:

```yaml
spec:
  dataFrom:
    - extract:
        key: myapp/database
```

Each Vault field becomes a key of the same name:

```bash
kubectl -n myapp get secret myapp-all -o json | jq '.data | map_values(@base64d)'
```

```json
{
  "host": "postgres.db.svc",
  "password": "s3cr3t-v3",
  "username": "myapp"
}
```

## Rotate a secret and watch the refresh

Change the password in Vault:

```bash
vault kv put kv/myapp/database \
  username=myapp \
  password=s3cr3t-v2 \
  host=postgres.db.svc
```

Then poll the Kubernetes Secret. This loop ran right after the `vault kv put` at 15:40:19:

```bash
while true; do
  echo "$(date -u +%T) $(kubectl -n myapp get secret myapp-database \
    -o jsonpath='{.data.DB_PASSWORD}' | base64 -d)"
  sleep 5
done
```

```text
15:40:19 s3cr3t-v1
15:40:24 s3cr3t-v1
...
15:41:04 s3cr3t-v1
15:41:10 s3cr3t-v2
```

The Secret picked up the new value at the next refresh, a minute after the previous sync. The events show it:

```bash
kubectl -n myapp get events --field-selector involvedObject.name=myapp-database
```

```text
LAST SEEN   TYPE     REASON    OBJECT                          MESSAGE
63s         Normal   Created   externalsecret/myapp-database   secret created
3s          Normal   Updated   externalsecret/myapp-database   secret updated
```

Two things to know about refreshes:

- To sync **now** instead of waiting, change any annotation on the `ExternalSecret`:

  ```bash
  kubectl -n myapp annotate externalsecret myapp-database force-sync=$(date +%s) --overwrite
  ```

- Updating a Secret does not restart pods. Environment variables are read once at start-up, so roll the Deployment after a rotation (`kubectl rollout restart`), or use a tool such as [Reloader](https://github.com/stakater/Reloader) that restarts pods when a Secret changes. Secrets mounted as volumes are updated in place after a short delay.

`spec.refreshPolicy` changes the behaviour: `Periodic` (sync every `refreshInterval`), `OnChange` (sync only when the `ExternalSecret` itself changes) or `CreatedOnce` (create the Secret and never update it).

## Build values with a template

Applications often want one connection string rather than separate fields. `target.template` builds the Secret's keys from the fetched values with Go templates:

```yaml
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: myapp-dsn
  namespace: myapp
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: vault-backend
    kind: ClusterSecretStore
  target:
    name: myapp-dsn
    template:
      engineVersion: v2
      data:
        DATABASE_URL: "postgres://{{ .username }}:{{ .password }}@{{ .host }}:5432/myapp"
  dataFrom:
    - extract:
        key: myapp/database
```

```bash
kubectl -n myapp get secret myapp-dsn -o jsonpath='{.data.DATABASE_URL}' | base64 -d
```

```text
postgres://myapp:s3cr3t-v3@postgres.db.svc:5432/myapp
```

With a template, the Secret contains only the keys the template defines, not the raw fields.

## Push a Kubernetes Secret to Vault with PushSecret

ESO also works in the other direction: a `PushSecret` writes a Kubernetes Secret into Vault, which is handy for values generated inside the cluster. It is still `v1alpha1`, and the store's Vault policy needs write access to the target path:

```bash
vault policy write external-secrets - <<EOF
path "kv/data/*" {
  capabilities = ["read"]
}
path "kv/metadata/*" {
  capabilities = ["read", "list"]
}
path "kv/data/generated/*" {
  capabilities = ["create", "read", "update", "delete"]
}
path "kv/metadata/generated/*" {
  capabilities = ["create", "read", "update", "delete", "list"]
}
EOF
```

```yaml
apiVersion: external-secrets.io/v1alpha1
kind: PushSecret
metadata:
  name: push-api-key
  namespace: myapp
spec:
  refreshInterval: 1h
  deletionPolicy: Delete
  secretStoreRefs:
    - name: vault-backend
      kind: ClusterSecretStore
  selector:
    secret:
      name: api-key
  data:
    - match:
        secretKey: key
        remoteRef:
          remoteKey: generated/myapp-api-key
          property: key
```

```bash
kubectl -n myapp create secret generic api-key --from-literal=key=generated-in-cluster-123
kubectl apply -f push-secret.yaml
kubectl -n myapp get pushsecret
vault kv get kv/generated/myapp-api-key
```

```text
NAME           AGE   STATUS   LAST SYNC
push-api-key   6s    Synced   6s

========= Secret Path =========
kv/data/generated/myapp-api-key
...
custom_metadata    map[managed-by:external-secrets]
...
=== Data ===
Key    Value
---    -----
key    generated-in-cluster-123
```

`deletionPolicy: Delete` removes the Vault secret when the `PushSecret` is deleted. Keep write access limited to a dedicated prefix such as `generated/`.

## Troubleshooting

Start with the status columns, then the events, then the controller log, which has the full Vault error:

```bash
kubectl get clustersecretstore
kubectl -n myapp get externalsecret
kubectl -n myapp describe externalsecret myapp-database
kubectl -n external-secrets logs deploy/external-secrets | grep myapp-database
```

The events are short (`could not get secret data from provider`, `unable to create client`); the reason is in the log. All of the errors below were reproduced on the test cluster.

### Store shows InvalidProviderConfig

The store could not log in to Vault. `kubectl describe` shows only `unable to create client`; the controller log shows Vault's answer.

**Audience mismatch.** The role has `audience=vault`, but the store does not request it (no `audiences` under `serviceAccountRef`):

```text
could not get provider client: unable to log in to auth method: unable to log in with Kubernetes auth: Error making API request.

URL: PUT http://vault.vault.svc:8200/v1/auth/kubernetes/login
Code: 403. Errors:

* invalid audience (aud) claim: audience claim does not match any expected audience
```

Add `audiences: [vault]` to the store, or match the role's `audience` to what the store sends.

**Wrong role name.** `role:` in the store does not exist in Vault (here a typo, `external-secret`):

```text
Code: 400. Errors:

* invalid role name "external-secret"
```

Check with `vault list auth/kubernetes/role`, and check `mountPath` if Kubernetes auth is mounted somewhere other than `kubernetes/`.

**Service account not bound to the role.** The store logs in as a service account that is not in the role's `bound_service_account_names` (or its namespace is not in `bound_service_account_namespaces`):

```text
Code: 403. Errors:

* service account name not authorized
```

Read the role with `vault read auth/kubernetes/role/<name>` and compare it with `serviceAccountRef`.

### ExternalSecret shows SecretSyncedError

The store is fine but this secret could not be read. If the Secret already existed, ESO leaves the last good value in place and keeps retrying.

**Policy is missing `data/`.** A KV v2 policy written as `path "kv/myapp/*"` matches nothing, because the API path is `kv/data/myapp/...`:

```text
error processing spec.data[0] (key: myapp/database), err: cannot read secret data from Vault: Error making API request.

URL: GET http://vault.vault.svc:8200/v1/kv/data/myapp/database
Code: 403. Errors:

* 1 error occurred:
	* permission denied
```

Fix the policy to `path "kv/data/myapp/*"`. The `URL:` line shows the exact path ESO asked for.

**Secret does not exist.** Either the key is wrong, or the mount is set up wrong in the store:

```text
error processing spec.data[0] (key: myapp/does-not-exist), err: Secret does not exist
```

You get the same error when the store has `path: kv/data` instead of `path: kv`: the store still shows `Valid` (it only tests the login), but every read fails. In the store, set `path` to the mount name and `version: v2`, and in `remoteRef.key` give the path inside the mount. ESO does tolerate a key written as `kv/data/myapp/database` (it strips the mount and `data/`), but keep keys relative to the mount so they read the same as the `vault kv` commands.

**Wrong property.** The field does not exist in the Vault secret (here `pasword`):

```text
error processing spec.data[1] (key: myapp/database), err: cannot find secret data for key: "pasword"
```

Compare with `vault kv get kv/myapp/database`.

**Store not allowed from this namespace.** The `ClusterSecretStore` has `conditions` that do not include the `ExternalSecret`'s namespace:

```text
error processing spec.data[0] (key: myapp/database), err: using cluster store "restricted" is not allowed from namespace "myapp": denied by spec.condition
```

## Conclusion

With ESO and the Vault Kubernetes auth method, no Vault token is ever stored in the cluster: ESO logs in with a short-lived service account token, reads only what its policy allows, and keeps Kubernetes Secrets current on the `refreshInterval` you choose. Applications see ordinary Secrets and need no Vault client.

## Related content

- [HashiCorp Vault on Kubernetes: Production HA Setup Guide](/hashicorp-vault-kubernetes-production-guide/)
- [How to install and set up HashiCorp Vault in Linux](/how-to-install-and-set-up-hashicorp-vault-in-linux/)
- [How to use External Secrets with AWS Secrets Manager](/how-to-use-external-secrets-with-aws-secrets-manager/)
- [How to use External Secrets with GCP Secrets Manager](/how-to-use-external-secrets-with-gcp-secrets-manager/)
- [Creating and managing secrets in Kubernetes](/creating-and-managing-secrets-in-kubernetes/)
