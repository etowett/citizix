---
title: How to Install and Configure Kibana on OpenSUSE Leap 15.3
description: "Kibana on OpenSUSE Leap 15.3: import the Elastic GPG key, add the RPM repo with zypper, install, start the service, open port 5601, and link to Elasticsearch."
author: Eutychus Towett
type: post
date: 2022-01-15T07:17:18+00:00
lastmod: 2026-07-28T10:14:28+00:00
url: /how-to-install-and-configure-kibana-on-opensuse-leap-15-3/
categories:
  - Logging
  - Monitoring
tags:
  - kibana
  - opensuse

---
In this guide, we will learn how to install and configure Kibana on OpenSUSE Leap 15.3.

Kibana is a proprietary data visualization dashboard software for Elasticsearch, whose open source successor in OpenSearch is OpenSearch Dashboards. It is a data visualization and exploration tool used for log and time-series analytics, application monitoring, and operational intelligence use cases. It offers powerful and easy-to-use features such as histograms, line graphs, pie charts, heat maps, and built-in geospatial support. Kibana also acts as the user interface for monitoring, managing, and securing an Elastic Stack cluster — as well as the centralized hub for built-in solutions developed on the Elastic Stack. 

Related Content:

  * [How to Install and Configure Elasticsearch on Rocky Linux 8](/how-to-install-and-configure-elasticsearch-on-rocky-linux-8/)
  * [How to Install and Configure Kibana on Rocky Linux/Alma Linux 8](/how-to-install-and-configure-kibana-on-rocky-linux-alma-linux-8/ "How to Install and Configure Kibana on Rocky Linux/Alma Linux 8")

## Table of Content

  1. Ensure the server is up to date
  2. Import the Elastic gpg key
  3. Install Kibana from the RPM Repo
  4. Starting and enabling Kibana service
  5. Enable the service in firewall
  6. Configuring Kibana
  7. Accessing Kibana

### 1. Ensuring that the server is up to date

Before proceeding, let us ensure that our server is up to date and all the packages are the latest version. Use these commands to achieve this:

```sh
sudo zypper refresh
sudo zypper update -y
```

If there are packages to upgrade, the above command may take a couple of minutes.

Let us also install some common packages that we will need later:

```sh
sudo zypper install -y vim wget
```

### 2. Import the Elastic PGP Key

All Elastic packages are signed with the Elastic Signing Key (PGP key D88E42B4, available from https://keyserver.ubuntu.com) with fingerprint:

```text
4609 5ACC 8548 582C 1A26 99A9 D27D 666C D88E 42B4
```

Download and install the public signing key:

```sh
sudo rpm --import https://artifacts.elastic.co/GPG-KEY-elasticsearch
```

### 3. Install from the RPM repository

Create a file called `kibana.repo` in the `/etc/zypp/repos.d/` directory. Open the file with your favourite text editor. I am using vim

```sh
sudo vim /etc/zypp/repos.d/kibana.repo
```

Add these content to the file

```ini
[kibana-7.x]
name=Kibana repository for 7.x packages
baseurl=https://artifacts.elastic.co/packages/7.x/yum
gpgcheck=1
gpgkey=https://artifacts.elastic.co/GPG-KEY-elasticsearch
enabled=1
autorefresh=1
type=rpm-md
```

The repository is ready to use. Let us install kibana

```sh
sudo zypper install -y kibana
```

Confirm the installation

```sh
~> rpm -qi kibana
Name        : kibana
Version     : 7.16.3
Release     : 1
Architecture: x86_64
Install Date: Sat Jan 15 07:14:22 2022
Group       : default
Size        : 767221854
License     : Elastic License
Signature   : RSA/SHA512, Fri Jan  7 02:59:27 2022, Key ID d27d666cd88e42b4
Source RPM  : kibana-7.16.3-1.src.rpm
Build Date  : Thu Jan  6 23:57:05 2022
Build Host  : internal-ci-immutable-rm-ubuntu-2004-big-1641510328165721840.c.elastic-ci-prod.internal
Relocations : /
Packager    : Kibana Team <info@elastic.co>
Vendor      : Elasticsearch, Inc.
URL         : https://www.elastic.co
Summary     : Explore and visualize your Elasticsearch data
Description :
Explore and visualize your Elasticsearch data
Distribution: (none)
```

### 4. Start and enable Kibana service

The Kibana service won’t be started by default. Use this command to start:

```sh
sudo systemctl start kibana
```

Confirm the service status using this command:

```sh
~> sudo systemctl status kibana
● kibana.service - Kibana
     Loaded: loaded (/etc/systemd/system/kibana.service; disabled; vendor preset: disabled)
     Active: active (running) since Sat 2022-01-15 07:14:41 UTC; 5s ago
       Docs: https://www.elastic.co
   Main PID: 10529 (node)
      Tasks: 11 (limit: 4587)
     CGroup: /system.slice/kibana.service
             └─10529 /usr/share/kibana/bin/../node/bin/node /usr/share/kibana/bin/../src/cli/dist --logging.dest=/var/log/kibana/kibana.log --pid.file=/run/kibana/kibana.pid

Jan 15 07:14:41 dev-susesrv.inv.re systemd[1]: Started Kibana.
```

The above output shows that the service is up and running. Enable the service using this command:

```sh
sudo systemctl enable kibana
```

## 5. Enable the service in firewall

If you have firewalld installed and enabled, you need to allow the service. Use these commands to achieve that:

```sh
sudo firewall-cmd --permanent --add-port=5601/tcp
sudo firewall-cmd --reload
```

## 6. Configuring Kibana

Kibana configuration file can be found in this path `/etc/kibana/kibana.yml`. Kibana will run as a http service exposing port `5601`. It is bound to localhost by default. Confirm this using this command:

```sh
ss -tulpn | grep 5601
```

This is my output:

```sh
~> ss -tulpn | grep 5601
tcp    LISTEN  0       128               127.0.0.1:5601           0.0.0.0:*
```

To bind the service to all ports so the service can be accessed remotely, addd this line to the file:

```conf
server.host: "0.0.0.0"
```

To connect to an Elasticsearch instance, use this:

```yaml
elasticsearch.hosts: ["http://localhost:9200"]
```

If you have configured a password for your elasticsearch, configure with this:

```yaml
elasticsearch.username: "kibana_system"
elasticsearch.password: "pass"
```

If you do not have Elasticsearch installed, please check out this guide [How to Install and Configure Elasticsearch on OpenSUSE Leap 15.3](/how-to-install-and-configure-elasticsearch-on-opensuse-leap-15-3/ "How to Install and Configure Elasticsearch on OpenSUSE Leap 15.3").

To apply the changes, you need to restart the kibana service:

```sh
sudo systemctl restart kibana
```

### 7. Accessing Kibana dashboard

Access the Kibana dashboard on your web browser at `http://server-IP:5601`. You can now configure your graphs and metrics.
