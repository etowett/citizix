---
title: Things to Do on a Fresh Ubuntu 20.04 Server Install
description: "Ubuntu 20.04 server setup essentials: update packages, set the hostname, enable the UFW firewall, configure the timezone, and create a sudo user securely."
author: Eutychus Towett
type: post
date: 2021-08-25T09:47:06+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /things-to-do-on-a-fresh-ubuntu-20-04-server-install/
categories:
  - Linux
tags:
  - linux
  - ubuntu
---
This guide is meant to recommend things you ought to do on a fresh ubuntu server install. These include securing the server and configuring it with the best practices.

## Update the system

First things first - check if your machine is running the latest components and features provided

```sh
sudo apt update
sudo apt upgrade -y
```

## Install common software packages

```sh
sudo apt install -y \
    vim \
    telnet \
    htop \
    wget \
    unzip
```

## Set hostname

```sh
sudo hostnamectl set-hostname ${HOSTNAME}
```

## Enable Firewall

UFW is the built-in Firewall for Ubuntu and it is highly reliable one. By default it is not enabled and you have to enable it manually. Simply follow these steps to enable it on your Ubuntu.

To Enable

```sh
sudo ufw enable
```

To Manage it in GUI

```sh
sudo apt-get install gufw
```

To Disable

```sh
sudo ufw disable
```

## Configure timezone

Set up the server timezone

Get a list of timezones with this:

```sh
timedatectl list-timezones
```

Set your timezone with this command replacing `Asia/Dubai` with your timezone

```sh
timedatectl set-timezone Asia/Dubai
```

Typing this command `timedatectl` will display timezone display timezone details

```sh
$ timedatectl
                   Local time: Thu 2021-08-05 06:58:44 UTC
               Universal time: Thu 2021-08-05 06:58:44 UTC
                     RTC time: Thu 2021-08-05 06:58:44
                    Time zone: UTC (UTC, +0000)
    System clock synchronized: yes
                  NTP service: active
              RTC in local TZ: no
```

## Create a sudo user

```sh
sudo adduser user
```

You will be prompted to enter user info and details
Add user to sudo

```sh
sudo usermod -aG sudo user
```
