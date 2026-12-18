---
title: "Self-Hosting Vaultwarden on Kubernetes: Production Guide"
description: "Vaultwarden on Kubernetes: deploy and harden this self-hosted Bitwarden-compatible password manager with pod security contexts, network policies, and secrets."
keywords: ["vaultwarden", "kubernetes", "password-manager", "self-hosted", "bitwarden", "k8s", "security-hardening", "devops", "helm", "postgresql", "vault", "network-policy", "container-security", "secret-management"]
url: /self-hosting-vaultwarden-on-kubernetes-production-guide/
type: post
author: Eutychus Towett
date: 2026-01-18T10:00:00+03:00
lastmod: 2026-09-26T10:16:35+00:00
draft: false
featured: true
categories:
  - Kubernetes
  - Security
  - DevOps
  - Self-Hosting
tags:
  - vaultwarden
  - password-manager
  - kubernetes
  - helm
  - helmfile
  - postgresql
  - hashicorp-vault
  - external-secrets
  - network-policies
  - cert-manager
---


*A comprehensive guide to deploying and securing your own password manager on Kubernetes*

---

## Introduction

In an era where [data breaches hit record highs with over 2,300 incidents in 2024 alone](https://passhulk.com/blog/best-password-manager-2026-top-5-picks-for-ultimate-security/), and 81% of these breaches are linked to weak or reused passwords, password management has never been more critical. While cloud-based password managers are convenient, they come with inherent risks: you're trusting a third party with the keys to your digital kingdom.

This is where self-hosting comes in. By deploying your own password manager, you gain complete control over your sensitive data, eliminate third-party trust requirements, and can implement security measures tailored to your specific needs.

In this comprehensive guide, I'll walk you through deploying [Vaultwarden](https://github.com/dani-garcia/vaultwarden)—a lightweight, unofficial Bitwarden-compatible server—on Kubernetes with production-grade security hardening. This isn't just a basic deployment; we'll implement pod security contexts, network policies, rate limiting, comprehensive secret management, and monitoring to create a truly production-ready system.

---

## What is Vaultwarden?

[Vaultwarden](https://github.com/dani-garcia/vaultwarden) (formerly known as bitwarden_rs) is an unofficial, open-source reimplementation of the Bitwarden server API written in Rust. It's designed to be lightweight, resource-efficient, and easy to self-host while maintaining full compatibility with all official Bitwarden clients.

### Key Features

- **Lightweight**: Uses under 50MB of RAM at idle, making it [perfect for small servers or even Raspberry Pi devices](https://www.xda-developers.com/self-hosting-vaultwarden-is-the-best-decision-i-ever-made/)
- **Fully Compatible**: Works seamlessly with all [official Bitwarden clients](https://community.bitwarden.com/t/bitwarden-vs-vaultwarden/15382) (desktop, mobile, browser extensions)
- **Resource Efficient**: Written in Rust for [excellent performance with minimal server requirements](https://www.wundertech.net/vaultwarden-vs-bitwarden/)
- **Free Premium Features**: Provides many Bitwarden premium features at no cost
- **Open Source**: Fully auditable codebase with active community support (60,000+ GitHub stars)

### Vaultwarden vs. Official Bitwarden

| Feature | Vaultwarden | Official Bitwarden |
|---------|-------------|-------------------|
| Resource Usage | ~50MB RAM, SQLite/MySQL/PostgreSQL | Standard: 2GB+ RAM, MSSQL required; [Lite](https://bitwarden.com/help/install-and-deploy-lite/): single container, SQLite/MySQL/PostgreSQL/MSSQL |
| Premium Features | Free | Paid ($19.80/year Premium; $48–72/user/year for Teams/Enterprise) |
| Setup Complexity | Low | High (multiple services) |
| Support | Community | Official |
| Audit | Community-driven | [Third-party audited](https://www.keepersecurity.com/blog/2023/01/11/self-hosted-vs-cloud-based-password-manager/) |
| Client Compatibility | 100% | 100% (official) |

---

## Why Self-Host Your Password Manager?

### 1. **Complete Data Control**

With a [self-hosted password manager, your data resides entirely on your own servers](https://medium.com/@aleksandra.zajdel/self-hosted-password-manager-9b18379af113). You're not trusting a third party, regardless of their security claims. This is particularly important for businesses handling sensitive client data or individuals with strict privacy requirements.

### 2. **Enhanced Security Posture**

Self-hosting allows you to:

- Implement your own security models and policies
- Place your password manager behind custom proxies and firewalls
- Control exactly who has access and from where
- Audit all access attempts and changes
- Implement custom authentication mechanisms

As security practitioners often point out, businesses can implement security measures that commercial password managers may not provide.

### 3. **No Vendor Lock-In**

Cloud services can change pricing, terms, or even shut down. Self-hosting means you're never held hostage by a vendor's business decisions.

### 4. **Compliance & Regulatory Requirements**

Many industries (healthcare, finance, government) have strict data residency and handling requirements. Self-hosting ensures you meet these obligations.

### 5. **Cost Savings**

For teams, [Bitwarden's business plans](https://bitwarden.com/pricing/) cost $48–72/year per user. A self-hosted Vaultwarden instance can serve unlimited users at just the cost of your infrastructure.

### The Trade-offs

Self-hosting isn't without responsibilities:

- You must handle backups, updates, and security patches
- You're responsible for availability and disaster recovery
- You need technical expertise to maintain the system
- You won't have official vendor support

However, with proper setup (which this guide provides), these responsibilities become manageable routine maintenance tasks.

---

## Prerequisites

Before we begin, ensure you have:

### Infrastructure Requirements

- **Kubernetes Cluster**: a currently supported release (see the [Kubernetes release history](https://kubernetes.io/releases/)); this guide uses a standard K8s cluster
- **kubectl**: Configured and authenticated to your cluster
- **Helmfile**: For simplified Helm chart management
- **PostgreSQL Database**: Running in your cluster or externally accessible
- **Ingress Controller**: NGINX Ingress Controller installed (see the note below)
- **Cert-Manager**: For automatic TLS certificate management
- **DNS**: A domain name with DNS configured (e.g., `vault.yourdomain.com`)

> **Ingress NGINX is retired (update, September 2026).** The Kubernetes project
> [retired the community `ingress-nginx` controller in March 2026](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/):
> existing installs keep working, but they get no further releases or security patches. The
> `nginx.ingress.kubernetes.io/*` annotations in this guide still apply if you already run it.
> For a new cluster, choose a maintained controller such as Traefik or a Gateway API
> implementation, and translate the TLS, header and rate-limit settings. The
> [Kubernetes TLS hardening guide for Traefik and NGINX](/kubernetes-tls-security-hardening-guide-traefik-nginx/)
> covers the Traefik side.

### Secret Management

- **HashiCorp Vault**: For secure secret storage (see [HashiCorp Vault on Kubernetes: production guide](/hashicorp-vault-kubernetes-production-guide/))
- **External Secrets Operator**: To sync secrets from Vault to Kubernetes

### Knowledge Requirements

- Basic Kubernetes concepts (pods, services, deployments)
- Understanding of Helm charts
- Familiarity with YAML configuration
- Basic command-line proficiency

### Estimated Time

- Initial setup: 1-2 hours
- Security hardening: 30-60 minutes
- Testing and validation: 30 minutes

---

## Architecture Overview

Our production-ready Vaultwarden deployment consists of several components:

```text
┌─────────────────────────────────────────────────────────────┐
│                         Internet                             │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      │ HTTPS (TLS 1.2+)
                      ▼
┌─────────────────────────────────────────────────────────────┐
│              NGINX Ingress Controller                        │
│  - TLS Termination                                          │
│  - Security Headers (CSP, HSTS, X-Frame-Options)            │
│  - Rate Limiting (10 req/sec)                               │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
        ┌─────────────────────────────┐
        │    Vaultwarden Pod          │
        │  - Non-root user (UID 1000) │
        │  - Dropped capabilities     │
        │  - Rate limiting            │
        │  - Extended logging         │
        └──────────┬──────────────────┘
                   │
         ┌─────────┴─────────┐
         │                   │
         ▼                   ▼
┌─────────────────┐   ┌──────────────────┐
│  PostgreSQL DB   │   │  External SMTP   │
│  - Encrypted     │   │  - Email         │
│    connection    │   │    notifications │
│  - Connection    │   │  - 2FA codes     │
│    pooling       │   └──────────────────┘
└─────────────────┘
         ▲
         │
┌────────┴──────────┐
│  Vault (Secrets)  │
│  ↓                │
│  External Secrets │
│  Operator         │
└───────────────────┘
```

### Component Breakdown

1. **Ingress Layer**: Handles TLS termination, security headers, and initial rate limiting
2. **Vaultwarden Application**: Runs as non-root with minimal privileges
3. **PostgreSQL Database**: Persistent storage for encrypted vault data
4. **Vault + External Secrets**: Secure secret management pipeline
5. **Network Policies**: Restrict pod-to-pod communication

---

## Step 1: Database Setup

Vaultwarden requires a database to store encrypted vault data. While it supports SQLite, **PostgreSQL is strongly recommended for production** due to better concurrency, backup capabilities, and reliability.

### 1.1 Create Database and User

Connect to your PostgreSQL instance:

```bash
# If PostgreSQL is running in Kubernetes
kubectl exec -it postgres-app-0 -n postgres -- psql -U postgres

# Or connect from your local machine
psql -h your-postgres-host -U postgres
```

Create the database and dedicated user:

```sql
-- Create a dedicated user for vaultwarden
CREATE USER vaultwarden WITH ENCRYPTED PASSWORD 'REPLACE_WITH_STRONG_PASSWORD';

-- Create the database owned by vaultwarden user
CREATE DATABASE vaultwarden WITH OWNER vaultwarden;

-- Grant all privileges on the database
GRANT ALL PRIVILEGES ON DATABASE vaultwarden TO vaultwarden;

-- Connect to the vaultwarden database
\c vaultwarden postgres

-- Grant schema privileges (important for table creation)
GRANT ALL ON SCHEMA public TO vaultwarden;

-- Grant default privileges for future objects
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO vaultwarden;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO vaultwarden;
```

### 1.2 Verify Database Setup

```sql
-- Verify user was created
\du vaultwarden

-- Verify database exists and has correct owner
\l vaultwarden

-- Expected output:
--   Name       | Owner       | Encoding | Collate | Ctype | Access privileges
-- -------------+-------------+----------+---------+-------+-------------------
--  vaultwarden | vaultwarden | UTF8     | ...     | ...   | =Tc/vaultwarden
```

### 1.3 Construct Database URL

Your database connection string will look like:

```text
postgresql://vaultwarden:<PASSWORD>@<HOST>:<PORT>/vaultwarden
```

For example:

- In-cluster PostgreSQL: `postgresql://vaultwarden:password@postgres-app.postgres.svc.cluster.local:5432/vaultwarden`
- External PostgreSQL: `postgresql://vaultwarden:password@db.example.com:5432/vaultwarden`

**Security Note**: Never commit this URL to version control. We'll store it securely in Vault in the next step.

---

## Step 2: Secret Management

Proper secret management is critical for security. We'll use HashiCorp Vault as our source of truth, with External Secrets Operator syncing secrets to Kubernetes.

### 2.1 Generate Required Secrets

First, generate all necessary secrets:

```bash
# Generate admin token (used to access admin panel)
# This should be a long, random string
ADMIN_TOKEN=$(openssl rand -base64 48)
echo "Admin Token: $ADMIN_TOKEN"
# Save this in a secure location!

# Generate database password (if you haven't already)
DB_PASSWORD=$(openssl rand -base64 32)

# You'll also need SMTP credentials from your email provider
# For Gmail, use an App Password: https://myaccount.google.com/apppasswords
```

### 2.2 Store Secrets in Vault

Store all credentials in HashiCorp Vault:

```bash
# Ensure you're authenticated to Vault
vault login

# Store all vaultwarden credentials in a single secret
vault kv put kv/infra/vaultwarden-credentials \
    db-url='postgresql://vaultwarden:YOUR_DB_PASSWORD@postgres-app.postgres.svc.cluster.local:5432/vaultwarden' \
    admin-token="$ADMIN_TOKEN" \
    smtp-username='your-email@gmail.com' \
    smtp-password='your-smtp-app-password'

# Verify the secret was stored
vault kv get kv/infra/vaultwarden-credentials
```

### 2.3 Configure External Secrets Operator

The External Secrets Operator will automatically sync these secrets to Kubernetes:

```yaml
# This will be part of our Helm values (shown in next step)
externalSecrets:
  - name: vaultwarden-credentials
    refreshInterval: 5m  # Sync every 5 minutes
    secretStoreRefName: vault-backend
    targetName: vaultwarden-credentials
    dataKey: infra/vaultwarden-credentials
```

This creates a Kubernetes Secret named `vaultwarden-credentials` in the vaultwarden namespace, automatically synced from Vault.

---

## Step 3: Kubernetes Deployment

Now we'll deploy Vaultwarden using Helmfile and a custom Helm chart.

### 3.1 Directory Structure

Create the following directory structure:

```text
k8s/releases/vaultwarden/
├── helmfile.yaml
├── values.yml
├── network-policy.yaml (we'll create this in Step 5)
└── README.md
```

### 3.2 Helmfile Configuration

Create `helmfile.yaml`:

```yaml
helmDefaults:
  createNamespace: true
  timeout: 300
  wait: false

repositories:
  - name: citizix
    url: https://etowett.github.io/helm-charts

releases:
  - name: vaultwarden
    namespace: vaultwarden
    chart: citizix/app
    version: "1.5.1"
    values:
      - ./values.yml
```

### 3.3 Helm Values Configuration

Create `values.yml` with production-ready configuration:

```yaml
replicaCount: 1

image:
  repository: vaultwarden/server
  pullPolicy: IfNotPresent
  tag: "1.37.3-alpine"  # pin to the latest release: https://github.com/dani-garcia/vaultwarden/releases

serviceAccount:
  create: true

# ============================================
# SECURITY CONTEXT - Run as non-root user
# ============================================
podSecurityContext:
  runAsNonRoot: true
  runAsUser: 1000
  runAsGroup: 1000
  fsGroup: 1000
  seccompProfile:
    type: RuntimeDefault

securityContext:
  allowPrivilegeEscalation: false
  capabilities:
    drop:
    - ALL
  readOnlyRootFilesystem: false  # Vaultwarden needs /data write access
  runAsNonRoot: true
  runAsUser: 1000

# ============================================
# SERVICE CONFIGURATION
# ============================================
service:
  type: ClusterIP
  name: http
  port: 80

# Container port: the chart defaults this to service.port (80), but Vaultwarden
# listens on ROCKET_PORT (8080), because a non-root user can't bind below 1024
port:
  name: http
  port: 8080

# ============================================
# HEALTH CHECKS
# ============================================
livenessProbe:
  path: /alive
  port: http
  initialDelaySeconds: 30
  periodSeconds: 30
  timeoutSeconds: 10
  failureThreshold: 3

readinessProbe:
  path: /alive
  port: http
  initialDelaySeconds: 30
  periodSeconds: 30
  timeoutSeconds: 10
  failureThreshold: 3

# ============================================
# RESOURCE LIMITS
# ============================================
resources:
  limits:
    cpu: 1000m
    memory: 1024Mi
  requests:
    cpu: 100m
    memory: 128Mi

# ============================================
# INGRESS WITH SECURITY HARDENING
# ============================================
ingress:
  enabled: true
  className: nginx
  annotations:
    # TLS Certificate
    cert-manager.io/cluster-issuer: letsencrypt-prod-issuer

    # Force HTTPS
    nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
    nginx.ingress.kubernetes.io/ssl-protocols: "TLSv1.2 TLSv1.3"
    nginx.ingress.kubernetes.io/ssl-ciphers: "ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384"

    # Security Headers
    # Snippet annotations are disabled by default since ingress-nginx v1.9
    # (allow-snippet-annotations) and blocked as "Critical" risk since v1.12
    # (annotations-risk-level). Enable both in the controller ConfigMap only if you
    # accept that risk, or set these headers via the controller's add-headers ConfigMap.
    nginx.ingress.kubernetes.io/configuration-snippet: |
      more_set_headers "X-Frame-Options: DENY";
      more_set_headers "X-Content-Type-Options: nosniff";
      more_set_headers "Referrer-Policy: strict-origin-when-cross-origin";
      more_set_headers "Permissions-Policy: geolocation=(), microphone=(), camera=()";
      more_set_headers "Content-Security-Policy: default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self';";

    # Rate Limiting
    nginx.ingress.kubernetes.io/limit-rps: "10"
    nginx.ingress.kubernetes.io/limit-burst-multiplier: "2"

    # Timeouts and Body Size
    nginx.ingress.kubernetes.io/proxy-body-size: "100m"
    nginx.ingress.kubernetes.io/proxy-connect-timeout: "60"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "60"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "60"

  hosts:
    - host: vault.yourdomain.com  # CHANGE THIS
      paths:
        - path: /
          pathType: ImplementationSpecific
  tls:
    - secretName: vaultwarden-tls
      hosts:
        - vault.yourdomain.com  # CHANGE THIS

# ============================================
# EXTERNAL SECRETS CONFIGURATION
# ============================================
externalSecrets:
  - name: vaultwarden-credentials
    refreshInterval: 5m
    secretStoreRefName: vault-backend
    targetName: vaultwarden-credentials
    dataKey: infra/vaultwarden-credentials

# ============================================
# VAULTWARDEN ENVIRONMENT VARIABLES
# ============================================
env:
  # Domain Configuration
  DOMAIN: "https://vault.yourdomain.com"  # CHANGE THIS

  # Signup Controls - Disable public signups
  SIGNUPS_ALLOWED: "false"
  INVITATIONS_ALLOWED: "true"
  INVITATION_ORG_NAME: "Your Organization"
  # Leave SIGNUPS_DOMAINS_WHITELIST unset for invite-only. If set, anyone with an
  # address on these domains can register even though SIGNUPS_ALLOWED is false.
  # SIGNUPS_DOMAINS_WHITELIST: "yourdomain.com"

  # Organization Features
  ORG_EVENTS_ENABLED: "true"
  ORG_GROUPS_ENABLED: "true"  # beta feature with known issues; omit if you don't need groups

  # Password Security
  SHOW_PASSWORD_HINT: "false"
  PASSWORD_HINTS_ALLOWED: "false"
  PASSWORD_ITERATIONS: "600000"  # the current default; set explicitly so it can't regress

  # Login Rate Limiting - Prevent brute force
  LOGIN_RATELIMIT_SECONDS: "60"
  LOGIN_RATELIMIT_MAX_BURST: "10"
  ADMIN_RATELIMIT_SECONDS: "300"
  ADMIN_RATELIMIT_MAX_BURST: "3"

  # Session Security
  EXTENDED_LOGGING: "true"
  LOG_LEVEL: "info"
  REQUIRE_DEVICE_EMAIL: "true"  # New-device login email must send, or the login fails

  # Two-Factor Authentication
  DISABLE_2FA_REMEMBER: "false"

  # Emergency Access
  EMERGENCY_ACCESS_ALLOWED: "true"

  # File Upload Limits
  # Storage quotas per user, in kilobytes (not per-file limits)
  USER_ATTACHMENT_LIMIT: "51200"  # 50MB
  USER_SEND_LIMIT: "102400"  # 100MB
  TRASH_AUTO_DELETE_DAYS: "30"

  # Icon Service Security - Prevent SSRF attacks
  DISABLE_ICON_DOWNLOAD: "false"
  ICON_CACHE_TTL: "2592000"
  ICON_DOWNLOAD_TIMEOUT: "10"
  HTTP_REQUEST_BLOCK_NON_GLOBAL_IPS: "true"  # formerly ICON_BLACKLIST_NON_GLOBAL_IPS

  # Database Settings
  DB_CONNECTION_RETRIES: "15"
  DATABASE_MAX_CONNS: "10"

  # Web Server Configuration
  ROCKET_PORT: "8080"

  # SMTP Configuration - Change these
  SMTP_HOST: "smtp.gmail.com"
  SMTP_FROM: "noreply@yourdomain.com"
  SMTP_FROM_NAME: "Your Organization Vault"
  SMTP_TIMEOUT: "15"
  SMTP_SECURITY: "starttls"
  SMTP_PORT: "587"
  SMTP_DEBUG: "false"
  SMTP_ACCEPT_INVALID_CERTS: "false"
  SMTP_ACCEPT_INVALID_HOSTNAMES: "false"

# ============================================
# SECRET ENVIRONMENT VARIABLES
# ============================================
secretEnv:
  DATABASE_URL:
    name: vaultwarden-credentials
    key: db-url
  ADMIN_TOKEN:
    name: vaultwarden-credentials
    key: admin-token
  SMTP_USERNAME:
    name: vaultwarden-credentials
    key: smtp-username
  SMTP_PASSWORD:
    name: vaultwarden-credentials
    key: smtp-password
```

### 3.4 Deploy Vaultwarden

Deploy the application:

```bash
# Navigate to the vaultwarden directory
cd k8s/releases/vaultwarden

# Deploy using helmfile
helmfile apply

# Watch the deployment
kubectl rollout status deployment/vaultwarden-app -n vaultwarden

# Check pod status
kubectl get pods -n vaultwarden

# View logs
kubectl logs -f -n vaultwarden -l app.kubernetes.io/instance=vaultwarden
```

### 3.5 Verify Deployment

```bash
# Check if the pod is running
kubectl get pods -n vaultwarden

# Expected output:
# NAME                               READY   STATUS    RESTARTS   AGE
# vaultwarden-app-xxxxxxxxxx-xxxxx   1/1     Running   0          2m

# Check ingress
kubectl get ingress -n vaultwarden

# Test basic connectivity
curl -I https://vault.yourdomain.com

# Expected: HTTP/2 200 with security headers
```

---

## Step 4: Security Hardening

Now let's implement additional security hardening beyond the basic deployment.

### 4.1 Hash the Admin Token

For additional security, hash your admin token using Argon2:

```bash
# Get the pod name
POD_NAME=$(kubectl get pod -n vaultwarden -l app.kubernetes.io/instance=vaultwarden -o jsonpath='{.items[0].metadata.name}')

# Run the hash command
kubectl exec -it $POD_NAME -n vaultwarden -- /vaultwarden hash

# Enter your admin token when prompted
# Copy the resulting hash (starts with $argon2id$)
```

Update Vault with the hashed token:

```bash
# Update the admin token in Vault
vault kv patch kv/infra/vaultwarden-credentials \
    admin-token='$argon2id$v=19$m=65540,t=3,p=4$...'  # Your hash here

# Force External Secrets to sync
kubectl annotate externalsecret vaultwarden-credentials -n vaultwarden \
    force-sync=$(date +%s) --overwrite

# Restart vaultwarden to pick up the new token
kubectl rollout restart deployment/vaultwarden-app -n vaultwarden
```

**Important**: When accessing the admin panel, you'll still use the **original plain text** token as the password, not the hash!

### 4.2 Enable Admin Panel IP Whitelisting (Optional)

For maximum security, restrict admin panel access to specific IP addresses:

Add this to your ingress annotations in `values.yml`:

```yaml
nginx.ingress.kubernetes.io/server-snippet: |
  location /admin {
    allow 203.0.113.0/24;  # Your office IP range
    allow 198.51.100.50;   # Your VPN IP
    deny all;
  }
```

### 4.3 Configure Regular Backups

Set up automated database backups:

```bash
# Create a CronJob for daily backups
cat <<EOF | kubectl apply -f -
apiVersion: batch/v1
kind: CronJob
metadata:
  name: vaultwarden-backup
  namespace: postgres
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: postgres:15-alpine
            command:
            - /bin/sh
            - -c
            - |
              pg_dump -h postgres-app -U postgres vaultwarden | \
              gzip > /backups/vaultwarden-\$(date +\%Y\%m\%d-\%H\%M\%S).sql.gz
              # Upload to S3 or other backup location
              # aws s3 cp /backups/vaultwarden-*.sql.gz s3://your-bucket/
            volumeMounts:
            - name: backups
              mountPath: /backups
            env:
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: postgres-credentials
                  key: password
          volumes:
          - name: backups
            persistentVolumeClaim:
              claimName: postgres-backups
          restartPolicy: OnFailure
EOF
```

---

## Step 5: Network Policies

Implement Kubernetes NetworkPolicies to restrict pod-to-pod communication using the principle of least privilege.

### 5.1 Label Namespaces

First, ensure your namespaces have the correct labels:

```bash
# Label the ingress namespace
kubectl label namespace ingress-nginx name=ingress-nginx --overwrite

# Label the postgres namespace
kubectl label namespace postgres name=postgres --overwrite

# If using monitoring
kubectl label namespace monitoring name=monitoring --overwrite
```

### 5.2 Create Network Policy

Create `network-policy.yaml`:

```yaml
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: vaultwarden-netpol
  namespace: vaultwarden
spec:
  podSelector:
    matchLabels:
      app.kubernetes.io/instance: vaultwarden
  policyTypes:
  - Ingress
  - Egress

  # INGRESS RULES - Who can connect TO vaultwarden
  ingress:
  # Allow traffic from ingress controller
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8080

  # Allow traffic from monitoring (optional)
  - from:
    - namespaceSelector:
        matchLabels:
          name: monitoring
    ports:
    - protocol: TCP
      port: 8080

  # EGRESS RULES - Where vaultwarden can connect TO
  egress:
  # Allow DNS resolution
  - to:
    - namespaceSelector: {}
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53

  # Allow PostgreSQL database access
  - to:
    - namespaceSelector:
        matchLabels:
          name: postgres
    ports:
    - protocol: TCP
      port: 5432

  # Allow SMTP for email notifications
  - to:
    - namespaceSelector: {}
    ports:
    - protocol: TCP
      port: 587   # STARTTLS
    - protocol: TCP
      port: 465   # SMTPS

  # Allow HTTPS for icon downloads
  - to:
    - namespaceSelector: {}
    ports:
    - protocol: TCP
      port: 443
    - protocol: TCP
      port: 80
```

### 5.3 Apply Network Policy

```bash
# Apply the network policy
kubectl apply -f network-policy.yaml

# Verify it was created
kubectl get networkpolicy -n vaultwarden

# Test that vaultwarden still works
curl -I https://vault.yourdomain.com
# Should still return 200 OK
```

### 5.4 Verify Network Restrictions

Test that the network policy is working:

```bash
# This should FAIL (pods in other namespaces can't reach vaultwarden)
kubectl run test-pod --rm -i --tty --image=busybox -- \
  wget -T 5 -O- http://vaultwarden-app.vaultwarden.svc.cluster.local

# This should SUCCEED (ingress can access vaultwarden)
kubectl run test-pod -n ingress-nginx --rm -i --tty --image=busybox -- \
  wget -O- http://vaultwarden-app.vaultwarden.svc.cluster.local/alive
```

---

## Step 6: Monitoring & Maintenance

### 6.1 Set Up Logging

Monitor your vaultwarden logs for security events:

```bash
# View live logs
kubectl logs -f -n vaultwarden -l app.kubernetes.io/instance=vaultwarden

# Check for failed login attempts
kubectl logs -n vaultwarden -l app.kubernetes.io/instance=vaultwarden --since=24h | \
  grep -iE "error|failed|unauthorized|rate.?limit"

# Save logs to file for analysis
kubectl logs -n vaultwarden -l app.kubernetes.io/instance=vaultwarden --since=7d > vaultwarden-audit.log
```

### 6.2 Set Up Prometheus Monitoring (Optional)

If using Prometheus Operator, add ServiceMonitor to your `values.yml`:

```yaml
serviceMonitor:
  enabled: true
  interval: 30s
  scrapeTimeout: 10s
  labels:
    release: prometheus
```

Create alert rules:

```yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: vaultwarden-alerts
  namespace: vaultwarden
spec:
  groups:
  - name: vaultwarden
    interval: 30s
    rules:
    - alert: VaultwardenDown
      expr: up{job="vaultwarden"} == 0
      for: 5m
      labels:
        severity: critical
      annotations:
        summary: "Vaultwarden is down"

    - alert: VaultwardenHighMemory
      expr: container_memory_usage_bytes{pod=~"vaultwarden.*"} / container_spec_memory_limit_bytes{pod=~"vaultwarden.*"} > 0.9
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "Vaultwarden high memory usage"
```

### 6.3 Regular Maintenance Tasks

Create a maintenance schedule:

**Weekly**:

```bash
# Review security logs
kubectl logs -n vaultwarden -l app.kubernetes.io/instance=vaultwarden --since=7d | \
  grep -iE "error|failed|unauthorized" > weekly-audit.log

# Check resource usage
kubectl top pods -n vaultwarden

# Verify backups completed
kubectl get cronjob -n postgres
kubectl get jobs -n postgres
```

**Monthly**:

```bash
# Update vaultwarden to latest version
# Edit values.yml and change image tag
# image:
#   tag: "<new-version>-alpine"  # Read the release notes first

# Apply update
helmfile apply

# Monitor rollout
kubectl rollout status deployment/vaultwarden-app -n vaultwarden

# Test functionality after update
curl -I https://vault.yourdomain.com
```

**Quarterly**:

```bash
# Rotate admin token: generate a new one, store it in your password manager,
# hash it with `/vaultwarden hash` (step 4.1), and store only the hash in Vault
NEW_TOKEN=$(openssl rand -base64 48)
vault kv patch kv/infra/vaultwarden-credentials \
    admin-token='$argon2id$v=19$m=65540,t=3,p=4$...'  # hash of $NEW_TOKEN
kubectl rollout restart deployment/vaultwarden-app -n vaultwarden

# Security scan
trivy image vaultwarden/server:1.37.3-alpine

# Test disaster recovery
# (Restore backup to test environment)
```

---

## Testing Your Deployment

### 7.1 Functional Tests

Test basic functionality:

```bash
# 1. Test web access
curl -I https://vault.yourdomain.com
# Expected: HTTP/2 200 with security headers

# 2. Test admin panel access
curl -I https://vault.yourdomain.com/admin
# Expected: HTTP/2 200 (will show login page)

# 3. Test security headers
curl -I https://vault.yourdomain.com | grep -E "X-Frame|X-Content|CSP"
# Expected: See security headers

# 4. Test rate limiting
for i in {1..15}; do
  curl -w "%{http_code}\n" -o /dev/null -s https://vault.yourdomain.com/api/accounts
done
# Expected: 503 once the ingress limit is hit (ingress-nginx's default
# limit-req-status-code; set it to 429 in the controller ConfigMap if you prefer)
```

### 7.2 Client Setup

Now set up Bitwarden clients to connect to your Vaultwarden instance:

**Desktop/Mobile**:

1. Before logging in, tap the settings gear icon
2. Enter your server URL: `https://vault.yourdomain.com`
3. Create an account or login

**Browser Extension**:

1. Install the Bitwarden browser extension
2. Click the extension icon → Settings → Gear icon
3. Set server URL: `https://vault.yourdomain.com`
4. Login or create account

### 7.3 Admin Panel Configuration

Access the admin panel at `https://vault.yourdomain.com/admin`:

1. Enter your admin token (the original plain text version)
2. Review and configure:
   - User management
   - Organization settings
   - Email settings (test email delivery)
   - 2FA enforcement policies

**Important**: Require 2FA for your team. The admin panel has no per-user 2FA switch; enforce it
with an organization policy instead:

- Web vault → your organization → Settings → Policies → **Require two-step login**

### 7.4 Create Test Vault Items

1. Login to the web vault
2. Create a test login item
3. Verify it syncs to your other devices
4. Test autofill in browser
5. Test the Send feature (secure sharing)

---

## Troubleshooting Common Issues

### Pod Won't Start

```bash
# Check pod status
kubectl describe pod -n vaultwarden -l app.kubernetes.io/instance=vaultwarden

# Check logs
kubectl logs -n vaultwarden -l app.kubernetes.io/instance=vaultwarden --previous

# Common issues:
# - Database connection failed: Check DATABASE_URL secret
# - Permission denied: Check pod security context
# - Admin token invalid: Verify ADMIN_TOKEN in secret
```

### Can't Access Admin Panel

```bash
# Verify admin token
vault kv get -field=admin-token kv/infra/vaultwarden-credentials

# Check if secret synced to Kubernetes
kubectl get secret vaultwarden-credentials -n vaultwarden -o yaml

# Verify you're using the PLAIN TEXT token, not the hash
```

### Email Not Sending

```bash
# Check SMTP logs
kubectl logs -n vaultwarden -l app.kubernetes.io/instance=vaultwarden | grep -i smtp

# Test SMTP connectivity from pod
kubectl exec -it vaultwarden-app-xxxx-xxx -n vaultwarden -- sh
nc -vz smtp.gmail.com 587

# For Gmail: Ensure you're using an App Password, not your regular password
# Generate at: https://myaccount.google.com/apppasswords
```

### Rate Limiting Too Aggressive

If legitimate users are getting rate limited:

```yaml
# Edit values.yml and increase limits:
LOGIN_RATELIMIT_MAX_BURST: "20"  # Increased from 10
ADMIN_RATELIMIT_MAX_BURST: "5"   # Increased from 3

# Redeploy
helmfile apply
```

### Network Policy Blocking Traffic

```bash
# Temporarily remove to test
kubectl delete networkpolicy vaultwarden-netpol -n vaultwarden

# If that fixes it, adjust the policy
# Check namespace labels:
kubectl get namespace --show-labels
```

---

## Security Best Practices Summary

Here's a checklist of security measures we've implemented:

- ✅ **Pod Security**: Non-root user, dropped capabilities, seccomp profile
- ✅ **Network Segmentation**: NetworkPolicy restricting traffic
- ✅ **Secret Management**: Vault + External Secrets Operator
- ✅ **TLS Encryption**: TLS 1.2+ with strong ciphers
- ✅ **Security Headers**: CSP, HSTS, X-Frame-Options, etc.
- ✅ **Rate Limiting**: Both at ingress and application level
- ✅ **Password Security**: 600,000 server-side iterations, pinned explicitly
- ✅ **Admin Token**: Hashed with Argon2
- ✅ **SSRF Protection**: Icon service secured
- ✅ **Audit Logging**: Extended logging enabled
- ✅ **Device Verification**: Email required for new devices
- ✅ **Regular Backups**: Automated daily backups
- ✅ **Resource Limits**: Proper CPU/memory constraints
- ✅ **Health Checks**: Liveness and readiness probes

---

## Conclusion

Congratulations! You now have a production-ready, security-hardened Vaultwarden deployment running on Kubernetes. This setup provides:

- **Complete data ownership**: Your passwords live entirely on your infrastructure
- **Enterprise-grade security**: Multiple layers of defense
- **High availability**: Kubernetes handles pod restarts and health monitoring
- **Scalability**: Easy to scale or migrate as your needs grow
- **Cost efficiency**: Free alternative to premium password managers

### Key Takeaways

1. **Self-hosting gives you control**, but with it comes responsibility for maintenance, backups, and security
2. **Security is layered**: We implemented defense in depth with pod security, network policies, rate limiting, and more
3. **Secret management matters**: Using Vault + External Secrets keeps sensitive data secure
4. **Monitoring is critical**: Regular log reviews and automated backups prevent disasters
5. **Keep it updated**: Regular updates and security scans are essential

### Next Steps

1. **Share with your team**: Set up accounts and enforce 2FA
2. **Import existing passwords**: Use Bitwarden's import tool to migrate from other password managers
3. **Set up monitoring**: Implement Prometheus alerts for proactive monitoring
4. **Test disaster recovery**: Practice restoring from backup in a test environment
5. **Stay updated**: Subscribe to [Vaultwarden releases](https://github.com/dani-garcia/vaultwarden/releases) for security updates

### Resources

- [Vaultwarden GitHub](https://github.com/dani-garcia/vaultwarden)
- [Vaultwarden Wiki](https://github.com/dani-garcia/vaultwarden/wiki)
- [Bitwarden Help Center](https://bitwarden.com/help/)
- [Kubernetes Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/)
- [OWASP Security Headers](https://owasp.org/www-project-secure-headers/)

---

## About This Guide

This guide is based on a real production deployment running on Kubernetes, serving a team of developers and handling thousands of vault items. The configuration has been battle-tested and refined over months of operation.

If you found this guide helpful, consider sharing it with others who might benefit from self-hosting their password manager. Questions or improvements? Feel free to reach out!

---

## Sources

- [GitHub - dani-garcia/vaultwarden](https://github.com/dani-garcia/vaultwarden)
- [Vaultwarden: A Better Alternative to Bitwarden & 1Password](https://www.accuwebhosting.com/blog/vaultwarden-better-alternative-to-bitwarden-and-1password/)
- [Self-hosting Vaultwarden is the best decision I ever made](https://www.xda-developers.com/self-hosting-vaultwarden-is-the-best-decision-i-ever-made/)
- [Vaultwarden vs. Bitwarden: Best Password Manager?](https://www.wundertech.net/vaultwarden-vs-bitwarden/)
- [Best Password Manager 2026: Top 5 Picks for Ultimate Security](https://passhulk.com/blog/best-password-manager-2026-top-5-picks-for-ultimate-security/)
- [Self-Hosted vs. Cloud-Based Password Manager - Keeper Security](https://www.keepersecurity.com/blog/2023/01/11/self-hosted-vs-cloud-based-password-manager/)
- [Self-hosted password manager - Medium](https://medium.com/@aleksandra.zajdel/self-hosted-password-manager-9b18379af113)
- [Best Self-Hosted Password Managers 2025](https://kubedo.com/blog-best-self-hosted-password-managers-2025/)
- [Bitwarden vs Vaultwarden - Bitwarden Community Forums](https://community.bitwarden.com/t/bitwarden-vs-vaultwarden/15382)

---

*Published: January 2026*
*Last Updated: September 2026*
