---
title: "Install Docker on Rocky/AlmaLinux 8 Using Ansible"
description: "Install and configure Docker on Rocky Linux 8 and AlmaLinux 8 with Ansible: remove old packages, add the Docker repo, install the engine, and start the service."
author: Eutychus Towett
type: post
date: 2022-01-25T20:25:21+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /using-ansible-to-install-and-configure-docker-in-rocky-linux-8-alma-linux-8/
categories:
  - Automation
  - Containers
tags:
  - ansible
  - docker
---
Docker is an open source containerization platform. It enables developers to package applications into containers—standardized executable components combining application source code with the operating system (OS) libraries and dependencies required to run that code in any environment.

In this guide we will learn how to install docker using ansible on a Rocky Linux 8 instance.

### Related content

- [How to install Docker Engine in Debian 11 using Ansible](/how-to-install-docker-engine-in-debian-11-using-ansible/ "How to install Docker Engine in Debian 11 using Ansible")
- [How to install and configure docker in Rocky Linux/Alma Linux 9](/how-to-install-and-configure-docker-in-alma-linux-9/)
- [How to install and configure docker In Rocky Linux/Centos 8](/how-to-install-and-configure-docker-in-centos-8/)
- [How to install and configure docker In Fedora 34/35](/how-to-install-and-configure-docker-in-fedora-34-35/)
- [How to Install and Use Docker Engine on Ubuntu 26.04 LTS](/how-to-install-and-use-docker-on-ubuntu-26-04/)

## Ensure that the server packages are updated

It is always a good practice to ensure that the server packages are up dated. Use this task to achieve that:

```yml
- name: Upgrade all packages on servers
  dnf:
    name: "*"
    state: latest
```

## Uninstall old docker versions

If older versions of docker are installed in the system, uninstall them, along with associated dependencies.

```yml
- name: Uninstall old versions
  dnf:
    name:
      - docker-client
      - docker-client-latest
      - docker-common
      - docker-latest
      - docker-latest-logrotate
      - docker-logrotate
      - docker-engine
    state: absent
```

## Set up docker repository

The docker packages are not found in the default Rocky Linux repositories. You need to set up the Docker repository when installing docker in a new system.

Install the `yum-utils` package (which provides the `yum-config-manager` utility) and set up the **stable** repository.

```yml
- name: Set up docker repository
  shell: |
    dnf install -y yum-utils
    yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
  args:
    warn: no
```

## Install the latest version of Docker Engine and containerd

Once the repositories have been added, we can install the docker engine. This task will also install the command line client and the containerd engine.

We are also notifying a handler to start and enable docker. The handlers will be run after the tasks are completed.

```yml
- name: Install the latest version of Docker Engine and containerd
  dnf:
    name:
      - docker-ce
      - docker-ce-cli
      - containerd.io
  notify: Start and enable docker
```

## Add the current user to the docker group

Docker will not work for no-root users or without sudo. To use docker without Sudo, add the current user to the docker group.

```yml
- name: Add the current user to the docker group
  user:
    name: rocky
    groups: docker
    append: yes
```

## Set up handlers

Handlers are tasks that only run when a change is mad. We are using handlers in our playbook to start and enable the docker service on boot.

```yml
- name: Start and enable docker
  systemd:
    name: docker
    state: started
    enabled: yes
```

## Full Playbook

This is the full playbook to install and set up docker in Rocky Linux 8. I have it saved as `docker-rocky.yaml`.

```yml
---
- name: Install docker in Rocky
  hosts: rockylinuxsrv
  gather_facts: false
  become: true
  tasks:
    - name: Upgrade all packages on servers
      dnf:
        name: "*"
        state: latest

    - name: Uninstall old versions
      dnf:
        name:
          - docker-client
          - docker-client-latest
          - docker-common
          - docker-latest
          - docker-latest-logrotate
          - docker-logrotate
          - docker-engine
        state: absent

    - name: Set up docker repository
      shell: |
        dnf install -y yum-utils
        yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
      args:
        warn: no

    - name: Install the latest version of Docker Engine and containerd
      dnf:
        name:
          - docker-ce
          - docker-ce-cli
          - containerd.io
      notify: Start and enable docker

    - name: Add the current user to the docker group
      user:
        name: rocky
        groups: docker
        append: yes

  handlers:
    - name: Start and enable docker
      systemd:
        name: docker
        state: started
        enabled: yes
```

## Run the playbook

To run the playbook you need to have ansible installed. On a Rocky Linux or AlmaLinux control node, follow [how to Install Ansible on Rocky Linux 10 and 9 (AlmaLinux)](/how-to-install-and-configure-ansible-on-rocky-alma-linux-9/). Otherwise, install ansible with this pip command:

```sh
sudo pip install ansible
```

You also need to define a hosts file with definition to the server to run the tasks against. This is my hosts file. Save it as `hosts.yaml`

```yml
all:
  hosts:
    rockylinuxsrv:
      ansible_ssh_host: 10.2.11.10
      ansible_ssh_user: rocky
      ansible_ssh_private_key_file: ~/.ssh/devops.pem
```

We can finally run the playbook with this command:

```sh
ansible-playbook -i hosts.yaml docker-rocky.yaml -vv
```
