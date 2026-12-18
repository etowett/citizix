---
title: "How to Use Kustomize to Manage Kubernetes Configurations"
description: "Kustomize manages Kubernetes configurations with a template-free, declarative approach. Learn its base and patch overlay layers and deploy a sample app with it."
keywords: ["kustomize", "kubernetes"]
author: Eutychus Towett
type: post
date: 2022-04-22T11:27:55+00:00
lastmod: 2026-11-02T11:38:48+00:00
url: /how-to-use-kustomize-to-manage-kubernetes-configurations/
categories:
  - Containers
  - Kubernetes
tags:
  - kubernetes
  - kustomize
---
Kustomize is used for Kubernetes native configuration management. It introduces a template-free way to customize application configuration that simplifies the use of off-the-shelf applications. Kustomize traverses a Kubernetes manifest to add, remove or update configuration options without forking. It is available both as a standalone binary and as a native feature of `kubectl` as `apply -k`.

Kustomize simplifies deployments by allowing you to create an entire Kubernetes application out of individual pieces without touching the YAML configuration files for the individual components.

Kustomize leverages layering to preserve the base settings of your applications and components by overlaying declarative yaml artifacts (called patches) that selectively override default settings without actually changing the original files.

Kustomize relies on the following system of configuration management layering to achieve reusability:

- **Base Layer** - Specifies the most common resources
- **Patch Layers** - Specifies use case specific resources

In this tutorial, we'll set up kustomize and explore how it works with a sample application deployment.

Also checkout:

- [Getting started with Kubernetes - Kubernetes Components](/getting-started-with-kubernetes-kubernetes-components/ "Getting started with Kubernetes - Kubernetes Components")
- [How to set up Kubernetes Cluster on Ubuntu 22.04 with kubeadm and CRI-O](/how-to-set-up-kubernetes-cluster-on-ubuntu-22-04-with-kubeadm-and-cri-o/ "How to set up Kubernetes Cluster on Ubuntu 22.04 with kubeadm and CRI-O")
- [How to run Grafana Loki with Helm and Kustomize in Kubernetes](/how-to-run-grafana-loki-with-helm-and-kustomize-in-kubernetes/ "How to run Grafana Loki with Helm and Kustomize in Kubernetes")
- [How to Set Up MariaDB in Kubernetes using Helm and Kustomize](/how-to-set-up-mariadb-in-kubernetes-using-helm-and-kustomize/)

## Features of Kustomize

- Purely declarative approach to configuration customization
- Natively built into `kubectl` from version 1.14 (`kubectl apply -k` and `kubectl kustomize`)
- Manage an arbitrary number of distinctly customized Kubernetes configurations
- Available as a standalone binary for extension and integration into other services
- Every artifact that kustomize uses is plain YAML and can be validated and processed as such
- Kustomize encourages a fork/modify/rebase workflow

## Installing Kustomize

Kustomize can be installed by downloading precompiled binaries.

Binaries at various versions for linux, MacOs and Windows are published on the [releases page](https://github.com/kubernetes-sigs/kustomize/releases).

The following [script](https://raw.githubusercontent.com/kubernetes-sigs/kustomize/master/hack/install_kustomize.sh) detects your OS and downloads the appropriate kustomize binary to your current working directory.

```sh
curl -s "https://raw.githubusercontent.com/kubernetes-sigs/kustomize/master/hack/install_kustomize.sh" | bash
```

The script supports `amd64`, `arm64`, `ppc64le` and `s390x`. On macOS or Linux with Homebrew you can also run `brew install kustomize`. Confirm the install with:

```sh
kustomize version
```

If you only need to build and apply overlays, you can skip the standalone binary: `kubectl kustomize <dir>` and `kubectl apply -k <dir>` use the copy of Kustomize built into `kubectl`, which may lag behind the latest standalone release.

## Kubernetes Example

Let's step through how Kustomize works using a deployment scenario involving 2 different environments: `uat`, and `prod`. In this example we'll use `service`, `deployment`, and `horizontal pod autoscaler` resources. All of the environments will use different types of services:

- `uat` - ClusterIP
- `prod`- LoadBalancer

They each will have different HPA settings. This is how directory structure looks:

```sh
➜ tree
.
├── base
│   ├── deployment.yaml
│   ├── hpa.yaml
│   ├── kustomization.yaml
│   └── service.yaml
└── overlays
    ├── prod
    │   ├── hpa.yaml
    │   ├── kustomization.yaml
    │   ├── rollout-replicas.yaml
    │   └── service-loadbalancer.yaml
    └── uat
        ├── hpa.yaml
        └── kustomization.yaml

4 directories, 10 files
```

## Base files

The base folder holds the common resources, such as the standard `deployment.yaml`, `service.yaml`, and `hpa.yaml` resource configuration files. We'll explore each of their contents in the following sections.

`base/deployment.yaml`

```yml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: citiapp
spec:
  selector:
    matchLabels:
      app: citiapp
  template:
    metadata:
      labels:
        app: citiapp
    spec:
      containers:
      - name: app
        image: foo/citiapp:latest
        ports:
        - name: http
          containerPort: 8080
          protocol: TCP
```

`base/service.yaml`

```yml
apiVersion: v1
kind: Service
metadata:
  name: citiapp-service
spec:
  ports:
  - name: http
    port: 8080
  selector:
    app: citiapp
```

`base/hpa.yaml`

```yml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: citiapp-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: citiapp
  minReplicas: 1
  maxReplicas: 5
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 50
```

> The `autoscaling/v2beta2` HPA API was removed in Kubernetes 1.26. Use `autoscaling/v2`, which has been stable since 1.23.

`base/kustomization.yaml`

The `kustomization.yaml` file is the most important file in the base folder and it describes what resources you use.

```yml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

resources:
  - service.yaml
  - deployment.yaml
  - hpa.yaml
```

## Uat Overlay Files

The overlays folder houses environment-specific overlays. It has 2 sub-folders (one for each environment).

`uat/kustomization.yaml`

This file defines which base configuration to reference (under `resources`) and which patches to apply (under `patches`). A patch given as a `path` is a partial YAML file that is merged on top of the matching base resource as a strategic merge patch.

```yml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - ../../base
patches:
  - path: hpa.yaml
```

> Older guides (including the original version of this one) use `bases:` and `patchesStrategicMerge:`. Both are deprecated in Kustomize v5 and print a warning on every build. Run `kustomize edit fix` inside an overlay directory to rewrite an old `kustomization.yaml` to the `resources:` / `patches:` form automatically.

`uat/hpa.yaml`

This file has the same resource name as the one located in the base file. This helps in matching the file for patching. This file also contains important values, such as min/max replicas, for the uat environment.

```yml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: citiapp-hpa
spec:
  minReplicas: 1
  maxReplicas: 2
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 90
```

If you compare the previous `hpa.yaml` file with `base/hpa.yaml`, you'll notice differences in `minReplicas`, `maxReplicas`, and `averageUtilization` values.

## Review Patches

To confirm that your patch config file changes are correct before applying to the cluster, you can run `kustomize build overlays/uat` (or `kubectl kustomize overlays/uat`):

```yml
apiVersion: v1
kind: Service
metadata:
  name: citiapp-service
spec:
  ports:
  - name: http
    port: 8080
  selector:
    app: citiapp
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: citiapp
spec:
  selector:
    matchLabels:
      app: citiapp
  template:
    metadata:
      labels:
        app: citiapp
    spec:
      containers:
      - image: foo/citiapp:latest
        name: app
        ports:
        - containerPort: 8080
          name: http
          protocol: TCP
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: citiapp-hpa
spec:
  maxReplicas: 2
  metrics:
  - resource:
      name: cpu
      target:
        averageUtilization: 90
        type: Utilization
    type: Resource
  minReplicas: 1
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: citiapp
```

The HPA keeps its `scaleTargetRef` from the base, while `maxReplicas` and `averageUtilization` come from the uat patch.

## Apply Patches

Once you have confirmed that your overlays are correct, use the `kubectl apply -k overlays/uat` command to apply the settings to your cluster:

```sh
$ kubectl apply -k overlays/uat

service/citiapp-service created
deployment.apps/citiapp created
horizontalpodautoscaler.autoscaling/citiapp-hpa created
```

After handling the `uat` environment, let us also demo the production environment.

## Define Prod Overlay Files

`prod/hpa.yaml`

In our production `hpa.yaml`, let's say we want to allow up to 10 replicas, with new replicas triggered by a resource utilization threshold of 70% avg CPU usage. This is how that would look:

```yml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: citiapp-hpa
spec:
  minReplicas: 1
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

`prod/rollout-replicas.yaml`

There's also a `rollout-replicas.yaml` file in our production directory which specifies our rolling strategy:

```yml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: citiapp
spec:
  replicas: 10
  strategy:
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 1
    type: RollingUpdate
```

`prod/service-loadbalancer.yaml`

We use this file to change the service type to LoadBalancer.

```yml
apiVersion: v1
kind: Service
metadata:
  name: citiapp-service
spec:
  type: LoadBalancer
```

`prod/kustomization.yaml`

This file operates the same way in the production folder as it does in your base folder: it defines which base file to reference and which patches to apply for your production environment. In this case, it includes two more files: `rollout-replicas.yaml` and `service-loadbalancer.yaml`.

```yml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - ../../base
patches:
  - path: rollout-replicas.yaml
  - path: hpa.yaml
  - path: service-loadbalancer.yaml
```

## Review Prod Patches

Let's see if production values are being applied by running `kustomize build overlays/prod`. In the output, the Service now has `type: LoadBalancer`, the Deployment has `replicas: 10` and the `RollingUpdate` strategy, and the HPA has `maxReplicas: 10` with a 70% CPU target.

Once you have reviewed, apply your overlays to the cluster with:

```sh
$ kubectl apply -k overlays/prod

service/citiapp-service created
deployment.apps/citiapp created
horizontalpodautoscaler.autoscaling/citiapp-hpa created
```

## Understanding Kustomize

### Bases and overlays

Kustomize's configuration transformation approach leverages the use of kustomization layers so that the same base configuration files can be reused across multiple kustomization configurations. It achieves this with the concepts of _bases_ and _overlays_.

- A _base_ is a directory containing a file called `kustomization.yaml`, which can enumerate some set of resources with some customizations that will be applied to them. A base should be declared in the `resources` field of a kustomization file.
- An _overlay_ is a directory that refers to another kustomization directory as its, or one of its, bases.

A base can be thought of as a preliminary step in a pipeline, having no knowledge of the overlays that it is referenced by. After a base is finished processing, it sends its resources as input to the overlay to transform according to the overlay's specification.

The following is an example of a kustomization base:

```yml
# base/kustomization.yaml
resources:
- deployment.yaml
namePrefix: bar-

# base/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx
spec:
  template:
    metadata:
    spec:
      containers:
      - image: nginx
        name: nginx
```

This base could be reused by multiple kustomization overlays. The following is an example of an overlay that could refer to this base:

```yml
# overlay/kustomization.yaml
resources:
- ../base
- configmap.yaml

namePrefix: foo-
```

```yml
# overlay/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: cm
data:
  red: blue
```

Running the command `kustomize build overlay` produces the following output:

```yml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: foo-bar-nginx
spec:
  template:
    metadata:
    spec:
      containers:
      - image: nginx
        name: nginx
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: foo-cm
data:
  red: blue
```

The Deployment received the name prefix `bar-`from the base kustomization, and then another name prefix `foo-` from the overlay kustomization. The ConfigMap only received the name prefix `foo-` because it was declared in the overlay, and thus was processed only by the overlay.

### Generate Secrets and ConfigMaps

You can generate Secrets and ConfigMaps from a file by using the `secretGenerator` or `configMapGenerator` fields in your kustomization file. For example, with an `app.properties` file containing `red=blue`:

```yml
# kustomization.yaml
configMapGenerator:
- name: my-app
  files:
  - app.properties
```

generates the following YAML output:

```yml
apiVersion: v1
kind: ConfigMap
metadata:
  name: my-app-9g5cmf85dg
data:
  app.properties: |
    red=blue
```

The hash suffix on the name changes whenever the file content changes, so Deployments that reference the ConfigMap roll out automatically.

### Edit the kustomization file

Kustomize provides several imperative commands that help you manage your kustomization file.

- To add all the YAML files in your current directory to the kustomization's `resources` field, run the following command:`kustomize edit add resource *.yaml`
- To view the kustomize edit help page and see all the subcommands it offers, run the following command:`kustomize edit -h`
- To get specific help for subcommands, add the subcommand as an argument. For example:`kustomize edit add -h`
