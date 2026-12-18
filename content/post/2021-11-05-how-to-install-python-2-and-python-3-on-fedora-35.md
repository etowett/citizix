---
title: How to Install Python 2 and Python 3 on Fedora 35
description: "Install Python 2 and Python 3 on Fedora 35 with dnf, check versions, and set the default interpreter using symlinks and the alternatives command for scripts."
keywords: ["fedora", "python"]
author: Eutychus Towett
type: post
date: 2021-11-05T15:22:42+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-python-2-and-python-3-on-fedora-35/
categories:
  - How-To
  - Linux
  - Programming
tags:
  - fedora
  - python
---
Python is among the most popular programming languages. Because of this, most scripts and tools used in linux are written on python. It iss often described as easy to learn and therefore often recommendd for beginners.

In this guide, we are going to learn how to install Python 2 and python 3 in Fedora 35.

Related Content:

- [How to Install and Configure Ansible on Rocky Linux/CentOS 8](/how-to-install-and-configure-ansible-on-rocky-linux-centos-8/)
- [How to Install and Configure Ansible on Fedora 35](/how-to-install-and-configure-ansible-on-fedora-35/ "https://citizix.com/how-to-install-and-configure-ansible-on-fedora-35/")

Ensure you have the latest packages before proceeding:

```sh
sudo dnf -y update
```

## Python 3

To install python3, run this command as a sudo user:

```sh
sudo dnf install python3
```

Check python version:

```sh
python3 --version
```

To run Python, you need to explicitly type `python3`. If you want to use `python` instead, do the following.

Check where the python3 executable is located:

```sh
which python3
```

Output:

```sh
$ which python3

/usr/bin/python3
```

To have python3 by default when you type `python`, you need create a symlink `/usr/local/bin/python` pointing to this `/usr/bin/python3` with this command:

```sh
sudo ln -s /usr/bin/python3 /usr/local/bin/python
```

## Installing Python 2

Use this command to install python2:

```sh
sudo dnf install -y python2
```

Check that python2 is installed:

```sh
python2 --version
```

Output:

```sh
$ python2 --version

Python 2.7.18
```

## Settinng the Default Python Version

If you have both versions installed, and you have an app that expects a specific version, use this command to set the correct one in the system path:

To set Python3 as the default:

```sh
sudo alternatives --set python /usr/bin/python3
```

To set Python2 as the default:

```sh
sudo alternatives --set python /usr/bin/python3
```

The alternatives command creates a symlink python that points to the specified python version.

Type `python -version` in your terminal, and you should see the default Python version.

If you want to remove the unversioned python command, type:

```sh
sudo alternatives --auto python
```
