---
title: "Redirect www to non-www in Traefik Kubernetes Ingress"
description: "Redirect www to non-www traffic in a Traefik Kubernetes ingress using an IngressRoute and a redirectRegex Middleware, with ready-to-use YAML snippets you apply."
author: Eutychus Towett
type: post
date: 2024-03-14T09:20:02+03:00
url: /how-to-redirect-www-to-non-www-traffic-in-traefik-kubernetes-ingress/
categories:
  - Kubernetes
tags:
  - traefik
  - kubernetes
---

When using Traefik as your Kubernetes ingress controller you might want to redirect any requests to your top-level www domain (for instance `www.citizix.com`) to its non-www variant (`citizix.com`). You can use this snippet to create a Traefik `IngressRoute` and Traefik `Middleware` that will do just that.

If you want to redirect one or multiple websites individually from non-www to www in Traefik (or vice versa), you just need to define one (or two) middleware in the dynamic configuration file!

## Prerequisites

- A running instance of Traefik v2 in a Kubernetes cluster
- `kubectl` access to the Kubernetes cluster
- External IP address of the server/VM for testing

## Snippet

Create the `Middleware`

```yml
---
apiVersion: traefik.containo.us/v1alpha1
kind: Middleware
metadata:
  name: redirect-www
  namespace: citizix
spec:
  redirectRegex:
    regex: "^https?://www.citizix.com(.*)"
    replacement: "https://citizix.com$1"
    permanent: true
```

Then add an `IngressRoute`:

```yml
---
apiVersion: traefik.containo.us/v1alpha1
kind: IngressRoute
metadata:
  name: ingressroute
  namespace: citizix
spec:
  entryPoints:
    - web
    - websecure
  routes:
    - match: Host(`www.citizix.com`)
      kind: Rule
      services:
        - name: citizix-app
          port: 80
      middlewares:
        - name: redirect-www
```

This is how the `Ingress` for the site looks like

```yml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod-issuer
  labels:
    app.kubernetes.io/instance: citizix
    app.kubernetes.io/name: citizix-app
    argocd.argoproj.io/instance: citizix
  name: citizix-app
  namespace: citizix
spec:
  ingressClassName: traefik
  rules:
    - host: citizix.com
      http:
        paths:
          - backend:
              service:
                name: citizix-app
                port:
                  number: 80
            path: /
            pathType: ImplementationSpecific
  tls:
    - hosts:
        - citizix.com
        - www.citizix.com
      secretName: citizix-tls
```

## Try it out

Try it out with

```sh
$ curl -v https://citizix.com/ --resolve citizix.com:443:{your server IP}

301 Moved Permanently
Location: https://citizix.com/
```

Checkout these as well

- [Traefik Ingress Annotations](https://doc.traefik.io/traefik/v1.6/configuration/backends/kubernetes/#general-annotations)
