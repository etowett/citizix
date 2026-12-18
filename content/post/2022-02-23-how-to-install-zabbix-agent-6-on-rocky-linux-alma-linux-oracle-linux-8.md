---
title: "Install Zabbix Agent 6 on Rocky/Alma/Oracle Linux 8"
description: "Install Zabbix Agent 6 on Rocky Linux, Alma Linux and Oracle Linux 8: add the repo, install the agent, and configure it to report data to the Zabbix server."
author: Eutychus Towett
type: post
date: 2022-02-23T14:42:52+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-zabbix-agent-6-on-rocky-linux-alma-linux-oracle-linux-8/
categories:
  - Monitoring
tags:
  - zabbix

---
A Zabbix agent is a program that runs on a remote machine that needs to be monitored through the Zabbix server. The agent collects the data on the remote server and send back to Zabbix server when requested. Zabbix agent must be installed on all the remote systems that need to be monitor through the Zabbix server.

There are two types of checks:

  * **Passive Check**&nbsp;– Zabbix Agent sent data to server on their request.
  * **Active Check**&nbsp;– Zabbix Agent sends data periodically to server.

In this article, we will learn how to install the Zabbix agent in RHEL 8 based distributions like the Rocky Linux or Alma Linux. Checkout this guide on [How to Install and Configure Zabbix Server 5 on Rocky Linux/Alma Linux 8](/how-to-install-and-configure-zabbix-server-5-on-rocky-linux-alma-linux-8/).

Related content:

  * [How To Install and Configure Zabbix Agent 5 on OpenSUSE Leap 15.3](/how-to-install-and-configure-zabbix-agent-on-opensuse-leap-15-3/ "How To Install and Configure Zabbix Agent 5 on OpenSUSE Leap 15.3")
  * [How to Install and Configure Zabbix Server 6 on Ubuntu 20.04](/how-to-install-and-configure-zabbix-server-6-on-ubuntu-20-04/)
  * [How To Install and Configure Zabbix Agent on Ubuntu 20.04](/how-to-install-and-configure-zabbix-agent-on-ubuntu-20-04/)
  * [How to Install and Configure Zabbix Server 6 on Ubuntu 20.04](/how-to-install-and-configure-zabbix-server-6-on-ubuntu-20-04/)
  * [How to Install Zabbix Agent 5 on Rocky Linux/Alma Linux 8](/how-to-install-zabbix-agent-on-rocky-linux-alma-linux-8/ "How to Install Zabbix Agent 5 on Rocky Linux/Alma Linux 8")
  * [How To Install and Configure Zabbix Agent 5 on OpenSUSE Leap 15.3](/how-to-install-and-configure-zabbix-agent-on-opensuse-leap-15-3/)

### Table of Content

  1. Ensure that the server is up to date
  2. Install the Zabbix Agent
  3. Configure Zabbix Agent

### 1. Ensure that the server packages are up to date

Before proceeding, let us make sure that our server packages are up to date with this command:

```sh
sudo dnf -y update
```

Let us also install some common packages that we will need

```sh
sudo dnf install -y vim
```

### 2. Install the Zabbix Agent

The Zabbix agent packages are not available under the default Rocky Linux 8 repositories. We will need to configure the Zabbix repository in our system before installing the agent.

The latest Zabbix version as at the writing of this article is Zabbix version 5.4. Install the Zabbix version 5.4 repository using this command:

```sh
sudo dnf install -y https://repo.zabbix.com/zabbix/6.0/rhel/8/x86_64/zabbix-release-6.0-1.el8.noarch.rpm
```

Once the repository is installed, we can install the agent. Use this command:

```sh
sudo dnf install -y zabbix-agent
```

Confirm the software version installed:

```sh
$ rpm -qi zabbix-agent
Name        : zabbix-agent
Version     : 6.0.0
Release     : 1.el8
Architecture: x86_64
Install Date: Wed 23 Feb 2022 02:38:59 PM GMT
Group       : Applications/Internet
Size        : 2436931
License     : GPLv2+
Signature   : RSA/SHA512, Mon 14 Feb 2022 02:59:01 PM GMT, Key ID 082ab56ba14fe591
Source RPM  : zabbix-6.0.0-1.el8.src.rpm
Build Date  : Mon 14 Feb 2022 02:16:21 PM GMT
Build Host  : fe91fa9aa207
Relocations : (not relocatable)
URL         : http://www.zabbix.com/
Summary     : Old Zabbix Agent
Description :
Old implementation of zabbix agent.
To be installed on monitored systems.
```

### 3. Configure Zabbix Agent

Now, you need to configure the Agent service to allow Zabbix server requests. We will also update the Hostname so we know which server we configured the agent on. Edit the Zabbix agent configuration file by adding the Zabbix server IP.

```sh
sudo vim /etc/zabbix/zabbix_agentd.conf
```

Add this content:

```text
Server=10.2.40.98
ServerActive=10.2.40.98
Hostname=dev-oraclelinuxsrv
```

### 4. Disable SELinux and Adjust Firewall for Zabbix

If you have firewall installed and enabled, you will need to allow the Zabbix ports 10050 and 10051. and HTTP service through the firewall. You can allow them with the following command:

```sh
sudo firewall-cmd --permanent --add-port=10050/tcp
sudo firewall-cmd --reload
```

You will also need to set&nbsp;**SELinux**&nbsp;to permissive in order to access the frontend from a browser. To do that, run the command:

```sh
sudo setenforce 0
sudo sed -i 's/SELINUX=enforcing/SELINUX=permissive/g' /etc/selinux/config
```

### 5. Start and enable the Zabbix agent

We can now start the agent. The agent is not started by default. Use this command to start:

```sh
sudo systemctl start zabbix-agent
```

Check the status to confirm that it is started.

```sh
$ sudo systemctl status zabbix-agent
● zabbix-agent.service - Zabbix Agent
   Loaded: loaded (/usr/lib/systemd/system/zabbix-agent.service; disabled; vendor preset: disabled)
   Active: active (running) since Wed 2022-02-23 14:40:52 GMT; 7s ago
  Process: 2612512 ExecStart=/usr/sbin/zabbix_agentd -c $CONFFILE (code=exited, status=0/SUCCESS)
 Main PID: 2612514 (zabbix_agentd)
    Tasks: 6 (limit: 48867)
   Memory: 3.8M
   CGroup: /system.slice/zabbix-agent.service
           ├─2612514 /usr/sbin/zabbix_agentd -c /etc/zabbix/zabbix_agentd.conf
           ├─2612515 /usr/sbin/zabbix_agentd: collector [idle 1 sec]
           ├─2612516 /usr/sbin/zabbix_agentd: listener #1 [waiting for connection]
           ├─2612517 /usr/sbin/zabbix_agentd: listener #2 [waiting for connection]
           ├─2612518 /usr/sbin/zabbix_agentd: listener #3 [waiting for connection]
           └─2612519 /usr/sbin/zabbix_agentd: active checks #1 [idle 1 sec]

Feb 23 14:40:52 oraclesrv.citizix.com systemd[1]: Starting Zabbix Agent...
Feb 23 14:40:52 oraclesrv.citizix.com systemd[1]: zabbix-agent.service: Can't open PID file /run/zabbix/zabbix_agentd.pid (yet?) after start: No such file or directory
Feb 23 14:40:52 oraclesrv.citizix.com systemd[1]: Started Zabbix Agent.
```

From the above output, we can confirm that the agent is running. To enable the agent to start on boot, use this command:

```sh
sudo systemctl enable zabbix-agent
```

That is it! You have successfully installed Zabbix Agent on your Rocky Linux Machine. You can now proceed to add host in zabbix server to be monitored. Checkout this guide on How to Add [Host in Zabbix Server to Monitor](/how-to-add-host-in-zabbix-server-to-monitor/ "Host in Zabbix Server to Monitor").
