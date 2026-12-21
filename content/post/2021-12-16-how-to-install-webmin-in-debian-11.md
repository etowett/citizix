---
title: "How to Install Webmin on Debian 11 Using the APT Repository"
description: "Install Webmin on Debian 11 by adding the official APT repository and GPG key, then start the service, open port 10000 in ufw and log in over HTTPS securely."
author: Eutychus Towett
type: post
date: 2021-12-16T18:13:50+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-webmin-in-debian-11/
categories:
  - Monitoring
  - Open Source
tags:
  - webmin
  - debian
---
In this guide we will install and set up Webmin on an Debian 11 server.

Webmin is a web-based system configuration tool for Unix-like systems, although recent versions can also be installed and run on Microsoft Windows. It s a free and open-source control panel for administering Unix/Linux servers.

Webmin provides users with a graphical web-based user interface to configure common system tasks and settings. If you don’t like the idea of using the command line to manage your server, then Webmin is a good graphical alternative to you. The following is a list of functionalities provided by Webmin.

  * **BIND DNS Server**: Create and edit domains, DNS records, BIND options and views
  * **BSD Firewall**&#xA0;: Configure a BSD firewall using IPFW, by creating and editing rules
  * **DHCP Server**: Manage shared networks, subnets, hosts, and groups for ISC DHCPD
  * **CD Burner**: Burn data CDs from ISO images or selected directories
  * **File Manager**&#xA0;: View, edit and change permissions on files and directories on your system with a Windows-like file manager
  * **Dovecot IMAP/POP3 Server**: Configure the Dovecot IMAP and POP3 mail retrieval server
  * **LDAP Server**: Manage the OpenLDAP server and objects in its database All operating systems
  * **MySQL Database Server:&#xA0;**Setup databases, tables, and permissions in your MySQL database server
  * **Linux RAID:&#xA0;**Create RAID 0, 1, 4, 5, 6, 10 and linear devices on a Linux system
  * **SSL certificates**: Let’s Encrypt SSL certificate requests
  * **IPsec VPN Configuration:&#xA0;**Set up a client or server for an IPsec VPN using FreeSWAN

##### Related Content

  * [How to install Webmin in Ubuntu 20.04](/how-to-install-webmin-in-ubuntu-20-04/ "https://citizix.com/how-to-install-webmin-in-ubuntu-20-04/")

## Table of Content

  1. Ensuring that the server is up to date
  2. Setting up webmin repo and installing webmin
  3. Starting and enabling the webmin service
  4. Open up Webmin service port on firewall
  5. Accessing webmin service in browser

### 1. Ensuring that the server is up to date

Before proceeding, it is always a good practice to ensure that the server is up to date. Use these commands to achieve this

```sh
sudo apt update
sudo apt upgrade -y
```

Ensure some required packages are installed

```sh
sudo apt install -y vim wget gnupg2
```

### 2. Setting up Webmin repo and installing webmin

The recommended way of installing and using webmin is setting up the official repository. That way you will be able to keep up with the latest releases of webmin.

To add Webmin repository, create a source list file with a command-line text editor. Edit the `/etc/apt/sources.list` file on your system.

```sh
sudo vim /etc/apt/sources.list.d/webmin.list
```

Add the following line in the file.

```text
deb https://download.webmin.com/download/repository sarge contrib
```

You should also fetch and install my GPG key with which the repository is signed, with the commands:

```sh
wget -q -O- http://www.webmin.com/jcameron-key.asc | sudo apt-key add
```

Now we can update local package index and install Webmin.

```sh
sudo apt install apt-transport-https
sudo apt update
sudo apt install webmin
```

All dependencies should be resolved automatically. Once installed, you will get this output:

```text
Setting up webmin (1.983) ...
Webmin install complete. You can now login to https://ip-10-2-40-188:10000/
as root with your root password, or as any user who can use sudo
to run commands as root.
Processing triggers for man-db (2.9.4-2) ...
```

This shows that the service is running on our server in port 10000.

Confirm installation

```sh
$ apt-cache policy webmin
webmin:
  Installed: 1.983
  Candidate: 1.983
  Version table:
 *** 1.983 500
        500 https://download.webmin.com/download/repository sarge/contrib amd64 Packages
        100 /var/lib/dpkg/status
```

### 3. Starting and enabling the webmin service

The service is not started by default. Start the service using this command:

```sh
$ sudo /etc/webmin/start
Starting Webmin server in /usr/share/webmin
```

To confirm it is running, check to ensure port 10000/tcp is opened.

```sh
$ sudo ss -tulpn | grep 10000
udp   UNCONN 0      0                             0.0.0.0:10000      0.0.0.0:*    users:(("miniserv.pl",pid=4202,fd=6))
tcp   LISTEN 0      4096                          0.0.0.0:10000      0.0.0.0:*    users:(("miniserv.pl",pid=4202,fd=5))
```

You can restart, reload and stop using the commands below, respectively.

```sh
sudo /etc/webmin/restart
```

```sh
sudo /etc/webmin/reload
```

```sh
sudo /etc/webmin/stop
```

### 4. Opening up webmin service port on firewall

If you installed and enabled `ufw` during the prerequisite step, you will need to run the following command in order to allow Webmin through the firewall:

```sh
sudo ufw allow 10000
```

For extra security, you may want to configure your firewall to only allow access to this port from certain IP ranges.

## 5. Accessing the webmin service in browser

Navigate to `https://your_domain:10000` in your web browser, replacing `your_domain` with the domain name pointing to your server’s IP address.

**Note:**&nbsp;When logging in for the first time, you will see an “Invalid SSL” warning. This warning may say something different depending on your browser, but the reason for it is that the server has generated a self-signed certificate. Allow the exception and proceed to your domain.

You’ll be presented with a login screen. Sign in with a non-root user with sudo privileges present in the system. You can create a dedicated user for this.

Once you log in, the first screen you will see is the Webmin dashboard.

## Wrapping Up

In this tutorial we learnt how to install Webmin on Debian 11.
