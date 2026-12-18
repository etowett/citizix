---
title: 'How to Install & Configure Postgres 14 on OpenSUSE Leap 15.3'
description: "Install and configure PostgreSQL 14 on OpenSUSE Leap 15.3 with the PGDG zypper repo. Initialize the database, manage roles, and enable remote access via psql."
author: Eutychus Towett
type: post
date: 2021-10-26T18:58:50+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-configure-postgres-14-on-opensuse-leap-15-3/
categories:
  - Database
  - Linux
tags:
  - linux
  - opensuse

---
Postgresql is an open source object-relational database system with over 30 years of active development that has earned it a strong reputation for reliability, feature robustness, and performance. Postgres, is a free and open-source relational database management system emphasizing extensibility and SQL compliance.

It was originally named POSTGRES, referring to its origins as a successor to the Ingres database developed at the University of California, Berkeley. PostgreSQL is used as the primary data store or data warehouse for many web, mobile, geospatial, and analytics applications. PostgreSQL can store structured and unstructured data in a single product.

In this guide we are going to install Postgresql 14 in OpenSUSE Leap 15.3

## Related Content

  * [How to Install & Configure Postgres 14 on FreeBSD 13](/how-to-install-configure-postgres-14-on-freebsd-13/)
  * [Postgres Permissions – Create, Update, Delete Database Users][1]
  * [How to Install and Configure PostgreSQL 17 on Rocky Linux 9 and AlmaLinux 9](/how-to-install-and-configure-postgres-17-on-rocky-alma-linux-9/)
  * [How to Run PostgreSQL 18 with Docker and Docker Compose][2]
  * [How to Install and Configure Postgres 14 Ubuntu 22.04][3]
  * [How to Install and Configure Postgres 14 on Debian 11](/how-to-install-and-configure-postgres-14-on-debian-11/)
  * [How to Install and Configure Postgres 14 Ubuntu 20.04](/how-to-install-and-configure-postgres-14-ubuntu-20-04/)

## Prerequisites

To follow along, ensure you have the following:

  1. Updated Opensuse Leap 15 server
  2. Root access to the server or user with root access
  3. Internet access from the server
  4. Basic knowledge of Linux terminal

## Table of contents

  1. Ensure the server is up to date
  2. Installing and starting Postgres Server
  3. PostgreSQL Roles and Databases Authentication Methods
  4. Connecting to postgres database
  5. Configuring postgres 14 instance for remote access
  6. User management in Postgres 14

### 1. Ensure the server is up to date

Before proceeding, let us ensure that our server has up to date packages. First, update the repo package database

```sh
~> sudo zypper ref
Repository 'Update repository of openSUSE Backports' is up to date.
Repository 'Debug Repository' is up to date.
Repository 'Update Repository (Debug)' is up to date.
Repository 'Non-OSS Repository' is up to date.
Repository 'Main Repository' is up to date.
Repository 'Update repository with updates from SUSE Linux Enterprise 15' is up to date.
Repository 'Source Repository' is up to date.
Repository 'Main Update Repository' is up to date.
Repository 'Update Repository (Non-Oss)' is up to date.
All repositories have been refreshed.
```

Then use this command to update the packages:

```sh
~> sudo zypper up
Retrieving repository 'Update repository with updates from SUSE Linux Enterprise 15' metadata ...................................[done]
Building repository 'Update repository with updates from SUSE Linux Enterprise 15' cache ........................................[done]
Loading repository data...
Reading installed packages...
Nothing to do.
```

### 2. Installing and starting Postgres Server

By default, Opensuse Leap does not contain Postgresql repos. We will use the repo provided by the postgres team to set up repositories for postgres 14. This will allow us to install Postgres.

Let us Install the Postgres repository using this command:

```sh
sudo zypper addrepo https://download.postgresql.org/pub/repos/zypp/repo/pgdg-sles-15-pg14.repo
```

Then before installing, refresh the repos using this command:

```sh
sudo zypper ref
```

Finally install PostgreSQL 14 server. We are also installing the Contrib package which provides several additional features for the PostgreSQL database system:

```sh
sudo zypper in postgresql14-server postgresql14-contrib
```

Once the installation is complete, initialize the PostgreSQL database with the following command:

```text
~> sudo /usr/pgsql-14/bin/postgresql-14-setup initdb
Initializing database ... OK
```

Start the postgres using this command:

```sh
sudo systemctl start postgresql-14
```

Then enable the service so it starts when the server reboots.

```sh
~> sudo systemctl enable postgresql-14
Created symlink /etc/systemd/system/multi-user.target.wants/postgresql-14.service → /usr/lib/systemd/system/postgresql-14.service.
```

Confirm that Postgres is running:

```sh
~> sudo systemctl status postgresql-14
● postgresql-14.service - PostgreSQL 14 database server
     Loaded: loaded (/usr/lib/systemd/system/postgresql-14.service; enabled; vendor preset: disabled)
     Active: active (running) since Tue 2021-10-26 18:52:54 UTC; 38s ago
       Docs: https://www.postgresql.org/docs/14/static/
   Main PID: 26244 (postmaster)
      Tasks: 8 (limit: 4587)
     CGroup: /system.slice/postgresql-14.service
             ├─26244 /usr/pgsql-14/bin/postmaster -D /var/lib/pgsql/14/data/
             ├─26245 postgres: logger
             ├─26247 postgres: checkpointer
             ├─26248 postgres: background writer
             ├─26249 postgres: walwriter
             ├─26250 postgres: autovacuum launcher
             ├─26251 postgres: stats collector
             └─26252 postgres: logical replication launcher

Oct 26 18:52:54 ip-10-2-40-60 systemd[1]: Starting PostgreSQL 14 database server...
Oct 26 18:52:54 ip-10-2-40-60 postmaster[26244]: 2021-10-26 18:52:54.691 UTC [26244] LOG:  redirecting log output to logging collector>
Oct 26 18:52:54 ip-10-2-40-60 postmaster[26244]: 2021-10-26 18:52:54.691 UTC [26244] HINT:  Future log output will appear in directory>
Oct 26 18:52:54 ip-10-2-40-60 systemd[1]: Started PostgreSQL 14 database server.
```

The `Active: active (running)` shows that the service is up and running.

Next, let us verify that the installation was successful by connecting to the PostgreSQL database server and printing its version:

```sh
sudo -u postgres psql -c "SELECT version();"
```

Output:

```sh
~> sudo -u postgres psql -c "SELECT version();"
                                      version
------------------------------------------------------------------------------------
 PostgreSQL 14.0 on x86_64-pc-linux-gnu, compiled by gcc (SUSE Linux) 7.5.0, 64-bit
(1 row)
```

### 3. PostgreSQL Roles and Databases Authentication Methods

PostgreSQL uses a concept called `roles` to handle client authentication and authorization. By default, Postgres is set up to use `ident authentication`, meaning that it associates Postgres roles with a matching Unix/Linux system account. If a role exists within Postgres, a Unix/Linux username with the same name is able to sign in as that role.

The installation procedure created a user account called `postgres` that is associated with the default `postgres` role. In order to use PostgreSQL, you can log in to that account.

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
~> psql
psql (14.0)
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
~> sudo -u postgres psql
psql (14.0)
Type "help" for help.

postgres=#
```

### 5. Configuring postgres 14 instance for remote access

To achieve this, we will modify postgres configuration files. We need to open the files and adjust the configs are required. The main configuration file for Postgresql 14 can be found in this path `/var/lib/pgsql/14/data/pg_hba.conf`

Let’s change peer identification to trust:

```sh
sed -i '/^local/s/peer/trust/' /var/lib/pgsql/14/data/pg_hba.conf
```

Change ident identification to md5 to allow password login.

```sh
sed -i '/^host/s/ident/md5/' /var/lib/pgsql/14/data/pg_hba.conf
```

Add a block to allow access from everywhere:

Add this content to the file `/var/lib/pgsql/14/data/pg_hba.conf`

```conf
host    all             all             0.0.0.0/0                md5
```

Ensure PostgreSQL is listening on *

Add this line to the config here `/var/lib/pgsql/14/data/postgresql.conf`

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
~> sudo -u postgres psql
psql (14.0)
Type "help" for help.

postgres=#
```

Create super user with name `root`:

```sql
CREATE ROLE root WITH LOGIN SUPERUSER CREATEDB CREATEROLE PASSWORD 'passwordhere';
```

Output:

```sql
postgres=# CREATE ROLE root WITH LOGIN SUPERUSER CREATEDB CREATEROLE PASSWORD 'passwordhere';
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

Up to this point we have managed to install Postgresql 14 on an Opensuse Leap 15.3 server, do some basic configurations then do basic user management.

 [1]: /postgres-create-user-create-database-and-manage-access/
 [2]: /how-to-run-postgresql-with-docker-and-docker-compose/
 [3]: /how-to-install-and-configure-postgres-14-ubuntu-22-04/
