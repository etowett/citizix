---
title: How to manage Postgres users and database permissions
description: "Postgres user and database management guide: create databases and users, grant and update access permissions, set up superusers, and run basic psql commands."
author: Eutychus Towett
type: post
date: 2021-08-24T16:57:32+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /postgres-create-user-create-database-and-manage-access/
categories:
  - Database
tags:
  - postgres

---
In this guide, we are going to see how to manage users and database permissions in postgres, i.e. Creating postgres database, creating 

postgres user, granting user access to 

postgres databases, updating user permissions and deleting user and database when no longer needed.

PostgreSQL, also known as Postgres, is a free and open-source relational database management system emphasizing extensibility and SQL compliance.

#### Related Content:

  * [How to Install and Configure Postgres 14 on Debian 11](/how-to-install-and-configure-postgres-14-on-debian-11/ "https://citizix.com/how-to-install-and-configure-postgres-14-on-debian-11/")
  * [How to Use Ansible to Install and Configure Postgres 14 on Debian 11](/how-to-use-ansible-to-install-and-configure-postgres-14-on-debian-11/)
  * [How to Install & Configure Postgres 14 on FreeBSD 13](/how-to-install-configure-postgres-14-on-freebsd-13/)
  * [How to Run PostgreSQL 18 with Docker and Docker Compose](/how-to-run-postgresql-with-docker-and-docker-compose/)
  * [How to Install and Configure PostgreSQL 17 on Rocky Linux 9 and AlmaLinux 9](/how-to-install-and-configure-postgres-17-on-rocky-alma-linux-9/)
  * [How to Install and Configure Postgres 14 Ubuntu 20.04](/how-to-install-and-configure-postgres-14-ubuntu-20-04/)
  * [How to Install & Configure Postgres 14 on OpenSUSE Leap 15.3](/how-to-install-configure-postgres-14-on-opensuse-leap-15-3/)
  * [How to Backup and Restore Postgres Database](/how-to-backup-and-restore-postgres-database/)

## Prerequisites

  * Postgres server installed in a server.
  * Access to the database server access

## Table of Content

  1. Connecting to the Postgres server
  2. Creating a database and a user
  3. Creating a superuser in postgres
  4. Basic Postgres commands

### 1. Connecting to the postgres server

What we need to do is connect to the db with a user with privileges that can run the postgres commands to create the database, user and grant privileges to that user. For the default installation, an OS postgres user will be created with access to the postgres database and you can login as that user by running any of these commands:

```sh
sudo -u postgres psql
```

If you do not have access to the server, you can login using pgsql command. This is the format:

```sh
psql 'postgres://<username>:<password>@<host>:<port>/<db>?sslmode=disable'
```

Example:

```sh
psql 'postgres://root:passwordhere@192.160.1.20:5432/postgres?sslmode=disable'
```

### 2. Creating a Database and user

To create a database

```sql
create database dbname;
```

To create a user with password:

```sql
create user dbuser with encrypted password 'dbpassword';
```

To grant the user full access to the database:

```sql
grant all privileges on database dbname to dbuser;
```

Postgres also comes with the utilities `createuser` and `createdb` that can be used to achieve the same function.

Create db and user:

```sh
sudo -u postgres createuser <username>
sudo -u postgres createdb <dbname>
```

To assign the user a password and grant access to the database, you will need to login to postgres:

```sh
$ sudo -u postgres psql
postgres=# alter user <username> with encrypted password '<password>';
psql=# grant all privileges on database <dbname> to <username> ;
```

This is the format for updating the user password

```sql
alter user <username> with encrypted password '<password>';
```

### 3. Creating a superuser

Create the user with the create user command then assign user the 

CREATEDB, 

CREATEROLE and 

SUPERUSER commands.

```sql
create user root with encrypted password 'rootpassword';
ALTER USER root CREATEDB;
ALTER USER root CREATEROLE;
ALTER USER root SUPERUSER;
```

### 4. Basic Postgres commands

Connecting to the database remotely:

```sh
# Usage
psql --set=sslmode=disable -h <host> --port <port> -d <dbname> -U <dbuser>
# example connecting as kip citizix to host 10.2.11.2 port 5432 database citizix
psql --set=sslmode=disable -h 10.2.11.2 --port 5432 -d citizix -U kip

# This will also work
psql "sslmode=disable host=<host> dbname=<dbname> port=<port> user=playpen_dev_user password=<password>"
# example connecting as kip citizix to host 10.2.11.2 port 5432 database citizix and password secret
psql "sslmode=disable host=10.2.11.2 dbname=citizix port=5432 user=kip password=secret"
```

Basic commands:

```sql
-- Switch to database dbname
\c dbname;

-- list databases
\l

-- list users
\du

-- list tables
\dt

-- Describe tablename
\d+ tablename
```
