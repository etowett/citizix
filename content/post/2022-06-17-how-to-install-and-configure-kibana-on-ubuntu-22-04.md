---
title: How to Install and Configure Kibana on Ubuntu 22.04
description: "Kibana on Ubuntu 22.04: import the Elastic GPG key, install from the repo, start and enable the service, open the firewall, then configure and access the UI."
author: Eutychus Towett
type: post
date: 2022-06-17T07:39:59+00:00
lastmod: 2026-07-28T10:14:28+00:00
url: /how-to-install-and-configure-kibana-on-ubuntu-22-04/
categories:
  - Monitoring
tags:
  - kibana

---
In this guide, we will learn how to install and configure Kibana on Ubuntu 22.04.

Kibana is a proprietary data visualization dashboard software for Elasticsearch, whose open source successor in OpenSearch is OpenSearch Dashboards. It is a data visualization and exploration tool used for log and time-series analytics, application monitoring, and operational intelligence use cases. It offers powerful and easy-to-use features such as histograms, line graphs, pie charts, heat maps, and built-in geospatial support. Kibana also acts as the user interface for monitoring, managing, and securing an Elastic Stack cluster — as well as the centralized hub for built-in solutions developed on the Elastic Stack. 

Related Content:

  * [How to Install and Configure Elasticsearch 8 on Ubuntu 22.04](/how-to-install-and-configure-elasticsearch-8-on-ubuntu-22-04/ "How to Install and Configure Elasticsearch 8 on Ubuntu 22.04")
  * [How to Install and Configure Elasticsearch on Rocky Linux 8](/how-to-install-and-configure-elasticsearch-on-rocky-linux-8/)
  * [How to Install and Configure Kibana on Rocky Linux/Alma Linux 8](/how-to-install-and-configure-kibana-on-rocky-linux-alma-linux-8/)
  * [How to Install and Configure Kibana on OpenSUSE Leap 15.3](/how-to-install-and-configure-kibana-on-opensuse-leap-15-3/)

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
sudo apt update
sudo apt upgrade -y
```

If there are packages to upgrade, the above command may take a couple of minutes.

Let us also install some common packages that we will need later:

```sh
sudo apt install -y vim wget
```

### 2. Import the Elasticsearch PGP Key

Elasticsearch signs all of our packages with the Elasticsearch Signing Key (PGP key D88E42B4, available from https://keyserver.ubuntu.com) with fingerprint:

```text
4609 5ACC 8548 582C 1A26 99A9 D27D 666C D88E 42B4
```

Download and install the public signing key:

```sh
wget -qO - https://artifacts.elastic.co/GPG-KEY-elasticsearch | sudo gpg --dearmor -o /usr/share/keyrings/elasticsearch-keyring.gpg
```

### 3. Install Elasticsearch from the APT repository

Save the repository definition to `/etc/apt/sources.list.d/elastic-8.x.list`:

```sh
echo "deb [signed-by=/usr/share/keyrings/elasticsearch-keyring.gpg] https://artifacts.elastic.co/packages/8.x/apt stable main" | sudo tee /etc/apt/sources.list.d/elastic-8.x.list
```

You can then install the Elasticsearch package with:

```sh
sudo apt-get update && sudo apt-get install kibana
```

Confirm the installation

```sh
$ apt-cache policy kibana
kibana:
  Installed: 8.2.3
  Candidate: 8.2.3
  Version table:
 *** 8.2.3 500
        500 https://artifacts.elastic.co/packages/8.x/apt stable/main amd64 Packages
        100 /var/lib/dpkg/status
     8.2.2 500
```

### 4. Start and enable Kibana service

Use this command to start Kibana service on the system.

```sh
sudo systemctl start kibana
```

Confirm the service status using this command:

```sh
$ sudo systemctl status kibana
● kibana.service - Kibana
     Loaded: loaded (/lib/systemd/system/kibana.service; disabled; vendor preset: enabled)
     Active: active (running) since Fri 2022-06-17 06:57:01 UTC; 6s ago
       Docs: https://www.elastic.co
   Main PID: 3262 (node)
      Tasks: 11 (limit: 4623)
     Memory: 142.8M
        CPU: 4.599s
     CGroup: /system.slice/kibana.service
             └─3262 /usr/share/kibana/bin/../node/bin/node /usr/share/kibana/bin/../src/cli/dist

Jun 17 06:57:01 kip-ubuntu2204srv.citizix.com systemd[1]: Started Kibana.
```

The above output shows that the service is up and running. Enable the service using this command:

```sh
sudo systemctl enable kibana
```

## 5. Enable the service in firewall

If you have firewall installed and enabled, you need to allow the service. Use these commands to achieve that:

```sh
sudo ufw allow 5601/tcp
```

## 6. Configuring Kibana

Kibana configuration file can be found in this path `/etc/kibana/kibana.yml`. Kibana will run as a http service exposing port `5601`. It is bound to localhost by default. Confirm this using this command:

```sh
ss -tulpn | grep 5601
```

This is my output:

```sh
$ ss -tulpn | grep 5601
tcp   LISTEN 0      511             127.0.0.1:5601         0.0.0.0:*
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

If you do not have Elasticsearch installed, please check out this guide[ How to Install and Configure Elasticsearch 8 on Ubuntu 22.04](/how-to-install-and-configure-elasticsearch-8-on-ubuntu-22-04/ "How to Install and Configure Elasticsearch 8 on Ubuntu 22.04").

To apply the changes, you need to restart the kibana service:

```sh
sudo systemctl restart kibana
```

### 7. Accessing Kibana dashboard

Access the Kibana dashboard on your web browser at `http://server-IP:5601`. You can now configure your graphs and metrics.
