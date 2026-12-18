---
title: How To Install pgAdmin 4 On Debian 11
description: "Install pgAdmin 4 on Debian 11: add the pgAdmin APT repo and key, install web or desktop mode, run setup-web.sh, and connect to PostgreSQL from the browser UI."
author: Eutychus Towett
type: post
date: 2021-12-29T06:30:40+00:00
lastmod: 2026-07-28T09:46:24+00:00
url: /how-to-install-pgadmin-4-on-debian-11/
categories:
  - Database
  - Monitoring
tags:
  - debian
  - pgadmin
  - postgres
---
PGAdmin is a web-based GUI tool used to interact with the Postgres database sessions, both locally and remote servers as well. It is an open-source, powerful, and feature-rich graphical user interface (GUI) administration and management tool for the PostgreSQL database. It provides a powerful user interface that enables you to easily create, manage, maintain and use database objects, by both beginners and experienced Postgres users alike.

**pgAdmin 4** supports PostgreSQL 9.2 or later, and runs on Unix and its variants such as Linux, Mac OS X as well as Windows operating systems.

In this article, we will learn how to install pgadmin 4 on Debian 11 server. This guide assumes that you already have Postgres 9.2 installed and set up. If not checkout [How to Install and Configure Postgres 14 on Debian 11](/how-to-install-and-configure-postgres-14-on-debian-11/ "https://citizix.com/how-to-install-and-configure-postgres-14-on-debian-11/")

Related Content

- [How to manage Postgres users and database permissions](/postgres-create-user-create-database-and-manage-access/)
- [How to Install and Configure Postgres 14 on Debian 11](/how-to-install-and-configure-postgres-14-on-debian-11/)
- [How to Use Ansible to Install and Configure Postgres 14 on Debian 11](/how-to-use-ansible-to-install-and-configure-postgres-14-on-debian-11/)
- [How to Install & Configure Postgres 14 on FreeBSD 13](/how-to-install-configure-postgres-14-on-freebsd-13/)
- [How to Run PostgreSQL 18 with Docker and Docker Compose](/how-to-run-postgresql-with-docker-and-docker-compose/)
- [How to Install and Configure PostgreSQL 17 on Rocky Linux 9 and AlmaLinux 9](/how-to-install-and-configure-postgres-17-on-rocky-alma-linux-9/)
- [How to Install and Configure Postgres 14 Ubuntu 20.04](/how-to-install-and-configure-postgres-14-ubuntu-20-04/)
- [How to Install & Configure Postgres 14 on OpenSUSE Leap 15.3](/how-to-install-configure-postgres-14-on-opensuse-leap-15-3/)

## Ensuring that the server is up to date

Before proceeding, let us ensure that our server has updated packages. Use this command to achieve that:

```sh
sudo apt update
sudo apt upgrade -y
```

## Setting up pgadmin 4 repo

The pgadmin 4 package is not found in the default Debian repositories. Let us set up pgadmin repo that will allow us to install and keep track of updates for future pgadmin releases.

Install the public key for the repository

```sh
sudo curl https://www.pgadmin.org/static/packages_pgadmin_org.pub | sudo apt-key add
```

Create the repository configuration file and updating the repos:

```sh
sudo sh -c 'echo "deb https://ftp.postgresql.org/pub/pgadmin/pgadmin4/apt/$(lsb_release -cs) pgadmin4 main" > /etc/apt/sources.list.d/pgadmin4.list && apt update'
```

## Installing pgadmin 4

We can finally install pgadmin. pgadmin is available in both desktop and web mode. If you are running postgres on a local Debian desktop system, the desktop mode is recommended, otherwise the web mode will work just fine. In my case I will be installing the web mode.

To Install for both desktop and web modes:

```sh
sudo apt install pgadmin4
```

To Install for desktop mode only

```sh
sudo apt install pgadmin4-desktop
```

To Install for web mode only:

```sh
sudo apt install pgadmin4-web
```

Once you have the web mode installed, you need to configure it before using. The installation will help set up an initial user and a web server to serve the content. Use this command to configure

```sh
sudo /usr/pgadmin4/bin/setup-web.sh
```

This is the output on my system:

```sh
$ sudo /usr/pgadmin4/bin/setup-web.sh

Setting up pgAdmin 4 in web mode on a Debian based platform...
Creating configuration database...
NOTE: Configuring authentication for SERVER mode.

Enter the email address and password to use for the initial pgAdmin user account:

Email address: admin@citizix.com
Password:
Retype password:
pgAdmin 4 - Application Initialisation
======================================

Creating storage and log directories...
We can now configure the Apache Web server for you. This involves enabling the wsgi module and configuring the pgAdmin 4 application to mount at /pgadmin4. Do you wish to continue (y/n)? y
The Apache web server is running and must be restarted for the pgAdmin 4 installation to complete. Continue (y/n)? y
Apache successfully restarted. You can now start using pgAdmin 4 in web mode at http://127.0.0.1/pgadmin4
```

## Accessing the pgAdmin 4 web interface

Now you can access the pgAdmin 4 web interface. Open a web browser and point it to the address <http://127.0.0.1/pgadmin4> or `http://SERVER_IP/pgadmin4` and click Enter.

The pgadmin 4 login page will load prompting you for the email address and password that you set earlier. Click login after entering it.

After a successful login, you will land at the **pgAdmin4** web interface default dashboard.

To connect to a database server, click on **Add New Server**. Then add the new server connection name and a comment. Click on the **Connection Tab** to provide the connection details I.e **hostname**, **database name**, **database username**, and **password**. Once you are done, click Save.

Under the Browser, click on the Servers to expand. You should have the server you added. It will show the databases, roles, and table space. Expand the Database link to view the server performance overview under the Dashboard.

## Wrapping up

We did manage to install pgadmin 4 on Debian 11 and add server connection in this guide.
