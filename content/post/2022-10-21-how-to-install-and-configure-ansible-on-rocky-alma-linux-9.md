---
title: "How to Install Ansible on Rocky Linux 10 and 9 (AlmaLinux)"
description: "Install Ansible on Rocky Linux 10 or 9 and AlmaLinux with one dnf command, or use EPEL or pipx for the full package, then add an inventory and a first playbook."
author: Eutychus Towett
type: post
date: 2022-10-21T06:14:50+00:00
lastmod: 2026-12-21T15:50:48+00:00
url: /how-to-install-and-configure-ansible-on-rocky-alma-linux-9/
categories:
  - Automation
tags:
  - ansible
  - rocky-linux
  - alma-linux
---

To install Ansible on Rocky Linux 10, Rocky Linux 9, AlmaLinux 10 or AlmaLinux 9, run one command. No extra repository is needed, because `ansible-core` ships in the AppStream repository:

```bash
sudo dnf install -y ansible-core
```

That gives you the `ansible`, `ansible-playbook` and `ansible-galaxy` commands, kept up to date by `dnf`. On Rocky/AlmaLinux 10.3 it installs **ansible-core 2.16**; on Rocky Linux 9.9 it installs **ansible-core 2.14**. If you want the full `ansible` package with its bundled collections, or the newest release, see the EPEL and pipx options below. On **10, EPEL has no `ansible` package**, so pipx is the way to get it there.

Ansible is an open source IT automation engine that automates provisioning, configuration management, application deployment, orchestration, and many other IT processes. It enables infrastructure as code. Ansible automates and simplifies repetitive, complex, and tedious operations. It runs on many Unix-like systems, and can configure both Unix-like systems as well as Microsoft Windows.

Ansible itself is written in Python and has a fairly minimal learning curve. Ansible follows a simple setup procedure and does not depend on any additional software, servers or client daemons. It manages nodes over SSH and is parallel by default.

In this guide, we are going to learn how to install and configure Ansible on Rocky Linux and AlmaLinux 10, with the differences on 9 noted inline. Every install path below was tested on fresh Rocky Linux 10.3, AlmaLinux 10.3 and Rocky Linux 9.9 systems in December 2026.

**Related content:**

- [How to Enable EPEL on Rocky, AlmaLinux and RHEL 8, 9 and 10](/how-to-install-and-enable-epel-repo-on-rocky-alma-linux-9/)
- [SSH – Generating and Working with ssh keys](/generating-and-working-with-ssh-keys/)
- [How to Install and Configure Ansible on Fedora 35](/how-to-install-and-configure-ansible-on-fedora-35/)
- [How to provision Vagrantboxes with Ansible](/how-to-provision-vagrantboxes-with-ansible/)

## Prerequisites

To follow along, ensure you have:

- An up to date Rocky Linux or AlmaLinux 10 or 9 server (this is your **control node**, where you run Ansible)
- A user with `sudo` access
- Access to the internet
- A remote Linux host reachable over SSH to manage (optional, but you need one for section 4)
- Knowledge of Linux terminal

## Table of Content

1. Ensure that the OS packages are up to date
2. Choose an install method
3. Installing Ansible
4. Testing Ansible installation
5. Writing your first playbook

## 1. Ensure that the OS packages are up to date

Before proceeding, it is always recommended to have the system and the installed packages updated.

Use this command to ensure that the system packages are up to date:

```bash
sudo dnf -y update
```

## 2. Choose an install method

Ansible is written in Python, so it needs a Python runtime. You do not have to install it yourself: Rocky/AlmaLinux 10 ships **Python 3.12** and 9 ships **Python 3.9**, and `dnf` pulls in what `ansible-core` needs.

There are three ways to install Ansible. This is what each one gave on fresh systems:

| Method                                 | Rocky Linux / AlmaLinux 10.3 | Rocky Linux 9.9                                | Collections included      |
| -------------------------------------- | ---------------------------- | ---------------------------------------------- | ------------------------- |
| `dnf install ansible-core` (AppStream) | ansible-core 2.16.19         | ansible-core 2.14.18                           | `ansible.builtin` only    |
| `dnf install ansible` (EPEL)           | **not available**            | ansible 7.7.0 (core 2.14.18)                   | Yes, the community bundle |
| `pipx install --include-deps ansible`  | ansible 14.7.0 (core 2.21.7) | ansible 14.7.0 (core 2.21.7), with Python 3.12 | Yes, the community bundle |

Which one to choose:

- **`ansible-core` from AppStream** is the default choice. It is one command, needs no third-party repository, and the distro patches it for you with `dnf update`. Add only the collections you use (see the end of section 3).
- **EPEL `ansible`** is the easy way to get the batteries-included package on **9**. It is older (7.7.0) but still a distro package. On 10 it does not exist; EPEL 10 only packages individual collections such as `ansible-collection-community-general`.
- **pipx** gives you the newest Ansible and all its collections in an isolated virtual environment, on 10 or 9. Use it when you need a feature or module the distro version does not have. You update it yourself with `pipx upgrade`, not with `dnf`.

## 3. Installing Ansible

### Option A: Install ansible-core from AppStream (recommended)

```bash
sudo dnf install -y ansible-core
```

Check the version of Ansible installed on your system using this command. This is from Rocky Linux 10.3:

```bash
$ ansible --version
ansible [core 2.16.19]
  config file = /etc/ansible/ansible.cfg
  configured module search path = ['/root/.ansible/plugins/modules', '/usr/share/ansible/plugins/modules']
  ansible python module location = /usr/lib/python3.12/site-packages/ansible
  ansible collection location = /root/.ansible/collections:/usr/share/ansible/collections
  executable location = /usr/bin/ansible
  python version = 3.12.16 (main, Oct 29 2026, 00:00:00) [GCC 14.4.1 20260724 (Red Hat 14.4.1-3)] (/usr/bin/python3)
  jinja version = 3.1.6
  libyaml = True
```

On Rocky Linux 9.9 the same command installs `ansible [core 2.14.18]` running on Python 3.9.25. AlmaLinux 10.3 gives the same 2.16.19 as Rocky 10.3.

### Option B: Install the full ansible package from EPEL (9 only)

Extra Packages for Enterprise Linux (or EPEL) is a Fedora Special Interest Group that creates, maintains, and manages a high quality set of additional packages for Enterprise Linux. On Rocky Linux and AlmaLinux the `epel-release` package is in the default Extras repository, so you can enable EPEL with:

```bash
sudo dnf install -y epel-release
```

See [How to Enable EPEL on Rocky, AlmaLinux and RHEL](/how-to-install-and-enable-epel-repo-on-rocky-alma-linux-9/) for details, including the CRB repository some EPEL packages need.

We can then install the ansible package that is provided in the EPEL repo using this command:

```bash
sudo dnf install -y ansible
```

On Rocky Linux 9.9 this installed `ansible-7.7.0-1.el9`, which pulls in `ansible-core 2.14.18` from AppStream plus the community collections.

On Rocky/AlmaLinux 10 the same command fails, because EPEL 10 does not ship the `ansible` package:

```text
No match for argument: ansible
Error: Unable to find a match: ansible
```

On 10, install `ansible-core` (Option A) and add the collections you need as EPEL packages, for example:

```bash
sudo dnf install -y epel-release
sudo dnf install -y ansible-core ansible-collection-community-general
```

### Option C: Install the latest Ansible with pipx

Pip can be used to install ansible, but installing into the system Python with `sudo pip` can break packages that `dnf` manages. pipx installs Ansible into its own virtual environment for your user instead.

On **Rocky/AlmaLinux 10**, pipx is in EPEL:

```bash
sudo dnf install -y epel-release
sudo dnf install -y pipx
pipx install --include-deps ansible
pipx ensurepath
```

`--include-deps` matters: the `ansible` package's commands come from its dependency `ansible-core`. Without the flag, pipx only exposes `ansible-community`, and `ansible`, `ansible-playbook` and friends are not on your `PATH`. Open a new shell after `pipx ensurepath` so `~/.local/bin` is on your `PATH`, then check:

```bash
$ ansible --version
ansible [core 2.21.7]
  config file = None
  configured module search path = ['/root/.ansible/plugins/modules', '/usr/share/ansible/plugins/modules']
  ansible python module location = /root/.local/share/pipx/venvs/ansible/lib64/python3.12/site-packages/ansible
  ansible collection location = /root/.ansible/collections:/usr/share/ansible/collections
  executable location = /root/.local/bin/ansible
  python version = 3.12.16 (main, Oct 29 2026, 00:00:00) [GCC 14.4.1 20260724 (Red Hat 14.4.1-3)] (/root/.local/share/pipx/venvs/ansible/bin/python)
  jinja version = 3.1.6
  pyyaml version = 6.0.5 (with libyaml v0.2.6)
```

Upgrade it later with `pipx upgrade --include-injected ansible`.

On **Rocky/AlmaLinux 9**, EPEL 9 has no `pipx` package, and the default Python 3.9 is too old for current Ansible: `pip install ansible` on Python 3.9 stops at ansible 8.7.0 (core 2.15.13). Install Python 3.12 from AppStream and run pipx with it:

```bash
sudo dnf install -y python3.12 python3.12-pip
python3.12 -m pip install --user pipx
python3.12 -m pipx install --include-deps ansible
python3.12 -m pipx ensurepath
```

On Rocky Linux 9.9 that installed the same ansible 14.7.0 (core 2.21.7) as on 10, running on Python 3.12.16.

With the pip-installed releases, `ansible` may print a `CryptographyDeprecationWarning: DSA is deprecated` line before its output. It is a warning from the `cryptography` library, not an error, and the commands still work.

### Adding collections to ansible-core

`ansible-core` only includes the `ansible.builtin` modules. Install other collections with `ansible-galaxy`:

```bash
ansible-galaxy collection install ansible.posix community.general
```

Watch the version: on ansible-core 2.16, the latest `community.general` from Galaxy (14.1.0 at the time of testing) installs, but warns `Collection community.general does not support Ansible version 2.16.19`. If you stay on the distro `ansible-core`, prefer the EPEL collection packages above, which are built to match it (on AlmaLinux 10.3, `ansible-collection-community-general` gave `community.general` 10.7.3 and ran without the warning), or install the full package with pipx.

## 4. Testing Ansible installation

Before you touch a remote server, check that Ansible runs at all with the `ping` module against the implicit `localhost`:

```bash
$ ansible localhost -m ping
localhost | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
```

Ansible uses ssh to connect and execute commands on the remote server. So for Ansible to work, we need to ensure that we can connect to the remote server using ssh.

### Generate an SSH key and copy it to the remote host

To perform password less ssh to the remote server, generate an ssh key (accept the defaults, or set a passphrase):

```bash
ssh-keygen -t ed25519
```

Then copy the id to the remote server. Replace the user and address with your own:

```bash
ssh-copy-id rocky@192.0.2.10
```

### Create an inventory file

Now create an inventory file:

```bash
vim hosts
```

With this content. `server1` is a name you choose, `ansible_host` is the server's address, and `ansible_user` is the SSH user (the older `ansible_ssh_user` still works but is deprecated):

```ini
[servers]
server1 ansible_host=192.0.2.10 ansible_user=rocky
```

Use ping module to test ansible:

```bash
$ ansible -i hosts server1 -m ping
server1 | SUCCESS => {
    "ansible_facts": {
        "discovered_interpreter_python": "/usr/bin/python3"
    },
    "changed": false,
    "ping": "pong"
}
```

`SUCCESS` and `"ping": "pong"` mean Ansible can log in over SSH and run Python on the host.

### Run a command with privilege escalation (sudo)

For commands that need root on the remote host, do not put `sudo` inside the command. Use `-b` (become) and pass the option `--ask-become-pass`. This will ask for the privilege escalation password:

```bash
ansible -i hosts server1 -m ansible.builtin.dnf -a "name=vim-enhanced state=present" -b --ask-become-pass
```

If you log in with a password instead of an SSH key, you also need the `sshpass` program and the `--ask-pass` option.

## 5. Writing your first playbook

Ad-hoc commands are fine for quick checks; real work goes in playbooks. Save this as `first-playbook.yml`:

```yaml
---
- name: First playbook
  hosts: all
  gather_facts: true
  tasks:
    - name: Show the OS
      ansible.builtin.debug:
        msg: "{{ ansible_distribution }} {{ ansible_distribution_version }}"

    - name: Write a file
      ansible.builtin.copy:
        dest: /tmp/hello.txt
        content: "hello from ansible\n"
```

Run it against your inventory:

```bash
$ ansible-playbook -i hosts first-playbook.yml

PLAY [First playbook] **********************************************************

TASK [Gathering Facts] *********************************************************
ok: [server1]

TASK [Show the OS] *************************************************************
ok: [server1] => {
    "msg": "Rocky 10.3"
}

TASK [Write a file] ************************************************************
changed: [server1]

PLAY RECAP *********************************************************************
server1                    : ok=3    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

No remote server yet? Set `hosts: localhost` and add `connection: local` under it, and the same playbook runs on the control node itself with `ansible-playbook first-playbook.yml`.

From here, see how to [create a Linux user using Ansible](/how-to-create-a-linux-user-using-ansible/), or put Ansible to work with [Redis 8 on Rocky Linux 9](/how-to-install-and-secure-redis-8-on-rocky-linux-9-using-ansible/) and [K3s](/how-to-use-ansible-to-setup-and-upgrade-k3s-the-lightweight-kubernetes/).

## Frequently Asked Questions (FAQ)

### What is the difference between ansible and ansible-core?

`ansible-core` is the engine: the `ansible`, `ansible-playbook` and `ansible-galaxy` commands plus the `ansible.builtin` modules. The `ansible` package is `ansible-core` plus a curated bundle of community collections such as `community.general` and `ansible.posix`.

### Can I install Ansible on Rocky Linux 10 from EPEL?

Not the full package. EPEL 10 does not ship `ansible`, only individual collections such as `ansible-collection-community-general`. Install `ansible-core` from AppStream and add those collections, or use pipx.

### Do I need Python on the managed hosts too?

Yes. The control node needs Ansible, and each Linux host you manage needs Python so Ansible can run its modules there. Rocky Linux and AlmaLinux include Python 3 by default.

### Does this work on Rocky Linux 8 or AlmaLinux 8?

The same `sudo dnf install -y ansible-core` command works on 8 as well; on Rocky Linux 8 AppStream offers ansible-core 2.16.3. Rocky/AlmaLinux 8 reaches end of life in May 2029, so use 10 for new control nodes.

## Conclusion

We have managed to install Ansible on Rocky Linux and AlmaLinux 10 and 9, test it with the ping module, connect to a remote server over SSH and run a first playbook. For most people `sudo dnf install -y ansible-core` is all you need; reach for EPEL on 9 or pipx when you want the full collection bundle or the latest release.
