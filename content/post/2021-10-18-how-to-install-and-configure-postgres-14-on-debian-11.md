---
title: How to Install and Configure Postgres 14 on Debian 11
description: "Install and configure PostgreSQL 14 on Debian 11 with this step-by-step guide covering the Postgres apt repository, setup, users, and remote connections."
author: Eutychus Towett
type: post
date: 2021-10-18T04:49:46+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-and-configure-postgres-14-on-debian-11/
categories:
  - Database
  - How-To
  - Linux
tags:
  - debian
  - linux
  - postgres

---
In this guide we are going to install Postgresql 14 in Debian 11.

Postgresql is an open source object-relational database system with over 30 years of active development that has earned it a strong reputation for reliability, feature robustness, and performance. Postgres, is a free and open-source relational database management system emphasizing extensibility and SQL compliance. It was originally named POSTGRES, referring to its origins as a successor to the Ingres database developed at the University of California, Berkeley. PostgreSQL is used as the primary data store or data warehouse for many web, mobile, geospatial, and analytics applications. PostgreSQL can store structured and unstructured data in a single product.

Check these also:

  * [How to Use Ansible to Install and Configure Postgres 14 on Debian 11](/how-to-use-ansible-to-install-and-configure-postgres-14-on-debian-11/ "https://citizix.com/how-to-use-ansible-to-install-and-configure-postgres-14-on-debian-11/")
  * [How to Install & Configure Postgres 14 on FreeBSD 13](/how-to-install-configure-postgres-14-on-freebsd-13/)
  * [Postgres Permissions – Create, Update, Delete Database Users](/postgres-create-user-create-database-and-manage-access/)
  * [How to Install and Configure PostgreSQL 17 on Rocky Linux 9 and AlmaLinux 9](/how-to-install-and-configure-postgres-17-on-rocky-alma-linux-9/)
  * [How to Run PostgreSQL 18 with Docker and Docker Compose](/how-to-run-postgresql-with-docker-and-docker-compose/)
  * [How to Install and Configure Postgres 14 Ubuntu 22.04](/how-to-install-and-configure-postgres-14-ubuntu-22-04/)
  * [How to Install and Configure Postgres 14 Ubuntu 20.04](/how-to-install-and-configure-postgres-14-ubuntu-20-04/ "Install Postgres 14 Ubuntu 20.04")
  * [How to Install & Configure Postgres 14 on OpenSUSE Leap 15.3](/how-to-install-configure-postgres-14-on-opensuse-leap-15-3/)

## Prerequisites

To follow along, ensure you have the following:

  1. Debian 11 Server
  2. Root access to the server or user with root access
  3. Internet access from the server
  4. Basic knowledge of Linux terminal

## Table of contents

  1. Ensure the server is up to date
  2. Installing and starting Postgres Server
  3. PostgreSQL Roles and Databases Authentication Methods
  4. Connecting to postgres database
  5. Configuring postgres 14 instance for remote access
  6. User management

## 1. Ensure that your system packages are up to date

Let’s refresh your server’s local package index using this command:

```sh
sudo apt update
```

Then we upgrade the packages in our system with this:

```sh
sudo apt -y upgrade
```

Let us also install necessary utility packages that we will use

```sh
sudo apt -y install gnupg2 wget
```

## 2. Installing Postgres 14

Postgres is provided in the default Debian repositories. To check the version provides, use this command:

```sh
sudo apt-cache search postgresql | grep postgresql
```

The default packages provided by the default repositories are postgres 12. If you are interested in Postgres 12 you can install with the following commands. The `-contrib` package that adds some additional utilities and functionality:

```sh
sudo apt install postgresql postgresql-contrib
```

Since we are looking to install Postgres 14, we will need to add an additional repository that provide the packages. Create the file repository configuration

```sh
sudo sh -c 'echo "deb http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list'
```

Then import the repository signing key:

```sh
wget --quiet -O - https://www.postgresql.org/media/keys/ACCC4CF8.asc | sudo apt-key add -
```

Now let’s update the package lists for the new repos to reflect:

```sh
sudo apt -y update
```

Then finally we install the latest version of Postgres:

```sh
sudo apt -y install postgresql
```

Once the installation is successful, Postgres 14 will be started.

Use this command to check the service status:

```sh
$ sudo systemctl status postgresql
● postgresql.service - PostgreSQL RDBMS
     Loaded: loaded (/lib/systemd/system/postgresql.service; enabled; vendor preset: enabled)
     Active: active (exited) since Mon 2021-10-18 04:33:26 UTC; 33s ago
    Process: 4788 ExecStart=/bin/true (code=exited, status=0/SUCCESS)
   Main PID: 4788 (code=exited, status=0/SUCCESS)
        CPU: 877us

Oct 18 04:33:26 ip-10-2-40-246 systemd[1]: Starting PostgreSQL RDBMS...
Oct 18 04:33:26 ip-10-2-40-246 systemd[1]: Finished PostgreSQL RDBMS.
```

Next, let’s erify the installation by connecting to the PostgreSQL database server and checking its version. Use this command:

```sh
sudo -u postgres psql -c "SELECT version();"
```

Output

```sh
$ sudo -u postgres psql -c "SELECT version();"
                                                           version
-----------------------------------------------------------------------------------------------------------------------------
 PostgreSQL 14.0 (Debian 14.0-1.pgdg110+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 10.2.1-6) 10.2.1 20210110, 64-bit
(1 row)
```

### 3. PostgreSQL Roles and Databases Authentication Methods

PostgreSQL uses a concept called `roles` to handle client authentication and authorization. By default, Postgres is set up to use `ident authentication`, meaning that it associates Postgres roles with a matching Unix/Linux system account. If a role exists within Postgres, a Unix/Linux username with the same name is able to sign in as that role.

The installation procedure created a user account called `postgres `that is associated with the default `postgres` role. In order to use PostgreSQL, you can log in to that account.

PostgreSQL supports multiple authentication methods . The most commonly-used methods are:

  * `Trust` – A role can connect without a password, as long as the conditions defined in the `pg_hba.conf` are met.
  * `Password` – A role can connect by providing a password. The passwords can be stored as `scram-sha-256`, `md5`, and `password` (`clear-text`).
  * `Ident` – Only supported on TCP/IP connections. It works by obtaining the client’s operating system user name, with an optional user name mapping.
  * `Peer` – Same as Ident, but it is supported on local connections only.

### 4. Connecting to postgres database

  1. By Switching to `postres` user

Switch over to the postgres account on your server by typing this in the terminal;:

```sh
sudo -i -u postgres
```

You can now access a Postgres prompt immediately by typing:

```sh
$ psql
psql (14.0 (Debian 14.0-1.pgdg110+1))
Type "help" for help.

postgres=#
```

This will log you into the PostgreSQL prompt, and from here you are free to interact with the database management system right away.

2. By running the command as `postgres` user

Use this to run the command directly as the `postgres` user using sudo

```sh
sudo -u postgres psql
```

Output:

```sh
$ sudo -u postgres psql
psql (14.0 (Debian 14.0-1.pgdg110+1))
Type "help" for help.

postgres=#
```

### 5. Configuring postgres 14 instance for remote access

To achieve this, we will modify postgres configuration files. We need to open the files and adjust the configs are required. The main configuration file for Postgresql 14 can be found in this path `/etc/postgresql/14/main/pg_hba.conf`

Let’s change peer identification to trust:

```sh
sed -i '/^local/s/peer/trust/' /etc/postgresql/14/main/pg_hba.conf
```

Change ident identification to md5 to allow password login.

```sh
sed -i '/^host/s/ident/md5/' /etc/postgresql/14/main/pg_hba.conf
```

Add a block to allow access from everywhere:

Add this content to the file `/etc/postgresql/14/main/pg_hba.conf`

```conf
host    all             all             0.0.0.0/0                md5
```

Ensure PostgreSQL is listening on *

Add this line to the config here `/etc/postgresql/14/main/postgresql.conf`

```text
listen_addresses='*'
```

Enable and restart postgresql server to reload the configs

```sh
sudo systemctl restart postgresql
sudo systemctl enable postgresql
```

### 6. User management

#### Creating Superuser

Now that everything is set up, let us create a super user.  
Connect to the DB as postres role:

```sh
# sudo -u postgres psql
psql (14.0 (Debian 14.0-1.pgdg110+1))
Type "help" for help.

postgres=#
```

Create super user with name `root`:

```sql
CREATE ROLE root WITH LOGIN SUPERUSER CREATEDB CREATEROLE PASSWORD 'passwordhere';
```

Output:

```sh
# CREATE ROLE root WITH LOGIN SUPERUSER CREATEDB CREATEROLE PASSWORD 'passwordhere';
CREATE ROLE
postgres=# \du
                                   List of roles
 Role name |                         Attributes                         | Member of
-----------+------------------------------------------------------------+-----------
 postgres  | Superuser, Create role, Create DB, Replication, Bypass RLS | {}
 root      | Superuser, Create role, Create DB                          | {}

postgres=#
```

#### Managing Application Users

Use this to create a database, create a user and grant that user all accesss to that database:

```sql
create database app_db_name;
create user app_user with encrypted password 'dbpassword';
grant all privileges on database app_db_name to app_user;
```

Checkout this comprehensive guide on user and permission management in postgres [here][1].

#### Connecting to the instance from remote host

Use this command to connect to the postgres instance from local machine:

```sh
psql 'postgres://<username>:<password>@<host>:<port>/<db>?sslmode=disable'

# like
psql 'postgres://root:passwordhere@192.160.1.20:5432/postgres?sslmode=disable'
```

## Conclusion

Up to this point we have managed to install Postgresql 14 on an Debian 11 server, do some basic configurations then do basic user management.

 [1]: /postgres-create-user-create-database-and-manage-access/
