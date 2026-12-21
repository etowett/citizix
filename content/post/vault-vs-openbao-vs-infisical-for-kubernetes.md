---
title: "Vault vs OpenBao vs Infisical for Kubernetes Secrets"
description: "Compare Vault, OpenBao and Infisical for Kubernetes secrets. Follow one database password through workload authentication, rotation, recovery and an ESO sync."
author: Eutychus Towett
type: post
date: 2026-12-21T17:15:16+00:00
url: /vault-vs-openbao-vs-infisical-for-kubernetes/
image: /og-default.png
categories:
  - Kubernetes
  - Security
tags:
  - kubernetes
  - hashicorp-vault
  - openbao
  - infisical
  - external-secrets
draft: false
---

If you already run Vault and regularly restore it from backup, I would keep it. For a new Kubernetes cluster where you want an open source manager with Vault-style policies, I would start with OpenBao. If application teams spend most of their time managing different values for development, staging and production, I would try Infisical first.

Here is how I would check that choice. Take one application, change its database password and see how long it takes a new connection to succeed. Then repeat the exercise after restoring the secrets manager. Those two tests tell you who needs access, what has to restart and what you need to keep outside the cluster.

## Compare the same application on all three backends

Suppose we have an orders API in the `orders` namespace. It reads `DB_PASSWORD` from a Kubernetes Secret called `orders-db` when the container starts. We want to change where we manage that password without changing the application.

For this comparison we will use a stored password. Issuing a new database user with a short lease for each workload is a different requirement. If that is your goal, test the database plugin, renewal and revocation with your connection pool before choosing a backend.

| Decision | HashiCorp Vault | OpenBao | Infisical |
|---|---|---|---|
| Where does the team edit the value? | A key in a KV secrets engine | A key in a KV secrets engine | A secret in a project, environment and folder |
| What authorizes the reader? | Kubernetes auth role and a path policy | Kubernetes auth role and a path policy | Machine identity with project permissions and Kubernetes auth |
| What would I rehearse restoring? | Raft snapshot and access to the configured seal | Raft snapshot and access to the configured seal | PostgreSQL backup, encryption material and application configuration |
| What would change my mind? | No team can own unsealing and recovery | A required plugin or integration fails a compatibility test | Nobody owns the database, Redis and application upgrades |

The first two columns assume integrated Raft storage. The Infisical column assumes a self-hosted deployment. This is a selection guide and a proposed staging exercise. I have not benchmarked the three products.

## Decide who reads the password

[External Secrets Operator (ESO)](https://external-secrets.io/latest/api/externalsecret/) gives us a common delivery mechanism. A **SecretStore** describes how to connect and authenticate to the backend. An **ExternalSecret** specifies which remote values to copy and which Kubernetes Secret to create.

```text
Vault, OpenBao or Infisical
          |
          | ESO reads the remote value
          v
Secret/orders-db in namespace orders
          |
          | kubelet sets DB_PASSWORD at container start
          v
Deployment/orders-api
```

In this design the identity ESO uses to fetch the value needs backend access. The orders API can consume the Secret without a backend login or permission to list Secrets.

That distinction matters during a review. We now have a copy of the password in Kubernetes. Review who can read Secrets and who can create workloads in the namespace. Enable [encryption at rest for Kubernetes Secrets](https://kubernetes.io/docs/concepts/configuration/secret/#information-security-for-secrets). If your policy forbids storing the value in Kubernetes, evaluate direct retrieval or a volume provider with Secret synchronization disabled.

### Vault when the platform team already runs it

For a KV v2 mount called `kv`, put the orders password at `orders/prod/database`. A policy for a reader that fetches that specific record can be as small as this:

```hcl
path "kv/data/orders/prod/database" {
  capabilities = ["read"]
}
```

The `data` segment belongs to the KV v2 API path. The policy grants access to the entire record, so keep unrelated credentials in separate records. Selecting one property in ESO only limits what gets copied.

Bind the policy to a [Vault Kubernetes auth role](https://developer.hashicorp.com/vault/docs/auth/kubernetes) restricted to the intended service account and namespace. For a worked example, follow [how to set up ESO with Vault](/how-to-set-up-external-secrets-with-hashicorp-vault/).

I would keep an existing Vault installation if the team can demonstrate a successful restore and the access policy already works. Moving the same password to another KV store would still leave us with the application restart problem.

### OpenBao when you want a Vault-style workflow

[OpenBao](https://openbao.org/) is an open source fork of Vault. Its [Kubernetes authentication method](https://openbao.org/docs/auth/kubernetes/) will look familiar if you have configured service account bindings in Vault.

For a new deployment, try the same path policy against a KV v2 mount. For a migration, set up a separate staging store using the exact ESO release you run. Test the provider against OpenBao with a disposable value. Verify a successful read of the orders record and a denied read of a sibling record. Repeat after the login token expires to exercise reauthentication.

Keep the old store available until you have tested a rollback. A successful login alone tells you little about the paths your controller reads or the plugins your other applications depend on.

### Infisical when teams work by project and environment

Create an orders project with separate staging and production environments. Put `DB_PASSWORD` under a database folder. Give the staging machine identity read access to just the staging scope. Check that changing the requested environment to production fails.

[Infisical Kubernetes auth](https://infisical.com/docs/documentation/platform/identities/kubernetes-auth) lets a machine identity authenticate using a service account token. Check the [ESO Infisical provider](https://external-secrets.io/latest/provider/infisical/) for the authentication methods supported by your controller version. With Kubernetes auth you can avoid distributing a separate long-lived client secret to every namespace.

I would ask an application maintainer to change a staging value and a platform engineer to review the resulting permissions. If that is the main task teams perform every day, it deserves as much attention as the installation process.

## Run a password rotation drill

Use a disposable staging database and a test Deployment. Assume the ExternalSecret and target Secret are both named `orders-db`, with periodic refresh enabled. Start by recording the sync time and the target resource version.

```bash
kubectl -n orders get externalsecret orders-db \
  -o jsonpath='{.status.refreshTime}{"\\n"}'
kubectl -n orders get secret orders-db \
  -o jsonpath='{.metadata.resourceVersion}{"\\n"}'
```

These commands print metadata. The second still requires permission to read that Secret. Run it as an authorized operator.

1. **Prepare a working replacement.** If your database supports overlapping passwords, enable the second password before changing the backend. Otherwise use a second login and rotate username and password together, or schedule a maintenance window.
2. **Update the backend.** Record the time. For a manual test, request an immediate sync with the annotation below. To measure the normal delay, let the configured refresh interval elapse instead.

```bash
kubectl -n orders annotate externalsecret orders-db \
  force-sync="$(date +%s)" --overwrite
```

3. **Check delivery.** Repeat the two metadata commands. Look for a newer refresh time, a changed resource version and a Ready condition. A metadata change alone cannot prove that the database accepts the password.
4. **Restart the consumer.** Kubernetes [sets Secret-backed environment variables at container startup](https://kubernetes.io/docs/tasks/inject-data-application/distribute-credentials-secure/#define-container-environment-variables-using-secret-data). A running process keeps the old value.

```bash
kubectl -n orders rollout restart deployment/orders-api
kubectl -n orders rollout status deployment/orders-api --timeout=180s
```

5. **Open a fresh database connection.** Exercise a request that reads the database from the new pods. Confirm the replacement login works before retiring the old credential. An existing pooled connection can keep serving traffic even when a new login would fail.

Measure from the backend update to the first successful fresh connection. If the sync finished in seconds but the rollout took five minutes, shortening the ESO interval will do little for that application.

## What happens when the secrets manager goes down?

In staging, block access to the backend while leaving the existing target Secret in place. Check the next failed refresh and start a replacement pod. It may start with the last synchronized password. Now consider a clean cluster where the target Secret has never existed. The same workload cannot start until the required Secret is available.

This is why I would include a clean namespace in the recovery exercise. A cached Secret can hide a broken bootstrap procedure.

### Recover Vault or OpenBao with integrated storage

Take a snapshot using the appropriate [Vault Raft commands](https://developer.hashicorp.com/vault/docs/commands/operator/raft) or [OpenBao Raft commands](https://openbao.org/docs/commands/operator/raft/). Protect snapshots and keep the recovery procedure outside the cluster.

For a manual seal, verify that the required unseal key holders are available. For an automatic seal, verify that the replacement deployment can reach the original key service and use the required key. [Vault recovery keys cannot replace a lost auto-unseal key](https://developer.hashicorp.com/vault/docs/concepts/seal).

Restore into an isolated environment. Check the Kubernetes API endpoint, CA trust and service account bindings before attempting the first sync.

### Recover self-hosted Infisical

The [Helm deployment guide](https://infisical.com/docs/self-hosting/deployment-options/kubernetes-helm) covers PostgreSQL and Redis. Include the original encryption key and required [application settings](https://infisical.com/docs/self-hosting/configuration/envars) in your recovery plan. Keep protected copies accessible independently of the Infisical instance they unlock.

Restore the database in isolation, reconnect the dependencies and verify that the staging identity can retrieve a previously encrypted test value. A successful web login only proves part of the recovery path.

For all three products, compare the restored value with the credential the database currently accepts. A backup taken before the last rotation may contain a password you have already revoked. Reconcile it before reconnecting production consumers.

## Related Content

- [Run HashiCorp Vault on Kubernetes](/hashicorp-vault-kubernetes-production-guide/)
- [Use External Secrets with AWS Secrets Manager](/how-to-use-external-secrets-with-aws-secrets-manager/)
- [Use External Secrets with GCP Secrets Manager](/how-to-use-external-secrets-with-gcp-secrets-manager/)

## Which one would I choose?

For the orders API on a new cluster with an open source requirement, I would trial OpenBao first. On a cluster with a working Vault recovery process, I would reuse Vault. For several application teams managing their own environment values, I would start with Infisical and test the boundary between staging and production.

Whichever you choose, make the last step of the trial a new pod connecting to the database after a restore. That is the result the application team needs when the cluster is rebuilt.
