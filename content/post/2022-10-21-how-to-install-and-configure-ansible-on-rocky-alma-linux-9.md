---
title: How to Install and Configure Ansible on Rocky/Alma Linux 9
description: "Install and configure Ansible on Rocky or Alma Linux 9: set up Python and pip, install via the EPEL repo or pip, then test SSH access with the ping module."
author: Eutychus Towett
type: post
date: 2022-10-21T06:14:50+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-and-configure-ansible-on-rocky-alma-linux-9/
categories:
  - Automation
tags:
  - ansible

---
Ansible is an open source IT automation engine that automates provisioning, configuration management, application deployment, orchestration, and many other IT processes. It enables infrastructure as code. Ansible automates and simplifies repetitive, complex, and tedious operations. It runs on many Unix-like systems, and can configure both Unix-like systems as well as Microsoft Windows.

Ansible itself is written in Python and has a fairly minimal learning curve. Ansible follows a simple setup procedure and does not depend on any additional software, servers or client daemons. It manages nodes over SSH and is parallel by default.

In this guide, we are going to learn how to Install and Configure Ansible on Rocky Linux/CentOS 8.

#### Related content

  * [How to Install and Configure Ansible on Rocky Linux/Alma Linux 8](/how-to-install-and-configure-ansible-on-rocky-linux-centos-8/ "How to Install and Configure Ansible on Rocky Linux/Alma Linux 8")
  * [How to Install Python 2 and Python 3 on Fedora 35](/how-to-install-python-2-and-python-3-on-fedora-35/)
  * [How to Install and Configure Ansible on Fedora 35](/how-to-install-and-configure-ansible-on-fedora-35/)
  * [How to provision Vagrantboxes with Ansible](/how-to-provision-vagrantboxes-with-ansible/)

## Prerequisites

To follow along, ensure you have:

  * An up to date Rocky/Alma Linux 9 Server
  * Access to the internet
  * Knowledge of Linux terminal

## Table of Content

  1. Ensure that the OS packages are up to date
  2. Installing Python on Rocky Linux/Centos 8 Server
  3. Installing Ansible
  4. Testing Ansible installation

## 1. Ensure that the OS packages are up to date

Before proceeding, it is always recommended to have the system and the installed packages updated.

Use this command to ensure that the system packages are up to date:

```sh
sudo dnf -y update
```

## 2. Installing Python on Rocky Linux/Centos 8 Server

Ansible is written in Python. Since python programs are interpreted, they always need the python runtime available for them to run. Ansible is not an exception, we need Python to exist for us to run Ansible. Ansible works for both Python 2 and Python 3.

Use this to install python3 on the server:

```sh
sudo dnf install -y python3
```

Pip is a package manager for Python. We can use pip to manage python python packages and their dependencies. We will also need pip to Install ansible. Use these commands to install pip:

```sh
sudo dnf -y install python3-pip
```

It is also recommended to have the latest version of pip installed. Use this command to upgrade pip

```sh
sudo pip3 install --upgrade pip
```

## 3. Installing Ansible

There are two ways we can use to install Ansible in our system.

#### i. Install ansible Using EPEL repo

Extra Packages for Enterprise Linux (or EPEL) is a Fedora Special Interest Group that creates, maintains, and manages a high quality set of additional packages for Enterprise Linux. Add EPEL repository to your Rocky Linux/Centos 8 system using this command:

```sh
sudo dnf -y install https://dl.fedoraproject.org/pub/epel/epel-release-latest-9.noarch.rpm
```

We can then install ansible that is provided in the EPEL repo using this command:

```sh
sudo dnf install ansible
```

Check the version of Ansible installed on your system using this command:

```sh
$ ansible --version

ansible [core 2.12.2]
  config file = /etc/ansible/ansible.cfg
  configured module search path = ['/home/eutychus/.ansible/plugins/modules', '/usr/share/ansible/plugins/modules']
  ansible python module location = /usr/lib/python3.9/site-packages/ansible
  ansible collection location = /home/eutychus/.ansible/collections:/usr/share/ansible/collections
  executable location = /usr/bin/ansible
  python version = 3.9.10 (main, Feb  9 2022, 00:00:00) [GCC 11.2.1 20220127 (Red Hat 11.2.1-9)]
  jinja version = 2.11.3
  libyaml = True
```

#### Install ansible using pip

Pip can be used to install ansible on our system.

```sh
pip3 install ansible --user
```

Since I already installed ansible in my case, I get this

```sh
$ pip3 install ansible --user
Requirement already satisfied: ansible in /usr/lib/python3.6/site-packages (2.9.25)
Requirement already satisfied: jinja2 in /usr/lib/python3.6/site-packages (from ansible) (2.10.1)
Requirement already satisfied: PyYAML in /usr/lib64/python3.6/site-packages (from ansible) (3.12)
Requirement already satisfied: cryptography in /usr/lib64/python3.6/site-packages (from ansible) (3.2.1)
Requirement already satisfied: six>=1.4.1 in /usr/lib/python3.6/site-packages (from cryptography->ansible) (1.11.0)
Requirement already satisfied: cffi!=1.11.3,>=1.8 in /usr/lib64/python3.6/site-packages (from cryptography->ansible) (1.11.5)
Requirement already satisfied: MarkupSafe>=0.23 in /usr/lib64/python3.6/site-packages (from jinja2->ansible) (0.23)
Requirement already satisfied: pycparser in /usr/lib/python3.6/site-packages (from cffi!=1.11.3,>=1.8->cryptography->ansible) (2.14)
```

## 4. Testing Ansible installation

Ansible uses ssh to connect and execute commands on the remote server. So for Ansible to work, we need to ensure that we can connect to the remote server using ssh.

To perform password less ssh to the remote server, use this command to generate ssh key:

```sh
$ ssh-keygen
Generating public/private rsa key pair.
Enter file in which to save the key (/home/rocky/.ssh/id_rsa):
Enter passphrase (empty for no passphrase):
Enter same passphrase again:
Your identification has been saved in /home/rocky/.ssh/id_rsa.
Your public key has been saved in /home/rocky/.ssh/id_rsa.pub.
The key fingerprint is:
SHA256:vRdPlegZg17H4aMt30jQsiTYe0Jnh0zErhnSnuUQj3g rocky@ip-10-2-40-54.us-west-2.compute.internal
The key's randomart image is:
+---[RSA 3072]----+
|           oo  . |
|         o.ooo+ o|
|        .o+*O=o*.|
|        ooE**=B..|
|        S++X+=o. |
|          =+.=o..|
|          . . o..|
|           .     |
|                 |
+----[SHA256]-----+
```

The copy the id to the remote server:

```sh
ssh-copy-id fedora@10.2.40.182
```

Now create an inventory file:

```sh
vim hosts
```

With this content:

```text
10.2.40.182 ansible_ssh_user=fedora
```

Use ping module to test ansible:

```sh
$ ansible  -i hosts 10.2.40.182 -m ping
10.2.40.182 | SUCCESS => {
    "ansible_facts": {
        "discovered_interpreter_python": "/usr/bin/python"
    },
    "changed": false,
    "ping": "pong"
}
```

For commands that need sudo, pass the option `--ask-become-pass`. This will ask for privilege escalation password. This may require installation of the `sshpass` program.

```sh
$ ansible  -i hosts 10.2.40.182 -m command -a "sudo yum install vim"  --ask-become-pass
BECOME password:
[WARNING]: Consider using 'become', 'become_method', and 'become_user' rather than running sudo

10.2.40.182 | CHANGED | rc=0 >>
Last metadata expiration check: 0:23:39 ago on Wed 03 Nov 2021 08:35:14 PM UTC.
Package vim-enhanced-2:8.2.3512-1.fc34.x86_64 is already installed.
Dependencies resolved.
Nothing to do.
Complete!
```

## Conclusion

We have managed to install Ansible and test connection to a remote server in this guide.
