---
title: How to Install Zoom Ubuntu and Debian Derivatives
description: "Install Zoom on Ubuntu 20.04 and Debian derivatives like Mint and Kubuntu. Download the zoom_amd64.deb package, install it with apt, then verify and remove it."
author: Eutychus Towett
type: post
date: 2021-10-12T04:37:56+00:00
lastmod: 2026-07-28T10:14:28+00:00
url: /how-to-install-zoom-ubuntu-and-debian-derivatives/
categories:
  - How-To
  - Linux
tags:
  - ubuntu
  - zoom
---
Zoom Meetings is a proprietary video teleconferencing software program developed by Zoom Video Communications. The free plan allows up to 100 concurrent participants, with a 40-minute time restriction. Users have the option to upgrade by subscribing to a paid plan.

In this guide we are going to explore how to install Zoom Client on Ubuntu and Debian derivatives like Debian, Kubuntu and Elementary or Linux Mint.

You can easily download Zoom on your PC to start video conferencing with your colleagues and friends around the world. Zoom offers remote conferencing services including video calls, online meetings, and collaborative tasks. **Zoom is free to use** but does offer paid subscriptions which offer additional features.

Related Posts

- [How to Install Zoom in Fedora Linux 35](/how-to-install-zoom-in-fedora-linux-35/)

## Prerequisites

To follow along this guide, ensure you have the following:

- Ubuntu 20.04 or Debian based server
- Access to the internet
- Basic knowledge of Terminal usage in Linux

## Ensure that your OS packages are up to date

Ensure that you have the latest packages in your system. Use these commands to ensure yor system is updated:

```sh
sudo apt update
sudo apt upgrade -y
```

## Downloading the installation package

The zoom software is not found in the Ubuntu packages repositories. Zoom provides a binary package that can be downloaded from its website and installed.

Head over to the zoom download page [here](https://zoom.us/download?os=linux) and click download

Or use the cmd to download:

```sh
$ curl -LO https://zoom.us/client/latest/zoom_amd64.deb

  % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current
                                 Dload  Upload   Total   Spent    Left  Speed
  0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0
100 53.1M  100 53.1M    0     0  60.5M      0 --:--:-- --:--:-- --:--:--  116M
```

## Installing zoom

After downloading the package, locate the directory where the package was downloaded and type this command to install zoom:

```sh
sudo apt -y install ./zoom_amd64.deb
```

Wait for the installation to complete.

Confirm that zoom is installed using this command:

```sh
$ apt policy zoom

zoom:
  Installed: 5.8.0.16
  Candidate: 5.8.0.16
  Version table:
 *** 5.8.0.16 100
        100 /var/lib/dpkg/status
```

You can now launch zoom using the command `zoom` either in the terminal or in the launcher.

## Removing zoom

Use this command to uninstall zoom if you no longer neeed it.

```sh
sudo apt remove -y zoom
```

## Conclusion

We have gone through the steps needed to install the Zoom client software in this guide.
