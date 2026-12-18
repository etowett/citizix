---
title: How to install and Setup Webmin in Ubuntu 20.04
description: "Install Webmin on Ubuntu 20.04 by adding the official APT repository and GPG key, then start the service, open port 10000 in ufw and log in over HTTPS."
author: Eutychus Towett
type: post
date: 2021-12-15T11:19:15+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-webmin-in-ubuntu-20-04/
categories:
  - Linux
  - Monitoring
tags:
  - ubuntu
  - webmin
---
In this guide we will install and set up Webmin on an Ubuntu 20.04 server.

Webmin is a web-based system configuration tool for Unix-like systems, although recent versions can also be installed and run on Microsoft Windows. It s a free and open-source control panel for administering Unix/Linux servers.

Webmin provides users with a graphical web-based user interface to configure common system tasks and settings. If you don't like the idea of using the command line to manage your server, then Webmin is a good graphical alternative to you. The following is a list of functionalities provided by Webmin.

- **BIND DNS Server**: Create and edit domains, DNS records, BIND options and views
- **BSD Firewall** : Configure a BSD firewall using IPFW, by creating and editing rules
- **DHCP Server**: Manage shared networks, subnets, hosts, and groups for ISC DHCPD
- **CD Burner**: Burn data CDs from ISO images or selected directories
- **File Manager** : View, edit and change permissions on files and directories on your system with a Windows-like file manager
- **Dovecot IMAP/POP3 Server**: Configure the Dovecot IMAP and POP3 mail retrieval server
- **LDAP Server**: Manage the OpenLDAP server and objects in its database for all operating systems
- **MySQL Database Server:** Setup databases, tables, and permissions in your MySQL database server
- **Linux RAID:** Create RAID 0, 1, 4, 5, 6, 10 and linear devices on a Linux system
- **SSL certificates**: Let's Encrypt SSL certificate requests
- **IPsec VPN Configuration:** Set up a client or server for an IPsec VPN using FreeSWAN

Related Content:

- [How to install and configure Webmin in Ubuntu 22.04](/how-to-install-and-configure-webmin-in-ubuntu-22-04/ "How to install and configure Webmin in Ubuntu 22.04")
- [How to install Webmin in Rocky Linux/Alma Linux 8](/how-to-install-webmin-in-rocky-linux-alma-linux-8/)
- [How to install Webmin in Debian 11](/how-to-install-webmin-in-debian-11/ "https://citizix.com/how-to-install-webmin-in-debian-11/")

## Ensuring that the server is up to date

Before proceeding, it is always a good practice to ensure that the server is up to date. Use these commands to achieve this

```sh
sudo apt update
sudo apt upgrade -y
```

Ensure some required packages are installed

```sh
sudo apt install -y vim wget
```

## Setting up Webmin repo and installing webmin

The recommended way of installing and using webmin is setting up the official repository. That way you will be able to keep up with the latest releases of webmin.

To add Webmin repository, create a source list file with a command-line text editor. Edit the `/etc/apt/sources.list` file on your system.

```sh
sudo vim /etc/apt/sources.list.d/webmin.list
```

Add the following line in the file.

```conf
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

```sh
$ sudo apt install webmin

Setting up webmin (1.983) ...
Webmin install complete. You can now login to https://ip-10-2-40-248:10000/
as root with your root password, or as any user who can use sudo
to run commands as root.
Processing triggers for man-db (2.9.1-1) ...
Processing triggers for systemd (245.4-4ubuntu3.13) ...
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

## Starting and enabling the webmin service

The service is started by default. You can confirm the webmin service status using this command:

```sh
$ sudo systemctl status webmin

● webmin.service - LSB: web-based administration interface for Unix systems
     Loaded: loaded (/etc/init.d/webmin; generated)
     Active: active (running) since Wed 2021-12-15 09:27:11 UTC; 44s ago
       Docs: man:systemd-sysv-generator(8)
      Tasks: 1 (limit: 4631)
     Memory: 27.1M
     CGroup: /system.slice/webmin.service
             └─50284 /usr/bin/perl /usr/share/webmin/miniserv.pl /etc/webmin/miniserv.conf

Dec 15 09:27:09 ip-10-2-40-248 systemd[1]: Starting LSB: web-based administration interface for Unix systems...
Dec 15 09:27:09 ip-10-2-40-248 perl[50283]: pam_unix(webmin:auth): authentication failure; logname= uid=0 euid=0 tty= ruser= rhost=  user=root
Dec 15 09:27:10 ip-10-2-40-248 webmin[50283]: Webmin starting
Dec 15 09:27:11 ip-10-2-40-248 systemd[1]: Started LSB: web-based administration interface for Unix systems.
```

To enable the webmin service on boot, use this command:

```sh
sudo systemctl enable webmin
```

## Opening up webmin service port on firewall

If you installed and enabled `ufw` during the prerequisite step, you will need to run the following command in order to allow Webmin through the firewall:

```sh
sudo ufw allow 10000
```

For extra security, you may want to configure your firewall to only allow access to this port from certain IP ranges.

## Accessing the webmin service in browser

Navigate to `https://your_domain:10000` in your web browser, replacing `your_domain` with the domain name pointing to your server's IP address.

>  
> **Note:** When logging in for the first time, you will see an "Invalid SSL" warning. This warning may say something different depending on your browser, but the reason for it is that the server has generated a self-signed certificate. Allow the exception and proceed to your domain.
>  

You'll be presented with a login screen. Sign in with a non-root user with sudo privileges present in the system. You can create a dedicated user for this.

Once you log in, the first screen you will see is the Webmin dashboard.

## Wrapping Up

In this tutorial we learnt how to install Webmin on Ubuntu 20.04.
