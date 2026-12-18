---
title: "Install and Configure MariaDB 10 on Rocky/AlmaLinux 9"
description: "MariaDB 10.5 on Alma Linux 9 and Rocky Linux 9: install mariadb-server with dnf, start and enable the service, secure it with mysql_secure_installation."
author: Eutychus Towett
type: post
date: 2022-06-29T19:32:45+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-and-configure-mariadb-10-in-alma-linux-9/
categories:
  - Database
tags:
  - mariadb
---
In this guide we will learn how to install and configure MariaDB in Alma Linux 9.

MariaDB is an open-source one of the most popular relational database management system (RDBMS) that is a highly compatible drop-in replacement of MySQL. It is built upon the values of performance, stability, and openness, and MariaDB Foundation ensures contributions will be accepted on technical merit.

MariaDB was developed as a software fork of MySQL in 2009 in response to Oracle's acquisition of MySQL. MariaDB intends to remain free and open-source software under the GNU General Public License. It is part of most cloud offerings and the default in most Linux distributions.

Related Posts:

- [How to install and Configure Mariadb 10 in Ubuntu 22.04](/how-to-install-and-configure-mariadb-10-in-ubuntu-22-04/)
- [How to install and Configure Mariadb 10 in Rocky Linux/Alma Linux 8](/how-to-install-and-configure-mariadb-10-in-rocky-linux-alma-linux-8/ "How to install and Configure Mariadb 10 in Rocky Linux/Alma Linux 8")
- [How to install and Configure Mariadb 10 in OpenSUSE Leap 15.3](/how-to-install-configure-mariadb-10-in-opensuse-leap-15-3/)
- [How to install Mysql Server 8 on OpenSUSE Leap 15.3](/how-to-install-mysql-server-8-on-opensuse-leap-15-3/)
- [How to install and Configure Mariadb 10 in Debian 11](/how-to-install-and-configure-mariadb-10-in-debian-11/)
- [How to install and Configure Mariadb 10 in Ubuntu 20.04](/how-to-install-and-configure-mariadb-10-in-ubuntu-20-04/)
- [How to install and Configure Mysql Server 8 on Fedora 34/35](/how-to-install-and-configure-mysql-server-8-on-fedora-34-35/)
- [How to install and configure Mysql 8 on Rocky Linux/Alma Linux 9](/how-to-install-and-configure-mysql-8-on-rocky-linux-alma-linux-9/)
- [How to Install and Set Up mysql 8 on Ubuntu 22.04](/how-to-install-and-set-up-mysql-8-on-ubuntu-22-04/)

## Prerequisites

To follow along, ensure you have:

- An up to date Rocky Linux/Alma Linux 9 server/workstation
- Root access to the server or user with Sudo access
- Access to the internet from the server

## Ensuring that the system is up to date

Before proceeding let us ensure that our server is up to date. Use this command to ensure that the server is up to date

```sh
sudo dnf update -y
```

## Installing mariadb in Rocky Linux 9

Mariadb can found in the default repos for Rocky Linux 9. Use this command to install the database server. You can confirm by searching with this command:

```sh
sudo dnf search mariadb-server
```

Install Mariadb using this command

```sh
sudo dnf install -y mariadb-server
```

Use this command to get info about the installed mariadb server

```sh
$ rpm -qi mariadb-server

Name        : mariadb-server
Epoch       : 3
Version     : 10.5.13
Release     : 2.el9
Architecture: x86_64
Install Date: Wed Jun 29 19:28:18 2022
Group       : Unspecified
Size        : 64703317
License     : GPLv2 and LGPLv2
Signature   : RSA/SHA256, Thu May  5 10:18:10 2022, Key ID d36cb86cb86b3716
Source RPM  : mariadb-10.5.13-2.el9.src.rpm
Build Date  : Thu May  5 07:30:45 2022
Build Host  : x64-builder01.almalinux.org
Packager    : AlmaLinux Packaging Team <packager@almalinux.org>
Vendor      : AlmaLinux
URL         : http://mariadb.org
Summary     : The MariaDB server and related files
Description :
MariaDB is a multi-user, multi-threaded SQL database server. It is a
client/server implementation consisting of a server daemon (mariadbd)
and many different client programs and libraries. This package contains
the MariaDB server and some accompanying files and directories.
MariaDB is a community developed fork from MySQL.
```

## Starting and enabling Mariadb Server

Mariadb will not be started by default. Use this command to start:

```sh
sudo systemctl start mariadb
```

Confirm that the service is up and running by checking its status

```sh
$ sudo systemctl status mariadb

● mariadb.service - MariaDB 10.5 database server
     Loaded: loaded (/usr/lib/systemd/system/mariadb.service; disabled; vendor preset: disabled)
     Active: active (running) since Wed 2022-06-29 19:29:28 UTC; 6s ago
       Docs: man:mariadbd(8)
             https://mariadb.com/kb/en/library/systemd/
    Process: 77695 ExecStartPre=/usr/libexec/mariadb-check-socket (code=exited, status=0/SUCCESS)
    Process: 77717 ExecStartPre=/usr/libexec/mariadb-prepare-db-dir mariadb.service (code=exited, status=0/SUCCESS)
    Process: 77813 ExecStartPost=/usr/libexec/mariadb-check-upgrade (code=exited, status=0/SUCCESS)
   Main PID: 77799 (mariadbd)
     Status: "Taking your SQL requests now..."
      Tasks: 13 (limit: 49928)
     Memory: 77.5M
        CPU: 387ms
     CGroup: /system.slice/mariadb.service
             └─77799 /usr/libexec/mariadbd --basedir=/usr

Jun 29 19:29:28 kip-alma9srv.citizix.com mariadb-prepare-db-dir[77756]: See the MariaDB Knowledgebase at https://mariadb.com/kb or the
Jun 29 19:29:28 kip-alma9srv.citizix.com mariadb-prepare-db-dir[77756]: MySQL manual for more instructions.
Jun 29 19:29:28 kip-alma9srv.citizix.com mariadb-prepare-db-dir[77756]: Please report any problems at https://mariadb.org/jira
Jun 29 19:29:28 kip-alma9srv.citizix.com mariadb-prepare-db-dir[77756]: The latest information about MariaDB is available at https://m>
Jun 29 19:29:28 kip-alma9srv.citizix.com mariadb-prepare-db-dir[77756]: You can find additional information about the MySQL part at:
Jun 29 19:29:28 kip-alma9srv.citizix.com mariadb-prepare-db-dir[77756]: https://dev.mysql.com
Jun 29 19:29:28 kip-alma9srv.citizix.com mariadb-prepare-db-dir[77756]: Consider joining MariaDB's strong and vibrant community:
Jun 29 19:29:28 kip-alma9srv.citizix.com mariadb-prepare-db-dir[77756]: https://mariadb.org/get-involved/
Jun 29 19:29:28 kip-alma9srv.citizix.com mariadbd[77799]: 2022-06-29 19:29:28 0 [Note] /usr/libexec/mariadbd (mysqld 10.5.13-MariaDB) >
Jun 29 19:29:28 kip-alma9srv.citizix.com systemd[1]: Started MariaDB 10.5 database server.
```

Now that it is started, let us enable start on boot with this:

```sh
sudo systemctl enable mariadb
```

## Configuring MariaDB

For new MariaDB installations, the next step is to run the included security script. This script changes some of the less secure default options. We will use it to block remote **root** logins and to remove unused database users.

Run the security script:

```sh
sudo mysql_secure_installation
```

This will take you through a series of prompts where you can make some changes to your MariaDB installation's security options. The first prompt will ask you to enter the current database **root** password. Since we have not set one up yet, press `ENTER` to indicate “none”.

The next prompt asks you whether you'd like to set up a database **root** password. Type `N` and then press `ENTER`. The **root** account for MariaDB is tied closely to automated system maintenance, so we should not change the configured authentication methods for that account. Doing so would make it possible for a package update to break the database system by removing access to the administrative account. Later, we will cover how to optionally set up an additional administrative account for password access if socket authentication is not appropriate for your use case.

From there, you can press `Y` and then `ENTER` to accept the defaults for all the subsequent questions. This will remove some anonymous users and the test database, disable remote **root** logins, and load these new rules so that MariaDB immediately respects the changes you have made.

This is my server's output

```sh
$ sudo mysql_secure_installation

NOTE: RUNNING ALL PARTS OF THIS SCRIPT IS RECOMMENDED FOR ALL MariaDB
      SERVERS IN PRODUCTION USE!  PLEASE READ EACH STEP CAREFULLY!

In order to log into MariaDB to secure it, we'll need the current
password for the root user. If you've just installed MariaDB, and
haven't set the root password yet, you should just press enter here.

Enter current password for root (enter for none):
OK, successfully used password, moving on...

Setting the root password or using the unix_socket ensures that nobody
can log into the MariaDB root user without the proper authorisation.

You already have your root account protected, so you can safely answer 'n'.

Switch to unix_socket authentication [Y/n]
Enabled successfully!
Reloading privilege tables..
 ... Success!


You already have your root account protected, so you can safely answer 'n'.

Change the root password? [Y/n]
New password:
Re-enter new password:
Password updated successfully!
Reloading privilege tables..
 ... Success!


By default, a MariaDB installation has an anonymous user, allowing anyone
to log into MariaDB without having to have a user account created for
them.  This is intended only for testing, and to make the installation
go a bit smoother.  You should remove them before moving into a
production environment.

Remove anonymous users? [Y/n]
 ... Success!

Normally, root should only be allowed to connect from 'localhost'.  This
ensures that someone cannot guess at the root password from the network.

Disallow root login remotely? [Y/n]
 ... Success!

By default, MariaDB comes with a database named 'test' that anyone can
access.  This is also intended only for testing, and should be removed
before moving into a production environment.

Remove test database and access to it? [Y/n]
 - Dropping test database...
 ... Success!
 - Removing privileges on test database...
 ... Success!

Reloading the privilege tables will ensure that all changes made so far
will take effect immediately.

Reload privilege tables now? [Y/n]
 ... Success!

Cleaning up...

All done!  If you've completed all of the above steps, your MariaDB
installation should now be secure.

Thanks for using MariaDB!
```

## Testing MariaDB

Now that mariadb is all set up and is running, we need to confirm that it can accept connections.

To test, connect to mariadb with root user – `mysql -h 127.0.0.1 -u root -p`

Output:

```sh
$ mysql -h 127.0.0.1 -u root -p

Enter password:
Welcome to the MariaDB monitor.  Commands end with ; or \g.
Your MariaDB connection id is 13
Server version: 10.5.13-MariaDB MariaDB Server

Copyright (c) 2000, 2018, Oracle, MariaDB Corporation Ab and others.

Type 'help;' or '\h' for help. Type '\c' to clear the current input statement.

MariaDB [(none)]>
```

Check mariadb version:

```sh
MariaDB [(none)]> SELECT VERSION();
+-----------------+
| VERSION()       |
+-----------------+
| 10.5.13-MariaDB |
+-----------------+
1 row in set (0.000 sec)

MariaDB [(none)]>
```

For an additional check, you can try connecting to the database using the `mysqladmin` tool, which is a client that lets you run administrative commands. For example, this command says to connect to MariaDB as **root** and return the version using the Unix socket:

```sh
sudo mysqladmin version
```

You should receive output similar to this:

```sh
$ sudo mysqladmin version

mysqladmin  Ver 9.1 Distrib 10.5.13-MariaDB, for Linux on x86_64
Copyright (c) 2000, 2018, Oracle, MariaDB Corporation Ab and others.

Server version  10.5.13-MariaDB
Protocol version 10
Connection  Localhost via UNIX socket
UNIX socket  /var/lib/mysql/mysql.sock
Uptime:   2 min 19 sec

Threads: 1  Questions: 24  Slow queries: 0  Opens: 20  Open tables: 13  Queries per second avg: 0.172
```

This means that MariaDB is up and running and that your user is able to authenticate successfully.

## Conclusion

In this guide you installed MariaDB to act as an SQL server. During the installation process you also secured the server.
