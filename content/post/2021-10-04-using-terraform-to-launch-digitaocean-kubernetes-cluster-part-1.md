---
title: "Launch DigitalOcean Kubernetes with Terraform: Part 1"
description: "Use Terraform to launch a DigitalOcean Kubernetes cluster: generate an API token, write the provider and cluster resources, and provision a managed cluster."
author: Eutychus Towett
type: post
date: 2021-10-04T05:24:30+00:00
url: /using-terraform-to-launch-digitaocean-kubernetes-cluster-part-1/
categories:
  - Automation
  - Cloud
  - Kubernetes
tags:
  - automation
  - digital-ocean
  - terraform
---

In this guide we are going to explore how to launch Kubernetes instance in Digital Ocean.

Digital Ocean provides a cost-effective, ready-to-use Kubernetes cluster in minutes so you can focus on building your application.

## Prerequisites

To follow along this guide, you need the following:

1. A Digital Ocean Account with credits. Use [this link](https://m.do.co/c/f779a4b326ce) to create an account with trial credits if you don't have an account
2. Basic Knowledge of Kubernetes
3. Basic knowledge of Terraform
4. A Digital Ocean Token with permissions to create a Kubernetes cluster
5. Optional: `doctl` command installed so we can use to query the DO api. Checkout <https://github.com/digitalocean/doctl/releases> for the latest version for your OS.

## Generating API Access Key

We need an API Access key to access Digital Ocean through the API. Once logged in to the Digital Ocean Dashboard, head over to _API_ -> _Tokens and Keys_ -> _Generate New Token_. Give your Token a name and ensure it has write permissions then click Generate Token:

Copy the generated key and save it somewhere private.

## Writing Terraform Code

### Creating a terraform provider

Use this code to create a terraform provider:

```tf
terraform {
  required_providers {
    digitalocean = {
      source  = "digitalocean/digitalocean"
      version = "~> 2.0"
    }
  }
}

provider "digitalocean" {
  token = var.do_token
}
```

In the above code, we define digital ocean provider from `digitalocean/digitalocean` and version to be above `2.0`. The DigitalOcean (DO) provider is used to interact with the resources supported by DigitalOcean. The provider needs to be configured with the proper credentials before it can be used.

### Creating terraform variables

We need the following variables in our code

1. `do_token` which is the token that we will use to create resources.
2. `name` the name of the cluster. We define this as variable so we can reuse.

```tf
variable "do_token" {}

variable "name" {
  default = "uat-k8s"
}
```

The `do_token` variable is defined as an empty variable so we can supply the value wither as an argument or using the `.tfvars` file.

### Creating the Kubernetes resource

Next let's define the Kubernetes resource. This resource will create a kubernets cluster with the supplied values.

In our example, we are defining a kubernetes resource in the Frakfurt `fra1` region with the name supplied in the variables.

We specify the latest version of kubernetes. To get the latest version slug from kubernetes, use the `doctl` command to query the digital ocean API.

```sh
doctl kubernetes options versions
```

At the time of writing this article, the latest version is `1.21.3-do.0`

Next we define the node pool. The node pool is a group of servers (workers) that will run the containers (pods) in our kubernetes cluster. We can have as many worker nodes as we want. In our case we are defining 2 nodes in our node pool with 2vcpu sand 4gb ram. To get the size specifications, query the digital ocean API using this command:

```sh
doctl kubernetes options sizes
```

Here is the code for the kubernetes cluster resource:

```tf
resource "digitalocean_kubernetes_cluster" "k8s" {
  name   = var.name
  region = "fra1"
  version = "1.21.3-do.0"

  node_pool {
    name = "${var.name}-worker-pool"

    # doctl kubernetes options sizes
    size       = "s-2vcpu-4gb"
    node_count = 2
  }
}
```

### Saving the Access Token to .tfvars

In the above code we expect a variable `do_token` to be supplied with the correct access key to access digital ocean. Let us save it in the file `terraform.tfvars` where terraform will read the variable values. In the file, create a variable `do_token` with the value being the generated access token.

File `terraform.tfvars`:

```tf
do_token = "xxxxxxxxxxxx"
```

## Full code

Here is the full code. Save it to `main.tf`

```tf
terraform {
  required_providers {
    digitalocean = {
      source  = "digitalocean/digitalocean"
      version = "~> 2.0"
    }
  }
}

provider "digitalocean" {
  token = var.do_token
}

variable "do_token" {}

variable "name" {
  default = "uat-k8s"
}

provider "kubernetes" {
  host  = resource.digitalocean_kubernetes_cluster.k8s.endpoint
  token = resource.digitalocean_kubernetes_cluster.k8s.kube_config[0].token
  cluster_ca_certificate = base64decode(
    resource.digitalocean_kubernetes_cluster.k8s.kube_config[0].cluster_ca_certificate
  )
}

resource "digitalocean_kubernetes_cluster" "k8s" {
  name   = var.name
  region = "fra1"
  # Grab the latest version slug from `doctl kubernetes options versions`
  version = "1.21.3-do.0"

  node_pool {
    name = "${var.name}-worker-pool"

    # doctl kubernetes options sizes
    size       = "s-2vcpu-4gb"
    node_count = 2
  }
}
```

## Executing the terraform commands

Let us initialize our code with this:

```sh
terraform init
```

You should see output similar to this:

```sh
$ terraform init

Initializing the backend...

Initializing provider plugins...
- Reusing previous version of digitalocean/digitalocean from the dependency lock file
- Reusing previous version of hashicorp/kubernetes from the dependency lock file
- Using previously-installed digitalocean/digitalocean v2.11.1
- Using previously-installed hashicorp/kubernetes v2.5.0

Terraform has been successfully initialized!

You may now begin working with Terraform. Try running "terraform plan" to see
any changes that are required for your infrastructure. All Terraform commands
should now work.

If you ever set or change modules or backend configuration for Terraform,
rerun this command to reinitialize your working directory. If you forget, other
commands will detect it and remind you to do so if necessary.
```

Then to check whether out code is ok, let's validate. If there is an error in the code it will be caught in this stage.

```sh
$ terraform validate

Success! The configuration is valid.
```

If you get `Success!` like in the above, it means that everything is Ok.

Next let's get the plan. Terraform plan will evaluate the changes to be applied against the resources that exist in digital ocean. The plan will tell you if there is any resource to be created, modified or deleted. Use this command to get the plan:

```sh
terraform plan
```

This is the output of my plan:

```sh
$ terraform plan

Terraform used the selected providers to generate the following execution plan. Resource actions are indicated with the following symbols:
  + create

Terraform will perform the following actions:

  # digitalocean_kubernetes_cluster.k8s will be created
  + resource "digitalocean_kubernetes_cluster" "k8s" {
      + cluster_subnet = (known after apply)
      + created_at     = (known after apply)
      + endpoint       = (known after apply)
      + id             = (known after apply)
      + ipv4_address   = (known after apply)
      + kube_config    = (sensitive value)
      + name           = "uat-k8s"
      + region         = "fra1"
      + service_subnet = (known after apply)
      + status         = (known after apply)
      + surge_upgrade  = true
      + updated_at     = (known after apply)
      + urn            = (known after apply)
      + version        = "1.21.3-do.0"
      + vpc_uuid       = (known after apply)

      + maintenance_policy {
          + day        = (known after apply)
          + duration   = (known after apply)
          + start_time = (known after apply)
        }

      + node_pool {
          + actual_node_count = (known after apply)
          + auto_scale        = false
          + id                = (known after apply)
          + name              = "uat-k8s-worker-pool"
          + node_count        = 2
          + nodes             = (known after apply)
          + size              = "s-2vcpu-4gb"
        }
    }

Plan: 1 to add, 0 to change, 0 to destroy.

Note: You didn't use the -out option to save this plan, so Terraform can't guarantee to take exactly these actions if you run "terraform apply"
now.
```

From the above, I can see that the resources to be created are what I defined.

Next, is applying the changes. Now that everything is as expected let's apply the changes. The application process will modify the resources as shown in the plan.

Use this command to apply:

```sh
terraform apply
```

Apply will show you the plan then pause for output waiting for you to confirm if you really want to apply the changes. Type `yes` to proceed.

You should see an output almost similar to this:

```sh
$ terraform apply

Terraform used the selected providers to generate the following execution plan. Resource actions are indicated with the following symbols:
  + create

Terraform will perform the following actions:

...

Plan: 1 to add, 0 to change, 0 to destroy.

Do you want to perform these actions?
  Terraform will perform the actions described above.
  Only 'yes' will be accepted to approve.

  Enter a value: yes

digitalocean_kubernetes_cluster.k8s: Creating...
digitalocean_kubernetes_cluster.k8s: Still creating... [10s elapsed]

...

digitalocean_kubernetes_cluster.k8s: Creation complete after 7m19s [id=d52770a7-ee69-430d-8069-a3efe54a114f]

Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Congratulation! The cluster is now up and runing.

Go to the Digital Ocean Kubernetes Dashboard and click on the cluster we just created.

Download the kubeconfig file by clicking the `Download Config file` button.

## Accessing the kubernetes cluster

Once the kubeconfig file has been downloaded, export it in the environment using this command:

```sh
export KUBECONFIG=~/Downloads/uat-k8s-kubeconfig.yml
```

Subtitute the `~/Downloads/uat-k8s-kubeconfig.yml` to the path ti your downloaded kubeconifig file.

Get nodes:

```sh
$ kubectl get nodes -o wide

NAME                        STATUS   ROLES    AGE     VERSION   INTERNAL-IP   EXTERNAL-IP     OS-IMAGE                       KERNEL-VERSION          CONTAINER-RUNTIME
uat-k8s-worker-pool-u87d3   Ready    <none>   10m     v1.21.3   10.114.0.4    46.101.237.95   Debian GNU/Linux 10 (buster)   4.19.0-17-cloud-amd64   containerd://1.4.9
uat-k8s-worker-pool-u87dn   Ready    <none>   9m48s   v1.21.3   10.114.0.5    138.197.184.5   Debian GNU/Linux 10 (buster)   4.19.0-17-cloud-amd64   containerd://1.4.9
```

Creating simple nginx deployment:

```sh
$ kubectl create deploy nginx --image nginx:latest

deployment.apps/nginx created
```

Get deployments

```sh
$ kubectl get deployments

NAME    READY   UP-TO-DATE   AVAILABLE   AGE
nginx   1/1     1            1           39s
```

Let us create an nginx service exposed as a node port:

```sh
$ kubectl expose deploy nginx --port 80 --type NodePort

service/nginx exposed
```

Check the service:

```sh
$ kubectl get service

NAME         TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)        AGE
kubernetes   ClusterIP   10.245.0.1      <none>        443/TCP        15m
nginx        NodePort    10.245.96.235   <none>        80:30756/TCP   34s
```

To check if our pod is working as expected, let us port forward it to local `:8080` port.

```sh
$ kubectl port-forward pod/nginx-55649fd747-csvsl 8080:80

Forwarding from 127.0.0.1:8080 -> 80
Forwarding from [::1]:8080 -> 80
Handling connection for 8080
```

Now in your browser head to <http://127.0.0.1:8080/>, you will see nginx welcome page.

Awesome! Our pod is running as expected.

## Clean up

Now that we have confirmed that everything is working as expected, let us clean up.

Deleting the service:

```sh
$ kubectl delete service nginx

service "nginx" deleted
```

Deleting deployment:

```sh
$ kubectl delete deployment nginx

deployment.apps "nginx" deleted
```

### Destroying terraform resources

Whe you no longer need the cluster, you might want to delete to avoind incuring costs.

Use this command to delete the resources:

```sh
terraform destroy
```

Output:

```sh
$ terraform destroy

digitalocean_kubernetes_cluster.k8s: Refreshing state... [id=d52770a7-ee69-430d-8069-a3efe54a114f]

Note: Objects have changed outside of Terraform

Terraform detected the following changes made outside of Terraform since the last "terraform apply":

...

Plan: 0 to add, 0 to change, 1 to destroy.

Do you really want to destroy all resources?
  Terraform will destroy all your managed infrastructure, as shown above.
  There is no undo. Only 'yes' will be accepted to confirm.

  Enter a value: yes

digitalocean_kubernetes_cluster.k8s: Destroying... [id=d52770a7-ee69-430d-8069-a3efe54a114f]
digitalocean_kubernetes_cluster.k8s: Destruction complete after 2s

Destroy complete! Resources: 1 destroyed.
```

## Concusion

Up to this point we have been able to launch a kubernetes cluster with two nodes in Digital Ocean. We also tested launching Nginx Deployment.
