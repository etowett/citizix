---
title: How to Install and Configure Postgres 14 on Rocky Linux 9
description: "Install and configure PostgreSQL 14 on Rocky Linux 9 using the official PGDG repo, start the service, set passwords, and create databases, users, and roles."
keywords: ["postgres", "databases", "rocky-linux", "alma-linux"]
author: Eutychus Towett
type: post
date: 2022-08-03T13:55:42+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-and-configure-postgres-14-on-rocky-linux-9/
categories:
  - Database
tags:
  - postgres
  - rocky-linux
---

In this guide we are going to install Postgresql 14 in Rocky Linux 9.

Postgresql is an open source object-relational database system with over 30 years of active development that has earned it a strong reputation for reliability, feature robustness, and performance. Postgres, is a free and open-source relational database management system emphasizing extensibility and SQL compliance. It was originally named POSTGRES, referring to its origins as a successor to the Ingres database developed at the University of California, Berkeley. PostgreSQL is used as the primary data store or data warehouse for many web, mobile, geospatial, and analytics applications. PostgreSQL can store structured and unstructured data in a single product.

Check these also:

- [How to Install and Configure PostgreSQL 17 on Rocky Linux 9 and AlmaLinux 9](/how-to-install-and-configure-postgres-17-on-rocky-alma-linux-9/)
- [How to Install & Configure Postgres 14 on FreeBSD 13](/how-to-install-configure-postgres-14-on-freebsd-13/)
- [Postgres Permissions - Create, Update, Delete Database Users](/postgres-create-user-create-database-and-manage-access/)
- [How to Run PostgreSQL 18 with Docker and Docker Compose](/how-to-run-postgresql-with-docker-and-docker-compose/)
- [How to Install and Configure Postgres 14 on Debian 11](/how-to-install-and-configure-postgres-14-on-debian-11/)
- [How to Install and Configure Postgres 14 Ubuntu 20.04](/how-to-install-and-configure-postgres-14-ubuntu-20-04/)
- [How to Install & Configure Postgres 14 on OpenSUSE Leap 15.3](/how-to-install-configure-postgres-14-on-opensuse-leap-15-3/)
- [How to Backup and Restore Postgres Database](/how-to-backup-and-restore-postgres-database/)

## Prerequisites

To follow along, ensure you have the following:

- Rocky Linux 9 server
- Root access to the server or user with root access
- Internet access from the server
- Basic knowledge of Linux terminal

## Ensure the server is up to date

Before proceeding, let us ensure that our server has up to date packages. Use this command to update the packages:

```sh
sudo dnf update -y
```

## Installing and starting Postgres Server

The default repositories for Rocky Linux 9 has an older version of PostgresQL.

We will use the repo provided by the postgres team to set up repositories for postgres 14 then install the package.

Let us Install the repository RPM using this command:

```sh
sudo dnf install -y https://download.postgresql.org/pub/repos/yum/reporpms/EL-9-x86_64/pgdg-redhat-repo-latest.noarch.rpm
```

Finally install PostgreSQL 14 server:

```sh
sudo dnf install -y postgresql14-server
```

Let's also install the Contrib package which provides several additional features for the PostgreSQL database system:

```sh
sudo dnf install -y postgresql14-contrib
```

Once the installation is complete, initialize the PostgreSQL database with the following command:

```sh
$ sudo /usr/pgsql-14/bin/postgresql-14-setup initdb

Initializing database ... OK
```

Start the postgres service with this command:

```sh
sudo systemctl start postgresql-14
```

Then enable the service so it starts when the server reboots.

```sh
sudo systemctl enable postgresql-14
```

Confirm that Postgres is running:

```sh
$ sudo systemctl status postgresql-14

● postgresql-14.service - PostgreSQL 14 database server
     Loaded: loaded (/usr/lib/systemd/system/postgresql-14.service; enabled; vendor preset: disabled)
     Active: active (running) since Tue 2022-07-05 19:00:58 UTC; 1min 2s ago
       Docs: https://www.postgresql.org/docs/14/static/
   Main PID: 112444 (postmaster)
      Tasks: 8 (limit: 49928)
     Memory: 16.6M
        CPU: 62ms
     CGroup: /system.slice/postgresql-14.service
             ├─112444 /usr/pgsql-14/bin/postmaster -D /var/lib/pgsql/14/data/
             ├─112445 "postgres: logger "
             ├─112447 "postgres: checkpointer "
             ├─112448 "postgres: background writer "
             ├─112449 "postgres: walwriter "
             ├─112450 "postgres: autovacuum launcher "
             ├─112451 "postgres: stats collector "
             └─112452 "postgres: logical replication launcher "

Jul 05 19:00:58 kip-rocky9.citizix.com systemd[1]: Starting PostgreSQL 14 database server...
Jul 05 19:00:58 kip-rocky9.citizix.com postmaster[112444]: 2022-07-05 19:00:58.863 UTC [112444] LOG:  redirecting log output to logging collector process
Jul 05 19:00:58 kip-rocky9.citizix.com postmaster[112444]: 2022-07-05 19:00:58.863 UTC [112444] HINT:  Future log output will appear in directory "log".
Jul 05 19:00:58 kip-rocky9.citizix.com systemd[1]: Started PostgreSQL 14 database server.
```

The `Active: active (running)` shows that the service is up and running.

Next, let us verify that the installation was successful by connecting to the PostgreSQL database server and printing its version:

```sh
sudo -u postgres psql -c "SELECT version();"
```

Output:

```sh
$ sudo -u postgres psql -c "SELECT version();"
                                                 version
----------------------------------------------------------------------------------------------------------
 PostgreSQL 14.4 on x86_64-pc-linux-gnu, compiled by gcc (GCC) 11.2.1 20220127 (Red Hat 11.2.1-9), 64-bit
(1 row)
```

## PostgreSQL Roles and Databases Authentication Methods

PostgreSQL uses a concept called `roles` to handle client authentication and authorization. By default, Postgres is set up to use `ident authentication`, meaning that it associates Postgres roles with a matching Unix/Linux system account. If a role exists within Postgres, a Unix/Linux username with the same name is able to sign in as that role.

The installation procedure created a user account called `postgres` that is associated with the default `postgres` role. In order to use PostgreSQL, you can log in to that account.

PostgreSQL supports multiple authentication methods . The most commonly-used methods are:

- `Trust` - A role can connect without a password, as long as the conditions defined in the `pg_hba.conf` are met.
- `Password` - A role can connect by providing a password. The passwords can be stored as `scram-sha-256`, `md5`, and `password` (`clear-text`).
- `Ident` - Only supported on TCP/IP connections. It works by obtaining the client's operating system user name, with an optional user name mapping.
- `Peer` - Same as Ident, but it is supported on local connections only.

## Connecting to postgres database

### By Switching to `postres` user

Switch over to the postgres account on your server by typing this in the terminal;:

```sh
sudo -i -u postgres
```

You can now access a Postgres prompt immediately by typing:

```sh
$ psql

psql (14.4)
Type "help" for help.

postgres=#
```

This will log you into the PostgreSQL prompt, and from here you are free to interact with the database management system right away.

### By running the command as `postgres` user

Use this to run the command directly as the `postgres` user using sudo

```sh
sudo -u postgres psql
```

Output:

```sh
$ sudo -u postgres psql
psql (14.0)
Type "help" for help.

postgres=#
```

Ensure that you run the above command as a user that has sudo privileges.

## Configuring postgres 14 instance for remote access

To achieve this, we will modify postgres configuration files. We need to open the files and adjust the configs are required. The main configuration file for Postgresql 14 can be found in this path `/var/lib/pgsql/14/data/pg_hba.conf`

Let's change peer identification to trust:

```sh
sed -i '/^local/s/peer/trust/' /var/lib/pgsql/14/data/pg_hba.conf
```

Change ident identification to md5 to allow password login.

```sh
sed -i '/^host/s/ident/md5/' /var/lib/pgsql/14/data/pg_hba.conf
```

Add a block to allow access from everywhere:

Add this content to the file `/var/lib/pgsql/14/data/pg_hba.conf`

```sh
host    all             all             0.0.0.0/0                md5
```

Ensure PostgreSQL is listening on *

Add this line to the config here `/var/lib/pgsql/14/data/postgresql.conf`

```sh
listen_addresses='*'
```

Enable and restart postgresql server to reload the configurations:

```sh
sudo systemctl restart postgresql-14
```

## User management

### Creating Superuser

Now that everything is set up, let us create a super user.
Connect to the DB as postres role:

```sh
$ sudo -u postgres psql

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

### Managing Application Users

Use this to create a database, create a user and grant that user all accesss to that database:

```sh
create database app_db_name;
create user app_user with encrypted password 'dbpassword';
grant all privileges on database app_db_name to app_user;
```

Checkout this comprehensive guide on user and permission management in postgres [here](/postgres-create-user-create-database-and-manage-access/).

### Connecting to the instance from remote host

Use this command to connect to the postgres instance from local machine:

```sh
psql 'postgres://<username>:<password>@<host>:<port>/<db>?sslmode=disable'

# like
psql 'postgres://root:passwordhere@192.160.1.20:5432/postgres?sslmode=disable'
```

## Conclusion

Up to this point we have managed to install Postgresql 14 on an Rocky Linux 9 server, do some basic configurations then do basic user management.
