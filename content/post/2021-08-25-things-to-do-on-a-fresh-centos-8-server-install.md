---
title: Things to Do on a Fresh Centos 8 Server Install
description: "CentOS 8 fresh server setup: update packages, install EPEL and common tools, set hostname and timezone, configure SELinux and firewall, and add a sudo user."
author: Eutychus Towett
type: post
date: 2021-08-25T09:48:41+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /things-to-do-on-a-fresh-centos-8-server-install/
categories:
  - Linux
tags:
  - centos
  - linux

---
CentOS is a Linux distribution that provides a free and open-source community-supported computing platform, functionally compatible with its upstream source, Red Hat Enterprise Linux.

Related content:

- [Things to Do on a Fresh Ubuntu 20.04 Server Install](/things-to-do-on-a-fresh-ubuntu-20-04-server-install/)
- [How to convert Centos 8 Linux to Alma Linux 8](/how-to-convert-centos-8-linux-to-alma-linux-8/)

After installing Centos 8, there are a few things you might want to do to get the most out of the system. These will increase the security and usability of your server and will give you a solid foundation for subsequent actions.

## Update the system

Ensure the system and all the packages are up to date:

```bash
sudo dnf -y update
sudo dnf -y upgrade
```

## Install epel-release

```bash
dnf install -y epel-release
```

## Install common packages

```bash
sudo dnf install -y \
    vim \
    telnet \
    htop \
    wget \
    unzip \
    make 
```

## Set hostname

```bash
sudo hostnamectl set-hostname ${HOSTNAME}
```

## Disable SELinux (Security-Enhanced Linux) if you don’t need it

Single command to do that

```bash
sed -i 's/(^SELINUX=).*/SELINUX=permisive/' /etc/selinux/config
```

For the changes to apply, you will need to apply, you will need to reboot. If you want the changes to apply without rebooting please type the following:

```bash
sudo setenforce 0
```

To get status

```bash
getenforce
sestatus
```

## Configure firewall

If you do not want to use firewall, disabl it with this command:

```bash
systemctl disable --now firewalld
```

## Configure timezone

Set up the server timezone

Get a list of timezones with this:

```bash
timedatectl list-timezones
```

Set your timezone with this command replacing `Asia/Dubai` with your timezone

```bash
timedatectl set-timezone Asia/Dubai
```

Typing this command `timedatectl` will display timezone display timezone details

```sh
# timedatectl
               Local time: Thu 2021-08-05 06:58:44 UTC
           Universal time: Thu 2021-08-05 06:58:44 UTC
                 RTC time: Thu 2021-08-05 06:58:44
                Time zone: UTC (UTC, +0000)
System clock synchronized: yes
              NTP service: active
          RTC in local TZ: no
```

## Set up user

Create a new user

```bash
sudo useradd user
```

Set password for the user

```bash
sudo passwd user
```

Add user to `wheel` so they can do sudo

```bash
sudo usermod -aG wheel user
```
