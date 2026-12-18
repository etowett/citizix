---
title: "Install and Configure Zabbix Agent on openSUSE Leap 15.3"
description: "Zabbix agent on OpenSUSE Leap 15.3: add the official Zabbix 5.4 repo, set Server, ServerActive and Hostname, open port 10050, and enable the agent service."
keywords:
  [
    "zabbix agent",
    "opensuse leap 15.3",
    "zabbix monitoring",
    "sles 15",
    "monitoring agent",
    "zabbix 5",
    "opensuse zabbix",
    "server monitoring",
  ]
url: /how-to-install-and-configure-zabbix-agent-on-opensuse-leap-15-3/
author: Eutychus Towett
type: post
date: 2022-01-22T14:19:25+00:00
lastmod: 2026-02-04T09:40:44+00:00
categories:
  - Monitoring
  - Linux
  - DevOps
tags:
  - zabbix
  - opensuse
  - monitoring
  - devops
---

The **Zabbix agent** runs on hosts you want to monitor and collects metrics (CPU, memory, disk, network, etc.) for the Zabbix server. The agent must be installed on every host you add to Zabbix. It supports two check types: **passive** (the server asks the agent for data) and **active** (the agent pushes data to the server on a schedule).

This guide shows how to install and configure the Zabbix agent on **OpenSUSE Leap 15.3** using the official Zabbix repository (Zabbix 5.4). For Zabbix 6, see the related article below.

<!--more-->

## Prerequisites

- OpenSUSE Leap 15.3 server with root or sudo access
- IP address of your Zabbix server or proxy (for `Server` and `ServerActive`)
- Hostname you will use when adding the host in Zabbix (must match the agent’s `Hostname`)

## Related Articles

- [How to Add Host in Zabbix Server to Monitor](/how-to-add-host-in-zabbix-server-to-monitor/)
- [How to Install Zabbix Agent 6 on OpenSUSE Leap 15.3](/how-to-install-zabbix-agent-6-on-opensuse-leap-15-3/)
- [How to Install Zabbix Agent on Rocky Linux/Alma Linux 8](/how-to-install-zabbix-agent-on-rocky-linux-alma-linux-8/)
- [How to Install and Configure Zabbix Agent on Ubuntu 20.04](/how-to-install-and-configure-zabbix-agent-on-ubuntu-20-04/)
- [How to Install and Configure Zabbix Server 6 on Ubuntu 20.04](/how-to-install-and-configure-zabbix-server-6-on-ubuntu-20-04/)

## 1. Update System Packages

Refresh repositories and update the system:

```sh
sudo zypper refresh
sudo zypper update -y
```

Optionally install useful tools:

```sh
sudo zypper install -y vim
```

## 2. Install the Zabbix Agent

The Zabbix agent is not in the default OpenSUSE repositories. Add the official Zabbix repository for SLES 15 / Leap 15 (this guide uses Zabbix 5.4):

```sh
sudo rpm -Uvh --nosignature https://repo.zabbix.com/zabbix/5.4/sles/15/x86_64/zabbix-release-5.4-1.sles15.noarch.rpm
sudo zypper --gpg-auto-import-keys refresh 'Zabbix Official Repository'
```

Install the agent:

```sh
sudo zypper install -y zabbix-agent
```

Verify the installed version:

```text
$ rpm -qi zabbix-agent
Name        : zabbix-agent
Version     : 5.4.9
Release     : 1.sles15
Architecture: x86_64
Summary     : Zabbix Agent
```

## 3. Configure the Zabbix Agent

Edit the agent configuration and set the Zabbix server address and this host’s name:

```sh
sudo vim /etc/zabbix/zabbix_agentd.conf
```

Set these parameters (use your Zabbix server or proxy IP and a hostname that matches what you will use in Zabbix):

```conf
Server=10.70.5.218
ServerActive=10.70.5.218
Hostname=dev-susesrv
```

- **Server:** Comma-separated list of server/proxy IPs allowed to request data (passive checks).
- **ServerActive:** Comma-separated list of server/proxy IPs for active checks (agent pushes data).
- **Hostname:** Must match the host name you configure in the Zabbix frontend when adding this host.

Save and exit.

## 4. Adjust Firewall for Zabbix

The agent listens on **port 10050/tcp**. If firewalld is enabled, open it:

```sh
sudo firewall-cmd --permanent --add-port=10050/tcp
sudo firewall-cmd --reload
```

(Only the Zabbix server needs port 10051; agents use 10050.)

## 5. Start and Enable the Zabbix Agent

Start the agent and enable it at boot:

```sh
sudo systemctl start zabbix-agent
sudo systemctl enable zabbix-agent
```

Check that it is running:

```sh
sudo systemctl status zabbix-agent
```

You should see `Active: active (running)`.

## Next Steps

Add this host in the Zabbix frontend using the same **Hostname** as in the config (e.g. `dev-susesrv`), and link it to the Zabbix server’s interface. See [How to Add Host in Zabbix Server to Monitor](/how-to-add-host-in-zabbix-server-to-monitor/) for the exact steps. After the host is added and the server can reach the agent, items will start collecting data.
