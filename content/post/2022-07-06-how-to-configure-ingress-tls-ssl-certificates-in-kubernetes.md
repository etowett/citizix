---
title: "Kubernetes Ingress TLS: Configure HTTPS With a TLS Secret"
description: "Configure Kubernetes Ingress TLS: add a tls block with secretName, test HTTPS with curl and openssl, and plan for the ingress-nginx retirement and Gateway API."
keywords:
  [
    "kubernetes ingress tls",
    "kubernetes ssl",
    "nginx ingress",
    "tls secret",
    "https kubernetes",
  ]
author: Eutychus Towett
type: post
date: 2022-07-06T11:50:58+00:00
lastmod: 2026-12-21T15:43:26+00:00
url: /how-to-configure-ingress-tls-ssl-certificates-in-kubernetes/
categories:
  - Kubernetes
  - Security
tags:
  - kubernetes
  - ssl
  - tls
  - ingress
---

To serve HTTPS from a Kubernetes Ingress, add a `tls` block that names the host and a `kubernetes.io/tls` Secret in the same namespace:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: app-ingress
  namespace: apps
spec:
  ingressClassName: traefik # or nginx, haproxy, ... (your controller's IngressClass)
  tls:
    - hosts:
        - app.example.com
      secretName: app-example-tls
  rules:
    - host: app.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: nginx
                port:
                  number: 80
```

The `tls` block is part of the Ingress API itself, so it works the same way with any Ingress controller. The Secret is created with `kubectl create secret tls`, covered in [Kubernetes TLS Secret: kubectl create secret tls and YAML](/how-to-create-a-kubernetes-tls-ssl-secret/).

In this guide, you will configure **TLS/SSL certificates on Kubernetes Ingress**, whether your certificate is self-signed or issued by a trusted certificate authority. The examples were tested on Kubernetes with **Traefik** and with the community **ingress-nginx** controller.

By the end, you will know how to:

- Create a TLS certificate (or use an existing one)
- Create a Kubernetes TLS secret
- Attach the secret to an Ingress resource
- Validate HTTPS and certificate details
- Enable end-to-end TLS from ingress to backend
- Troubleshoot common TLS/Ingress errors

## Note: ingress-nginx is retired

The community **ingress-nginx** controller (`kubernetes/ingress-nginx`) was [retired by Kubernetes SIG Network](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/). Best-effort maintenance ended in March 2026 and the GitHub repository is now archived. Existing installs keep working and the Helm chart and images remain available, but there are no further releases, bug fixes, or security patches.

What that means for this guide:

- The **Ingress `tls` block does not change**. It is the same for Traefik, HAProxy, NGINX Inc's controller, cloud load balancer controllers, and the rest. Only `ingressClassName` and controller-specific **annotations** differ.
- For **new clusters**, pick a maintained Ingress controller, or move to **Gateway API**, which the project recommends as the replacement. A short Gateway API TLS example is at the end of this guide.
- The `nginx.ingress.kubernetes.io/*` annotations shown below only apply to existing ingress-nginx installs.

## Prerequisites

Before you start, ensure you have:

- A working Kubernetes cluster
- An Ingress controller installed and reachable (Traefik or ingress-nginx in this guide; see below)
- A DNS record pointing your host (e.g., `app.example.com`) to the ingress endpoint
- `kubectl` configured for the correct cluster and context

Related guides:

- [Kubernetes TLS Secret: kubectl create secret tls and YAML](/how-to-create-a-kubernetes-tls-ssl-secret/)

If you do not have a controller yet, Traefik installs with Helm:

```sh
helm repo add traefik https://traefik.github.io/charts
helm repo update
helm install traefik traefik/traefik -n traefik --create-namespace
```

It registers an IngressClass named `traefik`:

```sh
kubectl get ingressclass

NAME                CONTROLLER                      PARAMETERS   AGE
traefik (default)   traefik.io/ingress-controller   <none>       82s
```

An existing ingress-nginx install registers the class `nginx` instead.

## 1. Obtain a TLS Certificate

To enable Ingress TLS, you need a certificate and private key.

Common options:

1. **Self-signed certificate** - best for development and internal testing.
2. **Purchased CA certificate** - suitable for production environments.
3. **Let’s Encrypt certificate** - free, trusted certs with automated renewal (recommended for many production setups).

All certificates expire. Plan renewal and rotation before expiry. For example, Let’s Encrypt certificates typically expire every 90 days.

If you do not already have a certificate, generate a self-signed certificate for testing. Include a Subject Alternative Name (SAN), because modern clients check the SAN rather than the Common Name:

```sh
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout app.example.com.key -out app.example.com.crt \
  -subj "/CN=app.example.com" \
  -addext "subjectAltName=DNS:app.example.com"
```

This command generates:

- `app.example.com.key` (private key)
- `app.example.com.crt` (certificate)

Check what you generated:

```sh
openssl x509 -in app.example.com.crt -noout -subject -ext subjectAltName

subject=CN=app.example.com
X509v3 Subject Alternative Name:
    DNS:app.example.com
```

For production, use a trusted CA certificate and keep your private key secure.

## 2. How Ingress TLS Works in Kubernetes

TLS termination is handled by the **Ingress Controller**, not by the Ingress object itself. The Ingress references a TLS secret, and the controller loads that secret into its runtime configuration and presents the matching certificate based on the SNI hostname the client sends.

When no `tls` entry matches the requested hostname, the controller falls back to its own default certificate. With Traefik, for example, a request for a host that is not in any `tls.hosts` list gets a certificate with the subject `CN=TRAEFIK DEFAULT CERT`. If you see a controller's default or "fake" certificate instead of yours, the hostname, namespace, or `secretName` does not line up.

In ingress-nginx, certificate handling is done dynamically in `nginx.conf`:

```conf
ssl_certificate_by_lua_block {
    certificate.call()
}
```

## 3. Deploy a Test Application

We will deploy a simple NGINX app to verify HTTPS behavior.

Confirm your cluster context:

```sh
kubectl cluster-info
```

Create a namespace:

```sh
kubectl create ns apps
```

Create a test deployment:

```sh
kubectl create deploy -n apps nginx --image nginx:stable
```

Verify deployment:

```sh
kubectl get deploy -n apps

NAME    READY   UP-TO-DATE   AVAILABLE   AGE
nginx   1/1     1            1           22s
```

Verify pods:

```sh
kubectl get pods -n apps

NAME                     READY   STATUS    RESTARTS   AGE
nginx-68b8d989c5-jxnwn   1/1     Running   0          21s
```

Expose deployment as a ClusterIP service:

```sh
kubectl expose deployment nginx -n apps --type=ClusterIP --name=nginx --port 80
```

Verify service:

```sh
kubectl get svc -n apps

NAME    TYPE        CLUSTER-IP    EXTERNAL-IP   PORT(S)   AGE
nginx   ClusterIP   10.96.89.41   <none>        80/TCP    11s
```

## 4. Create a Kubernetes TLS Secret

Create a TLS secret using the generated key and certificate, in the same namespace as the app and the Ingress:

```sh
kubectl create secret tls app-example-tls \
    -n apps \
    --key=app.example.com.key \
    --cert=app.example.com.crt
```

Verify secret creation:

```sh
kubectl get secret -n apps app-example-tls

NAME              TYPE                DATA   AGE
app-example-tls   kubernetes.io/tls   2      21s
```

The YAML equivalent (`stringData` with the PEM text, or `data` with base64), the Terraform version, and how to inspect and rotate the Secret are covered in [the TLS secret guide](/how-to-create-a-kubernetes-tls-ssl-secret/).

## 5. Create an Ingress and Add the TLS Block

Create the Ingress in the same namespace as your app and secret.
Save this as `ingress.yaml` (replace host with your domain, and `ingressClassName` with your controller's class):

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: app-ingress
  namespace: apps
spec:
  ingressClassName: traefik
  tls:
    - hosts:
        - app.example.com
      secretName: app-example-tls
  rules:
    - host: app.example.com
      http:
        paths:
          - pathType: Prefix
            path: "/"
            backend:
              service:
                name: nginx
                port:
                  number: 80
```

Important:

- `spec.tls[].hosts[]` must match the host under `spec.rules[]`
- `secretName` must refer to the TLS secret in the **same namespace**
- Use `spec.ingressClassName`; the old `kubernetes.io/ingress.class` annotation is deprecated

Apply:

```sh
kubectl apply -f ingress.yaml

ingress.networking.k8s.io/app-ingress created
```

Verify that the ingress was created and picked up the TLS configuration:

```sh
kubectl describe ingress -n apps app-ingress

Name:             app-ingress
Labels:           <none>
Namespace:        apps
Address:
Ingress Class:    traefik
Default backend:  <default>
TLS:
  app-example-tls terminates app.example.com
Rules:
  Host             Path  Backends
  ----             ----  --------
  app.example.com
                   /   nginx:80 (10.244.0.10:80)
Annotations:       <none>
Events:            <none>
```

The `TLS:` line is what matters: `app-example-tls terminates app.example.com`. `Address` fills in once the controller's Service has an external IP or hostname.

## 6. Validate Ingress TLS

Validate in browser and CLI.

Browser behavior:

- Self-signed cert: browser warning is expected.
- Trusted cert: no warning if hostname, chain, and DNS are correct.

Use `curl`. Before DNS is in place, `--resolve` pins the hostname to the ingress IP so the correct SNI is sent (replace `203.0.113.10` with your ingress address):

```sh
curl -kv --resolve app.example.com:443:203.0.113.10 https://app.example.com/
```

Check TLS protocol and certificate subject/issuer in output:

```sh
...
* SSL connection using TLSv1.3 / AEAD-CHACHA20-POLY1305-SHA256 / [blank] / UNDEF
* ALPN: server accepted h2
* Server certificate:
*  subject: CN=app.example.com
*  start date: Dec 21 15:33:09 2026 GMT
*  expire date: Dec 21 15:33:09 2027 GMT
*  issuer: CN=app.example.com
*  SSL certificate verify result: self signed certificate (18), continuing anyway.
...
< HTTP/2 200
```

Instead of `-k`, you can trust the self-signed certificate for a single request, which also proves the SAN matches the hostname:

```sh
curl --cacert app.example.com.crt --resolve app.example.com:443:203.0.113.10 https://app.example.com/
```

`openssl s_client` shows exactly which certificate the controller serves for a given SNI name:

```sh
echo | openssl s_client -connect 203.0.113.10:443 -servername app.example.com 2>/dev/null \
  | openssl x509 -noout -subject -issuer

subject=CN=app.example.com
issuer=CN=app.example.com
```

## 7. TLS Termination vs End-to-End Encryption

By default, TLS is terminated at the ingress controller. Traffic from ingress to backend is plain HTTP.

If you need end-to-end encryption (ingress to backend over HTTPS), the backend must serve HTTPS and the controller must be told to use it. This is controller-specific. On ingress-nginx it is an annotation:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: app-ingress
  namespace: apps
  annotations:
    nginx.ingress.kubernetes.io/backend-protocol: "HTTPS"
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - app.example.com
      secretName: app-example-tls
  rules:
    - host: app.example.com
      http:
        paths:
          - pathType: Prefix
            path: "/"
            backend:
              service:
                name: nginx
                port:
                  number: 443
```

Traefik switches to HTTPS automatically when the backend Service port is `443` or its name starts with `https`, or when the Service carries the annotation `traefik.ingress.kubernetes.io/service.serversscheme: https`. For other controllers, check their documentation.

## 8. Production Best Practices

- Prefer automated certificate management with cert-manager + Let’s Encrypt (see the [Kubernetes TLS hardening guide](/kubernetes-tls-security-hardening-guide-traefik-nginx/))
- Monitor certificate expiry and alert before expiration
- Enforce HTTP to HTTPS redirects. ingress-nginx already returns a `308` redirect to HTTPS for hosts listed in `tls` (`force-ssl-redirect: "true"` is for when TLS is terminated in front of the controller). Traefik serves plain HTTP unless you enable an entrypoint redirect, for example with the Helm values `ports.web.http.redirections.entryPoint.to=websecure` and `...scheme=https`
- Use strong TLS settings in ingress controller policy
- Restrict ingress access with WAF, IP allow-lists, or authentication where needed

## 9. Common Troubleshooting

### Certificate mismatch or browser warning

- Ensure DNS host matches certificate CN/SAN
- Ensure Ingress host matches TLS host entry
- Ensure `secretName` points to correct secret

### Controller serves its default certificate

- Secret and Ingress must be in the same namespace
- The SNI hostname must match an entry in `tls.hosts`. Test with `openssl s_client -servername`
- Check ingress controller logs:

```sh
kubectl logs -n traefik deploy/traefik
# ingress-nginx:
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller
```

### 404/502 after TLS setup

- Verify service name and port in Ingress backend
- Confirm pods are healthy and service endpoints exist:

```sh
kubectl get endpointslices -n apps -l kubernetes.io/service-name=nginx
```

### Self-signed cert not trusted

- Import your CA cert into local trust store or browser for dev
- For public traffic, use a trusted CA certificate

## 10. The Same TLS Setup With Gateway API

Gateway API is the forward path for new clusters. TLS moves from the Ingress to a `Gateway` listener, which references the same `kubernetes.io/tls` Secret, and an `HTTPRoute` attaches the app. This was tested with Traefik's Gateway API provider (Gateway API v1.7 CRDs, `providers.kubernetesGateway.enabled=true` in the Helm chart):

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: web
  namespace: apps
spec:
  gatewayClassName: traefik
  listeners:
    - name: https
      protocol: HTTPS
      port: 8443 # Traefik maps listeners to its entrypoint ports; most implementations use 443
      hostname: app.example.com
      tls:
        mode: Terminate
        certificateRefs:
          - name: app-example-tls
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: app
  namespace: apps
spec:
  parentRefs:
    - name: web
  hostnames:
    - app.example.com
  rules:
    - backendRefs:
        - name: nginx
          port: 80
```

`kubectl get gateway -n apps` should show `PROGRAMMED True`, and the same `curl`/`openssl s_client` checks from step 6 apply.

## Summary

You now have a complete workflow to configure Kubernetes Ingress TLS: obtain a certificate, create a TLS secret, attach it to an Ingress with a `tls` block, validate HTTPS, and optionally enable end-to-end TLS. The `tls` block is controller-agnostic; with ingress-nginx retired, run it on a maintained controller or carry the same Secret over to a Gateway API listener.

To clean up resources created in this tutorial:

```sh
# Delete the deployment
kubectl delete deploy nginx -n apps

# Delete the service
kubectl delete service nginx -n apps

# Delete the ingress
kubectl delete ingress app-ingress -n apps

# Delete the secret
kubectl delete secret app-example-tls -n apps
```
