---
title: "Zabbix 7 With PostgreSQL and Nginx on Rocky/Alma Linux 9"
description: "Install Zabbix 7.0 LTS on Rocky Linux 9 or AlmaLinux 9 with a PostgreSQL backend and Nginx frontend, plus the SELinux and firewall steps to get it running."
keywords: ["zabbix", "monitoring", "postgresql", "rocky-linux", "alma-linux", "nginx"]
date: 2025-01-24T08:39:15+03:00
lastmod: 2026-09-26T10:16:57+00:00
author: Eutychus Towett
type: post
url: /how-to-install-and-configure-zabbix-7-with-postgresql-and-nginx-on-rocky-alma-linux-9/
categories:
  - Monitoring
  - Open Source
tags:
  - zabbix
  - postgresql
  - rocky-linux
  - alma-linux
  - nginx
---
Monitoring the health and performance of servers, services, and network infrastructure is a crucial part of systems administration. [Zabbix](https://www.zabbix.com/) is a powerful open-source monitoring tool that allows you to collect metrics, visualize them, trigger alerts, and automate remediation steps.

In this guide, we'll walk through how to install and set up **Zabbix 7** with a **PostgreSQL** database backend and **Nginx** web server on **Rocky Linux 9** or **AlmaLinux 9**. This guide assumes a fresh server and walks you through every step, making it beginner-friendly.

---

## Step 1: Update System Packages

Before installing anything, it's good practice to ensure your system is up to date:

```sh
sudo dnf -y update
```

### Install Common Utilities

We'll install `vim` (a text editor) and other tools we may need later.

```sh
sudo dnf install -y vim
```

---

## Step 2: Configure the Zabbix Repository

Zabbix provides its own official repository. However, **EPEL** (Extra Packages for Enterprise Linux) can also include older versions of Zabbix which may conflict.

### (Optional) Check or Enable EPEL

If EPEL is not enabled, see our guide: [How to Enable EPEL on Rocky, AlmaLinux and RHEL 8, 9 and 10](/how-to-install-and-enable-epel-repo-on-rocky-alma-linux-9/)

### Exclude Zabbix from EPEL

To prevent EPEL from interfering with the installation:

```sh
sudo vim /etc/yum.repos.d/epel.repo
```

In the `[epel]` section, add or modify the following:

```conf
[epel]
...
excludepkgs=zabbix*
```

### Add Zabbix Official Repository

Install the Zabbix 7.0 LTS repository RPM. 7.0 is the long-term support release (full support until June 2027, security fixes until June 2029), so it is the right choice for a server you want to leave running:

```sh
sudo rpm -Uvh https://repo.zabbix.com/zabbix/7.0/rocky/9/x86_64/zabbix-release-latest-7.0.el9.noarch.rpm
```

On AlmaLinux, swap `rocky` for `alma` in the URL.

> An earlier version of this guide used the Zabbix 7.2 repository. 7.2 was a short-lived standard release and is no longer supported; check the [Zabbix life cycle page](https://www.zabbix.com/life_cycle_and_release_policy) before picking a newer version.

Then clean up the `dnf` cache:

```sh
sudo dnf clean all
```

---

## Step 3: Install Zabbix Components

We will now install:

- `zabbix-server-pgsql`: the core server package configured for PostgreSQL
- `zabbix-web-pgsql`: the web frontend
- `zabbix-nginx-conf`: Nginx-based web configuration
- `zabbix-sql-scripts`: SQL schemas
- `zabbix-agent`: the monitoring agent that runs on the host
- `zabbix-selinux-policy`: SELinux rules for Zabbix

Run:

```sh
sudo dnf install zabbix-server-pgsql zabbix-web-pgsql zabbix-nginx-conf \
  zabbix-sql-scripts zabbix-selinux-policy zabbix-agent
```

---

## Step 4: Set Up the PostgreSQL Database

Zabbix needs a backend database. We’ll use PostgreSQL. You must have it installed and running already. If not, follow: [How to Install and Configure PostgreSQL 17 on Rocky/Alma Linux 9](/how-to-install-and-configure-postgres-17-on-rocky-alma-linux-9/)

### Create a PostgreSQL User for Zabbix

```sh
sudo -u postgres createuser --pwprompt zabbix
```

When prompted, enter a secure password and remember it.

### Create the Zabbix Database

```sh
sudo -u postgres createdb -O zabbix zabbix
```

This creates a database named `zabbix` owned by the user `zabbix`.

### Import Initial Schema and Data

Now load the initial schema into the database. This runs as the `zabbix` system user (created by the `zabbix-server-pgsql` package), so PostgreSQL's local peer authentication lets it in without a password prompt:

```sh
zcat /usr/share/zabbix/sql-scripts/postgresql/server.sql.gz | sudo -u zabbix psql zabbix
```

---

## Step 5: Configure Zabbix Server

We now tell the Zabbix server where to find the database and how to connect.

Edit the configuration file:

```sh
sudo vim /etc/zabbix/zabbix_server.conf
```

Find the line for `DBPassword` and set it to the PostgreSQL password you used earlier:

```conf
DBPassword=your_password_here
```

Save and close the file.

---

## Step 6: Configure Nginx for Zabbix Frontend

Edit the Nginx configuration provided by Zabbix:

```sh
sudo vim /etc/nginx/conf.d/zabbix.conf
```

Uncomment and edit these lines:

```conf
listen 8080;
server_name zabbix.citizix.com;
```

Make sure the domain (`zabbix.citizix.com`) resolves to your server's IP address. You can use your local `/etc/hosts` file or DNS.

### Open the Firewall and Set SELinux Booleans

Rocky and AlmaLinux run `firewalld` by default, so open port 8080 (the server and agent ports are only needed if other hosts will report to this server):

```sh
sudo firewall-cmd --permanent --add-port=8080/tcp
sudo firewall-cmd --permanent --add-port={10050,10051}/tcp
sudo firewall-cmd --reload
```

With SELinux in enforcing mode, allow the web frontend to talk to the Zabbix server and to PostgreSQL (the frontend connects to PostgreSQL over `localhost`, which counts as a network connection):

```sh
sudo setsebool -P httpd_can_connect_zabbix on
sudo setsebool -P httpd_can_network_connect_db on
```

---

## Step 7: Start and Enable Services

Start the Zabbix server and agent processes, Nginx, and PHP-FPM:

```sh
sudo systemctl restart zabbix-server zabbix-agent nginx php-fpm
```

Enable these services to start on boot:

```sh
sudo systemctl enable zabbix-server zabbix-agent nginx php-fpm
```

---

## Step 8: Complete the Setup in the Web UI

Visit the Zabbix frontend in your browser:

```text
http://zabbix.citizix.com:8080
```

You’ll be guided through a web-based setup wizard:

1. **Pre-requisites Check**: Ensure all PHP modules and settings are correct.
2. **Database Connection**: Enter PostgreSQL DB name (`zabbix`), username (`zabbix`), and the password you created.
3. **Zabbix Server Details**: Name your monitoring server and set a timezone.
4. **Configuration File Creation**: Zabbix will generate `/etc/zabbix/web/zabbix.conf.php`.

Once successful, you’ll see:

```txt
Congratulations! You have successfully installed Zabbix frontend.
Configuration file "etc/zabbix/web/zabbix.conf.php" created.
```

Click the **Finish** button.

### Login Credentials

Use the default login:

- **Username**: `Admin`
- **Password**: `zabbix`

> ⚠️ You should change this password immediately after logging in for security purposes.

---

## 🎉 Success! You Now Have Zabbix 7 Monitoring Set Up

You now have a fully functional monitoring solution with:

- Zabbix Server and Agent
- PostgreSQL database backend
- Nginx + PHP frontend

From here, you can begin:

- Adding monitored hosts (see [How to Add a Host in Zabbix Server to Monitor](/how-to-add-host-in-zabbix-server-to-monitor/))
- Setting up dashboards
- Creating triggers and actions
- Monitoring system health, services, and network performance

Zabbix is highly extensible and has a large community. Don’t hesitate to explore the [official documentation](https://www.zabbix.com/documentation/current/en/manual) for advanced features.

---

## ✅ What’s Next?

- Set up HTTPS with Let's Encrypt (see [How to Secure Nginx With Let's Encrypt on Rocky Linux/Alma Linux 9](/how-to-secure-nginx-with-letsencrypt-on-rocky-linux-alma-linux-9/))
- Add email or Telegram notifications
- Configure user roles and security
- Explore low-level discovery and template linking

Happy monitoring!
