---
title: "How to Install and Set Up Grafana on Linux (Ubuntu/RHEL)"
description: "Install and set up Grafana on Linux: add the OSS repo on Debian/Ubuntu and RPM-based CentOS, Fedora, or Red Hat, then start grafana-server with systemd."
author: Eutychus Towett
type: post
date: 2021-08-25T10:17:28+00:00
url: /installing-and-setting-up-grafana-in-linux/
categories:
  - Linux
  - Monitoring
tags:
  - grafana
  - linux
  - monitoring
---

In this guide, we are going to learn how to install and set up Grafana in Linux.

Grafana is a multi-platform open source analytics and interactive visualization web application. It provides charts, graphs, and alerts for the web when connected to supported data sources.

## Installing grafana in Debian or Ubuntu

To install the latest OSS release in ubuntu, first you need to add grafana osss gpg key, use this command:

```sh
sudo apt-get install -y apt-transport-https
sudo apt-get install -y software-properties-common wget
wget -q -O - https://packages.grafana.com/gpg.key | sudo apt-key add -
```

Add this repository for stable releases:

```sh
echo "deb https://packages.grafana.com/oss/deb stable main" | sudo tee -a /etc/apt/sources.list.d/grafana.list
```

Add this repository if you want beta releases:

```sh
echo "deb https://packages.grafana.com/oss/deb beta main" | sudo tee -a /etc/apt/sources.list.d/grafana.list
```

After you add the repository, update packaged and install grafana:

```sh
sudo apt-get update
sudo apt-get install grafana
```

## Install Grafana on RPM-based Linux (CentOS, Fedora, OpenSuse, Red Hat)

Add a new file to your YUM repo using the method of your choice. The command below uses nano.

```sh
sudo vim /etc/yum.repos.d/grafana.repo
```

For OSS releases, add this content to the repo file:

```conf
[grafana]
name=grafana
baseurl=https://packages.grafana.com/oss/rpm
repo_gpgcheck=1
enabled=1
gpgcheck=1
gpgkey=https://packages.grafana.com/gpg.key
sslverify=1
sslcacert=/etc/pki/tls/certs/ca-bundle.crt
```

Install Grafana with one of the following commands:

```sh
sudo yum install grafana
```

## Start the server with systemd

This starts the grafana-server process as the grafana user, which was created during the package installation.

To start the service and verify that the service has started:

```sh
sudo systemctl daemon-reload
sudo systemctl start grafana-server
sudo systemctl status grafana-server
```

To configure the Grafana server to start on boot:

```sh
sudo systemctl enable grafana-server.service
```
