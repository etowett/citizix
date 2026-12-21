---
title: "Set Up and Upgrade K3s Lightweight Kubernetes with Ansible"
description: "Use Ansible to set up and upgrade K3s, the lightweight Kubernetes: build an inventory, automate master and node installs, and run upgrades across the cluster."
date: 2025-01-20T00:07:52+03:00
lastmod: 2026-07-27T17:13:30+00:00
author: Eutychus Towett
type: post
url: /how-to-use-ansible-to-setup-and-upgrade-k3s-the-lightweight-kubernetes/
categories:
  - Kubernetes
  - Automation
tags:
  - k3s
  - ansible
---
Kubernetes is an open-source container orchestration system for automating software deployment, scaling, and management. Google originally designed Kubernetes, but the Cloud Native Computing Foundation now maintains the project. It groups containers that make up an application into logical units for easy management and discovery.

K3S is a certified lightweight kubernetes built for IoT & Edge Computing. K3s is a highly available, certified Kubernetes distribution designed for production workloads in unattended, resource-constrained, remote locations or inside IoT appliances. K3s is packaged as a single <50MB binary that reduces the dependencies and steps needed to install, run and auto-update a production Kubernetes cluster.

In this guide, we will learn how to use ansible to automate the set up and upgrade process of k3s.

Checkout these related posts:

- [How to Setup a Kubernetes Cluster with K3S in Rocky Linux 8/9](/how-to-setup-a-kubernetes-cluster-with-k3s-in-rocky-linux-8/)
- [How to Install CRI-O Container Runtime on Ubuntu 20.04](/how-to-install-cri-o-container-runtime-on-ubuntu-20-04/)
- [How to set up Kubernetes Cluster on Ubuntu 20.04 with kubeadm and CRI-O](/how-to-set-up-kubernetes-cluster-on-ubuntu-20-04-with-kubeadm-and-cri-o/)

## Prerequisites

To follow along, you need the followjing

- At least one master and one node server to set up k3s in
- Ansible set up locally (on Rocky Linux or AlmaLinux, see [how to Install Ansible on Rocky Linux 10 and 9 (AlmaLinux)](/how-to-install-and-configure-ansible-on-rocky-alma-linux-9/))
- SSH access to all nodes

## Set up inventory file

We will need an investory file to define how we access our clusters. This inventory file defines a master and two k3s nodes.

I prefer my inventory as yaml file because it is readable, save the file under `inventory/hosts.yml`.

```yml
all:
  hosts:
    localhost:
      ansible_ssh_host: 127.0.0.1
      ansible_connection: local
    master:
      ansible_ssh_host: 10.2.11.10
      ansible_ssh_user: admin
      ansible_ssh_port: 22
      ansible_ssh_private_key_file: ~/.ssh/id_rsa
    k8s_node1:
      ansible_ssh_host: 10.2.11.11
      ansible_ssh_user: admin
      ansible_ssh_port: 5722
      ansible_ssh_private_key_file: ~/.ssh/id_rsa
    k8s_node2:
      ansible_ssh_host: 10.2.11.12
      ansible_ssh_user: admin
      ansible_ssh_port: 5722
      ansible_ssh_private_key_file: ~/.ssh/id_rsa
  children:
    k8s_cluster:
      hosts:
        master:
        k8s_node1:
        k8s_node2:
    k8s_masters:
      hosts:
        master:
    k8s_nodes:
      hosts:
        k8s_node1:
        k8s_node2:
```

## Setting up kubernetes

To set up our cluster, we need to do the following:

- set up the master
- copy the kubeconfig file
- For each of the node, we need to copy the k3s node token and use it to set it up

To set up the master, we use the `curl -sfL https://get.k3s.io | sh -` command. Since we want this to be idempotent, we mark tha it creates the `/etc/rancher/k3s/k3s.yaml` file

```yml
- name: Install k3s master
  shell: |
    curl -sfL https://get.k3s.io | sh -
  args:
    creates: /etc/rancher/k3s/k3s.yaml
```

Next, we copy the kubeconfig file if it doesn't exist

```yml
- name: Check if kubeconfig exists on local machine
  stat:
    path: ~/.kube/citizix_config
  register: kubeconfig_status
  delegate_to: localhost
  run_once: true
  become: no

- name: Copy kubeconfig to local machine
  fetch:
    src: /etc/rancher/k3s/k3s.yaml
    dest: ~/.kube/citizix_config
    flat: yes
  when: not kubeconfig_status.stat.exists
```

Finally, in the nodes, we get the node token from master and set it up

```yml
- name: Get master node token
  shell: "cat /var/lib/rancher/k3s/server/node-token"
  register: master_token
  delegate_to: master

- name: Install k3s worker
  shell: |
    curl -sfL https://get.k3s.io | K3S_URL=https://{{ hostvars['master'].ansible_ssh_host }}:6443 K3S_TOKEN={{ master_token.stdout }} sh -
  args:
    creates: /etc/rancher/k3s/k3s.yaml
```

Here is the full playbook. Save it as `k3s-setup.yml`

```yml
---
- hosts: k8s_masters
  become: yes
  tasks:
    - name: Install k3s master
      shell: |
        curl -sfL https://get.k3s.io | sh -
      args:
        creates: /etc/rancher/k3s/k3s.yaml

    - name: Check if kubeconfig exists on local machine
      stat:
        path: ~/.kube/citizix_config
      register: kubeconfig_status
      delegate_to: localhost
      run_once: true
      become: no

    - name: Copy kubeconfig to local machine
      fetch:
        src: /etc/rancher/k3s/k3s.yaml
        dest: ~/.kube/citizix_config
        flat: yes
      when: not kubeconfig_status.stat.exists

- hosts: k8s_nodes
  become: yes
  tasks:
    - name: Get master node token
      shell: "cat /var/lib/rancher/k3s/server/node-token"
      register: master_token
      delegate_to: master

    - name: Install k3s worker
      shell: |
        curl -sfL https://get.k3s.io | K3S_URL=https://{{ hostvars['master'].ansible_ssh_host }}:6443 K3S_TOKEN={{ master_token.stdout }} sh -
      args:
        creates: /etc/rancher/k3s/k3s.yaml
```

Use the `ansible-playbook` command to run the playbook.

```sh
ansible-playbook -i inventory/hosts.yml k3s-setup.yml -vv
```

This should create the cluster

Confirm that it is working fine

```sh
export KUBECONFIG=~/.kube/citizix_config

$ kubectl get no

NAME                    STATUS   ROLES                  AGE   VERSION
k8s-master              Ready    control-plane,master   83d   v1.30.6+k3s1
node-1.citizix.com   Ready    <none>                    60d   v1.30.6+k3s1
node-2.citizix.com   Ready    <none>                    60d   v1.30.6+k3s1
```

## Upgrading kubernetes

If you have an existing cluster that you would want to upgrade, you can automate the process with ansible.

It is important to node that this involves a minimal downtime, it is important to schedule upgrades during maintenance windows. Also consider backing up important data in case things doesn't go right.

The upgrade process involves:

- Stopping the k3s service
- Stopping the k3s agent
- Upgrading the master
- For nodes, we need the master token

To upgrade the master, stop the `k3s`, `k3s-agent` services then run the upgrade command

```yml
- name: Stop k3s service on master
  ansible.builtin.systemd:
    name: k3s
    state: stopped
  when: "'k8s-masters' in group_names"

- name: Stop k3s-agent service on worker nodes
  ansible.builtin.systemd:
    name: k3s-agent
    state: stopped
  when: "'k8s-nodes' in group_names"

- name: Upgrade k3s on master
  shell: |
    curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION="{{ k3s_version }}" sh -
  when: "'k8s-masters' in group_names"
```

To upgrade the nodes, get the master node token, then run the upgrade command

```yml
- name: Get master node token
  shell: "cat /var/lib/rancher/k3s/server/node-token"
  register: master_token
  delegate_to: master
  run_once: true

- name: Upgrade k3s on worker nodes
  shell: |
    curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION="{{ k3s_version }}" K3S_URL=https://{{ hostvars['master']['ansible_ssh_host'] }}:6443 K3S_TOKEN={{ master_token.stdout }} sh -
  when: "'k8s-nodes' in group_names"
```

Finally start the stopped services

```yml
- name: Start k3s service on master
  ansible.builtin.systemd:
    name: k3s
    state: started
  when: "'k8s-masters' in group_names"

- name: Start k3s-agent service on worker nodes
  ansible.builtin.systemd:
    name: k3s-agent
    state: started
  when: "'k8s-nodes' in group_names"
```

Here is the full playbook, save it under `k3s-upgrade.yml`

```yml
---
- name: Upgrade k3s cluster to latest defined version
  hosts: k8s-cluster
  become: yes
  vars:
    k3s_version: "v1.32.0+k3s1"
  tasks:
    - name: Stop k3s service on master
      ansible.builtin.systemd:
        name: k3s
        state: stopped
      when: "'k8s-masters' in group_names"

    - name: Stop k3s-agent service on worker nodes
      ansible.builtin.systemd:
        name: k3s-agent
        state: stopped
      when: "'k8s-nodes' in group_names"

    - name: Upgrade k3s on master
      shell: |
        curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION="{{ k3s_version }}" sh -
      when: "'k8s-masters' in group_names"

    - name: Get master node token
      shell: "cat /var/lib/rancher/k3s/server/node-token"
      register: master_token
      delegate_to: master
      run_once: true

    - name: Upgrade k3s on worker nodes
      shell: |
        curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION="{{ k3s_version }}" K3S_URL=https://{{ hostvars['master']['ansible_ssh_host'] }}:6443 K3S_TOKEN={{ master_token.stdout }} sh -
      when: "'k8s-nodes' in group_names"

    - name: Start k3s service on master
      ansible.builtin.systemd:
        name: k3s
        state: started
      when: "'k8s-masters' in group_names"

    - name: Start k3s-agent service on worker nodes
      ansible.builtin.systemd:
        name: k3s-agent
        state: started
      when: "'k8s-nodes' in group_names"
```

Use the `ansible-playbook` command to run the playbook.

```sh
ansible-playbook -i inventory/hosts.yml k3s-upgrade.yml -vv
```

This should create the cluster

## Conclusion and Next Steps

We managed to create and upgrade a k3s cluster in this guide. Once it is running, you can extend your cluster with monitoring tools like Prometheus or logging solutions like Fluentd.
