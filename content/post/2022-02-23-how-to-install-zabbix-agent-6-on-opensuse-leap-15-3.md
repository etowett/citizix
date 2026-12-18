---
title: How to Install Zabbix Agent 6 on OpenSUSE Leap 15.3
description: "Install Zabbix Agent 6 on OpenSUSE Leap 15.3: add the repository, install the agent, configure it to talk to the Zabbix server, and open the firewall."
author: Eutychus Towett
type: post
date: 2022-02-23T15:01:40+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-zabbix-agent-6-on-opensuse-leap-15-3/
categories:
  - Monitoring
tags:
  - zabbix

---
A Zabbix agent is a program that runs on a remote machine that needs to be monitored through the Zabbix server. The agent collects the data on the remote server and send back to Zabbix server when requested. Zabbix agent must be installed on all the remote systems that need to be monitor through the Zabbix server.

There are two types of checks:

  * **Passive Check**&nbsp;– Zabbix Agent sent data to server on their request.
  * **Active Check**&nbsp;– Zabbix Agent sends data periodically to server.

In this article, we will learn how to install the Zabbix agent on OpenSUSE Leap 15.3 Server.

Also check:

  * [How to Install Zabbix Agent on Rocky Linux/Alma Linux 8](/how-to-install-zabbix-agent-on-rocky-linux-alma-linux-8/)
  * [How to Install and Configure Zabbix Server 5 on Rocky Linux/Alma Linux 8](/how-to-install-and-configure-zabbix-server-5-on-rocky-linux-alma-linux-8/)
  * [How To Install and Configure Zabbix Agent on Ubuntu 20.04](/how-to-install-and-configure-zabbix-agent-on-ubuntu-20-04/)
  * [How To Install and Configure Zabbix Agent 5 on OpenSUSE Leap 15.3](/how-to-install-and-configure-zabbix-agent-on-opensuse-leap-15-3/ "How To Install and Configure Zabbix Agent 5 on OpenSUSE Leap 15.3")
  * [How to Install and Configure Zabbix Server 6 on Ubuntu 20.04](/how-to-install-and-configure-zabbix-server-6-on-ubuntu-20-04/)

### Table of Content

  1. Ensure that the server is up to date
  2. Install the Zabbix Agent
  3. Configure Zabbix Agent
  4. Adjust firewall for Zabbix
  5. Start and enable the Zabbix agent

### 1. Ensure that the server packages are up to date

Before proceeding, let us make sure that our server packages are up to date with this command:

```sh
sudo zypper refresh
sudo zypper update -y
```

Let us also install some common packages that we will need

```sh
sudo zypper install -y vim
```

### 2. Install the Zabbix Agent

The Zabbix agent packages are not available under the default OpenSUSE repositories. We will need to configure the Zabbix repository in our system before installing the agent.

The latest Zabbix version as at the writing of this article is Zabbix version 5.4. Install the repository configuration package. This package contains yum (software package manager) configuration files.

```sh
sudo rpm -Uvh --nosignature https://repo.zabbix.com/zabbix/6.0/sles/15/x86_64/zabbix-release-6.0-1.sles15.noarch.rpm
sudo zypper --gpg-auto-import-keys refresh 'Zabbix Official Repository'
```

Once the repository is installed, we can install the agent. Use this command:

```sh
sudo zypper install -y zabbix-agent
```

Confirm the software version installed:

```sh
~> rpm -qi zabbix-agent
Name        : zabbix-agent
Version     : 6.0.0
Release     : 1.sles15
Architecture: x86_64
Install Date: Wed Feb 23 14:57:24 2022
Group       : Applications/Internet
Size        : 2185451
License     : GPLv2+
Signature   : RSA/SHA512, Mon Feb 14 14:59:16 2022, Key ID 082ab56ba14fe591
Source RPM  : zabbix-6.0.0-1.sles15.src.rpm
Build Date  : Mon Feb 14 14:26:21 2022
Build Host  : builds.zabbix.lan
Relocations : (not relocatable)
URL         : http://www.zabbix.com/
Summary     : Zabbix Agent
Description :
Old implementation of zabbix agent.
To be installed on monitored systems.
Distribution: (none)
```

### 3. Configure Zabbix Agent

Now, you need to configure the Agent service to allow Zabbix server requests. We will also update the Hostname so we know which server we configured the agent on. Edit the Zabbix agent configuration file by adding the Zabbix server IP.

```sh
sudo vim /etc/zabbix/zabbix_agentd.conf
```

Add this content:

```text
Server=10.70.5.218
ServerActive=10.70.5.218
Hostname=dev-susesrv
```

In the “`Server`” and “`ServerActive`” parameters put the IP address of your Zabbix server or proxy!

### 4.Adjust Firewall for Zabbix

If you have firewall installed and enabled, you will need to allow the Zabbix ports 10050 and 10051. and HTTP service through the firewall. You can allow them with the following command:

```sh
sudo firewall-cmd --permanent --add-port=10050/tcp
sudo firewall-cmd --reload
```

### 5. Start and enable the Zabbix agent

We can now start the agent. Use this command to start:

```sh
sudo systemctl start zabbix-agent
```

Check the status to confirm that it is started.

```sh
~> sudo systemctl status zabbix-agent
● zabbix-agent.service - Zabbix Agent
     Loaded: loaded (/usr/lib/systemd/system/zabbix-agent.service; disabled; vendor preset: disabled)
     Active: active (running) since Wed 2022-02-23 14:59:07 UTC; 4s ago
    Process: 17358 ExecStart=/usr/sbin/zabbix_agentd -c $CONFFILE (code=exited, status=0/SUCCESS)
   Main PID: 17360 (zabbix_agentd)
      Tasks: 6 (limit: 4587)
     CGroup: /system.slice/zabbix-agent.service
             ├─17360 /usr/sbin/zabbix_agentd -c /etc/zabbix/zabbix_agentd.conf
             ├─17361 /usr/sbin/zabbix_agentd: collector [idle 1 sec]
             ├─17362 /usr/sbin/zabbix_agentd: listener #1 [waiting for connection]
             ├─17363 /usr/sbin/zabbix_agentd: listener #2 [waiting for connection]
             ├─17364 /usr/sbin/zabbix_agentd: listener #3 [waiting for connection]
             └─17365 /usr/sbin/zabbix_agentd: active checks #1 [idle 1 sec]

Feb 23 14:59:07 opensusesrv.citizix.com systemd[1]: Starting Zabbix Agent...
Feb 23 14:59:07 opensusesrv.citizix.com systemd[1]: zabbix-agent.service: Supervising process 17360 which is not our child. We'll most likely not notice when it exits.
Feb 23 14:59:07 opensusesrv.citizix.com systemd[1]: Started Zabbix Agent.
```

From the above output, we can confirm that the agent is running. To enable the agent to start on boot, use this command:

```sh
sudo systemctl enable zabbix-agent
```

That is it! You have successfully installed Zabbix Agent on your OpenSUSE Leap 15.3. You can now proceed to add host in Zabbix server to be monitored. Checkout this guide [How to Add Host in Zabbix Server to Monitor](/how-to-add-host-in-zabbix-server-to-monitor/).
