---
title: "How to Setup PostgreSQL 18 on AlmaLinux 10 with Salt and PgBouncer"
description: "PostgreSQL 18 on AlmaLinux 10 with Salt and PgBouncer: install Postgres, harden firewalld, manage users and databases, and add PgBouncer connection pooling."
keywords:
  [
    "postgresql",
    "almalinux",
    "salt",
    "saltstack",
    "pgbouncer",
    "firewalld",
    "database",
    "postgres 18",
    "configuration management",
    "infrastructure as code",
    "database security",
    "connection pooling",
    "automation",
  ]
url: /how-to-setup-postgresql-18-on-almalinux-10-with-salt-and-pgbouncer/
type: post
author: Eutychus Towett
date: 2026-02-02T10:00:00+03:00
categories:
  - Linux
  - Database
  - DevOps
  - Infrastructure
tags:
  - postgresql
  - alma-linux
  - salt
  - saltstack
  - pgbouncer
  - firewalld
  - database
  - postgres
  - automation
  - devops
  - infrastructure-as-code
  - security
  - rhel
draft: true
---

PostgreSQL is a powerful, open-source relational database system. In this comprehensive guide, I'll show you how to set up PostgreSQL 18 on AlmaLinux 10 instances using Salt (SaltStack), including security hardening with firewalld, user management, database creation, and connection pooling with PgBouncer.

This guide is based on a real-world production setup I recently implemented for managing multiple database servers.

## Why Salt for PostgreSQL Management?

Salt (SaltStack) is a configuration management tool that allows you to:

- **Automate deployment** across multiple servers
- **Maintain consistency** in configuration across your infrastructure
- **Scale easily** - add new database servers with a single command
- **Version control** your infrastructure as code
- **Execute commands** on multiple servers simultaneously

## Architecture Overview

Our setup includes:

- **PostgreSQL 18** - Latest version with improved performance and features
- **Firewalld** - Firewall management with IP whitelisting
- **PgBouncer** - Connection pooling for better performance
- **Salt Master/Minion** - Configuration management
- **SCRAM-SHA-256 authentication** - Secure password authentication

### Connection Flow

```
Client Application → Firewall (IP Whitelist) → PgBouncer (Port 6432) → PostgreSQL (Port 5432)
```

## Prerequisites

Before starting, ensure you have:

- Salt master server set up and running
- Salt minion installed on target database server(s)
- AlmaLinux 10 installed on database server
- Root or sudo access to all servers
- Basic understanding of Salt states and pillars

### Installing Salt

If you haven't installed Salt yet, here's how to set it up:

On both master and minion:

```bash
# Add Salt repository
curl -fsSL https://github.com/saltstack/salt-install-guide/releases/latest/download/salt.repo | sudo tee /etc/yum.repos.d/salt.repo

# Install Salt master (on master server only)
sudo dnf install -y salt-master

# Install Salt minion (on all servers)
sudo dnf install -y salt-minion
```

Configure the minion to point to your master:

```bash
sudo vim /etc/salt/minion
```

Add:

```yaml
master: YOUR_SALT_MASTER_IP
id: db-server-prod
```

Start services:

```bash
# On master
sudo systemctl enable --now salt-master

# On minion
sudo systemctl enable --now salt-minion

# On master, accept the minion's key
sudo salt-key -L
sudo salt-key -A

# Test connectivity
sudo salt '*' test.ping
```

## Salt State Structure

Create the following directory structure in your Salt file server root (typically `/srv/salt`):

```
/srv/salt/
├── top.sls
├── postgresql/
│   ├── init.sls
│   └── pg_hba.conf.j2
├── pgbouncer/
│   ├── init.sls
│   ├── pgbouncer.ini.j2
│   ├── pgbouncer.service
│   └── userlist.txt.j2
└── firewall/
    └── init.sls

/srv/pillar/
├── top.sls
└── common.sls
```

## Step 1: Configure Grains for Server Roles

Grains are metadata about minions. We'll use them to assign roles to servers.

Create `/srv/salt/grains/init.sls`:

```yaml
# Set server role grains
set-grains:
  grains.present:
    - value:
        roles:
          - database
```

Apply to your database server:

```bash
sudo salt 'db-server-*' state.apply grains
sudo salt 'db-server-*' grains.get roles
```

## Step 2: Configure Pillar Data

Pillars store sensitive data like passwords and configuration. Create `/srv/pillar/common.sls`:

```yaml
# PostgreSQL configuration
postgresql:
  # Database passwords (use strong passwords in production!)
  root_password: "YOUR_SECURE_POSTGRES_PASSWORD"
  citizix_password: "YOUR_SECURE_CITIZIX_PASSWORD"

  # IPs allowed to connect to PostgreSQL (pg_hba.conf)
  allowed_ips:
    - 10.0.0.5/32 # Application server 1
    - 10.0.0.6/32 # Application server 2
    - 192.168.1.100/32 # Your admin IP
    - 10.0.0.0/8 # Private network range

  # IPs allowed through firewall to PostgreSQL port 5432
  firewall_allowed_ips:
    - 10.0.0.5/32
    - 10.0.0.6/32
    - 192.168.1.100/32

# PgBouncer configuration
pgbouncer:
  listen_addr: "*"
  listen_port: 6432
  auth_type: "scram-sha-256"
  pool_mode: "transaction"

  # Connection pool settings
  max_db_connections: 50
  max_client_conn: 200
  default_pool_size: 25
  min_pool_size: 5

  # Timeout settings
  server_idle_timeout: 600
  server_lifetime: 3600

  # Admin users
  admin_users: "postgres"

  # IPs allowed through firewall to PgBouncer port 6432
  firewall_allowed_ips:
    - 10.0.0.5/32
    - 10.0.0.6/32
    - 192.168.1.100/32
```

Create `/srv/pillar/top.sls`:

```yaml
base:
  "*":
    - common
```

## Step 3: Create PostgreSQL Salt State

Create `/srv/salt/postgresql/init.sls`:

```yaml
# PostgreSQL installation and hardening for AlmaLinux

# Install PostgreSQL 18
postgresql-repo:
  cmd.run:
    - name: dnf install -y https://download.postgresql.org/pub/repos/yum/reporpms/EL-10-x86_64/pgdg-redhat-repo-latest.noarch.rpm
    - unless: test -f /etc/yum.repos.d/pgdg-redhat-all.repo

# Disable built-in PostgreSQL module to use PGDG version
disable-builtin-postgresql:
  cmd.run:
    - name: dnf -qy module disable postgresql
    - onlyif: dnf module list postgresql 2>/dev/null | grep -q "postgresql"
    - unless: dnf module list postgresql 2>/dev/null | grep -q "postgresql.*\[d\]"
    - require:
        - cmd: postgresql-repo

# Install PostgreSQL server and contrib
postgresql-packages:
  pkg.installed:
    - pkgs:
        - postgresql18-server
        - postgresql18-contrib
        - python3-psycopg2
    - require:
        - cmd: postgresql-repo

# Initialize PostgreSQL database
postgresql-initdb:
  cmd.run:
    - name: /usr/pgsql-18/bin/postgresql-18-setup initdb
    - unless: test -f /var/lib/pgsql/18/data/PG_VERSION
    - require:
        - pkg: postgresql-packages

# Configure PostgreSQL to listen on all interfaces
postgresql-config-listen:
  file.replace:
    - name: /var/lib/pgsql/18/data/postgresql.conf
    - pattern: "^#?listen_addresses = .*"
    - repl: "listen_addresses = '*'"
    - backup: ".bak"
    - require:
        - cmd: postgresql-initdb

# Configure max connections
postgresql-config-max-connections:
  file.replace:
    - name: /var/lib/pgsql/18/data/postgresql.conf
    - pattern: "^#?max_connections = .*"
    - repl: "max_connections = 200"
    - backup: ".bak"
    - require:
        - cmd: postgresql-initdb

# Configure shared buffers
postgresql-config-shared-buffers:
  file.replace:
    - name: /var/lib/pgsql/18/data/postgresql.conf
    - pattern: "^#?shared_buffers = .*"
    - repl: "shared_buffers = 256MB"
    - backup: ".bak"
    - require:
        - cmd: postgresql-initdb

# Hardening: Enable logging of connections
postgresql-config-log-connections:
  file.replace:
    - name: /var/lib/pgsql/18/data/postgresql.conf
    - pattern: "^#?log_connections = .*"
    - repl: "log_connections = on"
    - backup: ".bak"
    - require:
        - cmd: postgresql-initdb

# Hardening: Log disconnections
postgresql-config-log-disconnections:
  file.replace:
    - name: /var/lib/pgsql/18/data/postgresql.conf
    - pattern: "^#?log_disconnections = .*"
    - repl: "log_disconnections = on"
    - backup: ".bak"
    - require:
        - cmd: postgresql-initdb

# Hardening: Configure detailed logging
postgresql-config-log-prefix:
  file.replace:
    - name: /var/lib/pgsql/18/data/postgresql.conf
    - pattern: "^#?log_line_prefix = .*"
    - repl: "log_line_prefix = '%t [%p]: [%l-1] user=%u,db=%d,app=%a,client=%h '"
    - backup: ".bak"
    - require:
        - cmd: postgresql-initdb

# Configure pg_hba.conf for allowed IPs
postgresql-hba-config:
  file.managed:
    - name: /var/lib/pgsql/18/data/pg_hba.conf
    - source: salt://postgresql/pg_hba.conf.j2
    - template: jinja
    - mode: "0600"
    - user: postgres
    - group: postgres
    - backup: minion
    - require:
        - cmd: postgresql-initdb

# Enable and start PostgreSQL service
postgresql-service:
  service.running:
    - name: postgresql-18
    - enable: True
    - require:
        - pkg: postgresql-packages
        - cmd: postgresql-initdb
    - watch:
        - file: postgresql-config-listen
        - file: postgresql-config-max-connections
        - file: postgresql-config-shared-buffers
        - file: postgresql-config-log-connections
        - file: postgresql-config-log-disconnections
        - file: postgresql-config-log-prefix
        - file: postgresql-hba-config

# Set postgres user password
set-postgres-password:
  cmd.run:
    - name: |
        sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD '{{ pillar['postgresql']['root_password'] }}';"
    - unless: sudo -u postgres psql -c "SELECT 1" 2>&1 | grep -q "authentication failed"
    - require:
        - service: postgresql-service

# Create citizix user
create-citizix-user:
  cmd.run:
    - name: |
        sudo -u postgres psql -c "CREATE USER citizix WITH LOGIN CREATEDB INHERIT;"
    - unless: sudo -u postgres psql -c "SELECT 1 FROM pg_roles WHERE rolname='citizix'" | grep -q "1 row"
    - require:
        - service: postgresql-service
        - cmd: set-postgres-password

# Set citizix user password
set-citizix-password:
  cmd.run:
    - name: |
        sudo -u postgres psql -c "ALTER USER citizix WITH PASSWORD '{{ pillar['postgresql']['citizix_password'] }}';"
    - unless: PGPASSWORD='{{ pillar['postgresql']['citizix_password'] }}' psql -h localhost -U citizix -d postgres -c "SELECT 1" 2>&1 | grep -q "1 row"
    - require:
        - cmd: create-citizix-user
```

Create `/srv/salt/postgresql/pg_hba.conf.j2`:

```jinja
# PostgreSQL Client Authentication Configuration File
# TYPE  DATABASE        USER            ADDRESS                 METHOD

# "local" is for Unix domain socket connections only
local   all             all                                     peer

# IPv4 local connections:
host    all             all             127.0.0.1/32            scram-sha-256

# IPv6 local connections:
host    all             all             ::1/128                 scram-sha-256

# Replication connections
local   replication     all                                     peer
host    replication     all             127.0.0.1/32            scram-sha-256
host    replication     all             ::1/128                 scram-sha-256

# Allowed remote hosts from pillar data
{% set allowed_ips = pillar.get('postgresql', {}).get('allowed_ips', []) %}
{% for ip in allowed_ips %}
host    all             all             {{ ip }}            scram-sha-256
{% endfor %}
```

## Step 4: Create Firewall Salt State

Create `/srv/salt/firewall/init.sls`:

```yaml
# Firewall configuration using firewalld

firewalld:
  pkg.installed:
    - name: firewalld
    - reload_modules: True

firewalld-service:
  service.running:
    - name: firewalld
    - enable: True
    - require:
      - pkg: firewalld

# Allow SSH (required for management)
allow-ssh:
  firewalld.present:
    - name: public
    - services:
      - ssh
    - require:
      - service: firewalld-service

# Database servers: restrict PostgreSQL port to whitelisted IPs
{% if 'database' in grains.get('roles', []) %}
{% set db_allowed_ips = pillar.get('postgresql', {}).get('firewall_allowed_ips', []) %}

# Remove default postgresql service to avoid conflicts
remove-default-postgresql-service:
  cmd.run:
    - name: firewall-cmd --permanent --remove-service=postgresql
    - onlyif: firewall-cmd --list-services | grep -q postgresql
    - require:
      - service: firewalld-service

# Create firewall rules for each whitelisted IP for PostgreSQL
{% for ip in db_allowed_ips %}
postgresql-5432-{{ ip | replace('.', '-') | replace('/', '-') }}:
  cmd.run:
    - name: firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="{{ ip }}" port port="5432" protocol="tcp" accept'
    - unless: firewall-cmd --list-rich-rules | grep -q "5432.*{{ ip | replace('/', '\/') }}"
    - require:
      - service: firewalld-service
{% endfor %}

# Create firewall rules for PgBouncer (port 6432)
{% set pgbouncer_allowed_ips = pillar.get('pgbouncer', {}).get('firewall_allowed_ips', db_allowed_ips) %}
{% for ip in pgbouncer_allowed_ips %}
pgbouncer-6432-{{ ip | replace('.', '-') | replace('/', '-') }}:
  cmd.run:
    - name: firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="{{ ip }}" port port="6432" protocol="tcp" accept'
    - unless: firewall-cmd --list-rich-rules | grep -q "6432.*{{ ip | replace('/', '\/') }}"
    - require:
      - service: firewalld-service
{% endfor %}

# Reload firewall after adding PostgreSQL and PgBouncer rules
firewall-reload-after-postgresql-rules:
  cmd.run:
    - name: firewall-cmd --reload
    - onchanges:
      - cmd: remove-default-postgresql-service
{% for ip in db_allowed_ips %}
      - cmd: postgresql-5432-{{ ip | replace('.', '-') | replace('/', '-') }}
{% endfor %}
{% for ip in pgbouncer_allowed_ips %}
      - cmd: pgbouncer-6432-{{ ip | replace('.', '-') | replace('/', '-') }}
{% endfor %}
{% endif %}
```

## Step 5: Create PgBouncer Salt State

PgBouncer provides connection pooling, which significantly improves performance for web applications.

Create `/srv/salt/pgbouncer/init.sls`:

```yaml
# Install PgBouncer
pgbouncer-package:
  pkg.installed:
    - name: pgbouncer

# Create pgbouncer user
pgbouncer-user:
  user.present:
    - name: pgbouncer
    - system: True
    - shell: /sbin/nologin
    - home: /var/lib/pgbouncer
    - createhome: False

# Create directories
pgbouncer-config-dir:
  file.directory:
    - name: /etc/pgbouncer
    - user: pgbouncer
    - group: pgbouncer
    - mode: "0750"

pgbouncer-log-dir:
  file.directory:
    - name: /var/log/pgbouncer
    - user: pgbouncer
    - group: pgbouncer
    - mode: "0755"

pgbouncer-run-dir:
  file.directory:
    - name: /var/run/pgbouncer
    - user: pgbouncer
    - group: pgbouncer
    - mode: "0755"

# Generate userlist.txt with password hashes from PostgreSQL
generate-pgbouncer-userlist:
  cmd.run:
    - name: |
        sudo -u postgres psql -tAc "SELECT concat('\"', usename, '\" \"', passwd, '\"') FROM pg_shadow WHERE usename IN ('postgres', 'citizix')" > /etc/pgbouncer/userlist.txt
        chown pgbouncer:pgbouncer /etc/pgbouncer/userlist.txt
        chmod 600 /etc/pgbouncer/userlist.txt
    - require:
        - file: pgbouncer-config-dir
        - user: pgbouncer-user

# Deploy PgBouncer configuration
pgbouncer-config:
  file.managed:
    - name: /etc/pgbouncer/pgbouncer.ini
    - source: salt://pgbouncer/pgbouncer.ini.j2
    - template: jinja
    - user: pgbouncer
    - group: pgbouncer
    - mode: "0640"
    - require:
        - file: pgbouncer-config-dir

# Deploy systemd service file
pgbouncer-service-file:
  file.managed:
    - name: /etc/systemd/system/pgbouncer.service
    - source: salt://pgbouncer/pgbouncer.service
    - mode: "0644"

# Reload systemd
pgbouncer-systemd-reload:
  cmd.run:
    - name: systemctl daemon-reload
    - onchanges:
        - file: pgbouncer-service-file

# Enable and start PgBouncer
pgbouncer-service:
  service.running:
    - name: pgbouncer
    - enable: True
    - require:
        - pkg: pgbouncer-package
        - file: pgbouncer-config
        - file: pgbouncer-service-file
        - cmd: generate-pgbouncer-userlist
    - watch:
        - file: pgbouncer-config
```

Create `/srv/salt/pgbouncer/pgbouncer.ini.j2`:

```jinja
[databases]
* = host=127.0.0.1 port=5432

[pgbouncer]
listen_addr = {{ pillar.get('pgbouncer', {}).get('listen_addr', '*') }}
listen_port = {{ pillar.get('pgbouncer', {}).get('listen_port', 6432) }}
auth_type = {{ pillar.get('pgbouncer', {}).get('auth_type', 'scram-sha-256') }}
auth_file = /etc/pgbouncer/userlist.txt
admin_users = {{ pillar.get('pgbouncer', {}).get('admin_users', 'postgres') }}
stats_users = {{ pillar.get('pgbouncer', {}).get('stats_users', 'postgres') }}

pool_mode = {{ pillar.get('pgbouncer', {}).get('pool_mode', 'transaction') }}
max_client_conn = {{ pillar.get('pgbouncer', {}).get('max_client_conn', 200) }}
default_pool_size = {{ pillar.get('pgbouncer', {}).get('default_pool_size', 25) }}
min_pool_size = {{ pillar.get('pgbouncer', {}).get('min_pool_size', 5) }}
reserve_pool_size = {{ pillar.get('pgbouncer', {}).get('reserve_pool_size', 5) }}
reserve_pool_timeout = {{ pillar.get('pgbouncer', {}).get('reserve_pool_timeout', 5) }}

server_idle_timeout = {{ pillar.get('pgbouncer', {}).get('server_idle_timeout', 600) }}
server_lifetime = {{ pillar.get('pgbouncer', {}).get('server_lifetime', 3600) }}
client_idle_timeout = {{ pillar.get('pgbouncer', {}).get('client_idle_timeout', 0) }}
query_timeout = {{ pillar.get('pgbouncer', {}).get('query_timeout', 0) }}
query_wait_timeout = {{ pillar.get('pgbouncer', {}).get('query_wait_timeout', 120) }}

logfile = /var/log/pgbouncer/pgbouncer.log
pidfile = /var/run/pgbouncer/pgbouncer.pid
unix_socket_dir = /var/run/pgbouncer

# Increase log verbosity for debugging
log_connections = 1
log_disconnections = 1
log_pooler_errors = 1
```

Create `/srv/salt/pgbouncer/pgbouncer.service`:

```ini
[Unit]
Description=PgBouncer Connection Pooler
After=network.target postgresql-18.service

[Service]
Type=forking
User=pgbouncer
Group=pgbouncer
ExecStart=/usr/bin/pgbouncer -d /etc/pgbouncer/pgbouncer.ini
ExecReload=/bin/kill -HUP $MAINPID
PIDFile=/var/run/pgbouncer/pgbouncer.pid
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```

## Step 6: Create Top State

Create `/srv/salt/top.sls`:

```yaml
base:
  "*":
    - firewall

  "roles:database":
    - match: grain
    - postgresql
    - pgbouncer
```

## Step 7: Deploy the Configuration

Now that everything is configured, deploy it to your database server:

```bash
# Refresh pillar data
sudo salt 'db-server-*' saltutil.refresh_pillar

# Refresh file server
sudo salt-run fileserver.update

# Apply grains first
sudo salt 'db-server-*' state.apply grains

# Verify role is set
sudo salt 'db-server-*' grains.get roles

# Apply all states
sudo salt 'db-server-*' state.apply

# Or apply individually for testing
sudo salt 'db-server-*' state.apply firewall
sudo salt 'db-server-*' state.apply postgresql
sudo salt 'db-server-*' state.apply pgbouncer
```

## Step 8: Verify Installation

Check that everything is running:

```bash
# Check PostgreSQL status
sudo salt 'db-server-*' cmd.run 'systemctl status postgresql-18'

# Check PgBouncer status
sudo salt 'db-server-*' cmd.run 'systemctl status pgbouncer'

# Check PostgreSQL is listening
sudo salt 'db-server-*' cmd.run 'ss -tlnp | grep 5432'

# Check PgBouncer is listening
sudo salt 'db-server-*' cmd.run 'ss -tlnp | grep 6432'

# Check firewall rules
sudo salt 'db-server-*' cmd.run 'firewall-cmd --list-rich-rules'

# View PostgreSQL logs
sudo salt 'db-server-*' cmd.run 'tail -20 /var/lib/pgsql/18/data/log/postgresql-*.log'

# View PgBouncer logs
sudo salt 'db-server-*' cmd.run 'tail -20 /var/log/pgbouncer/pgbouncer.log'
```

## Connecting to PostgreSQL

### Direct PostgreSQL Connection (Port 5432)

Use for admin tasks, migrations, and database management:

```bash
# From whitelisted IP
psql -h YOUR_DB_SERVER_IP -p 5432 -U citizix -d postgres

# With password in environment
PGPASSWORD='your_password' psql -h YOUR_DB_SERVER_IP -p 5432 -U citizix -d postgres

# Using connection string
psql "postgresql://citizix:your_password@YOUR_DB_SERVER_IP:5432/postgres"
```

### Via PgBouncer (Port 6432)

Use for application connections:

```bash
# Connect via PgBouncer
psql -h YOUR_DB_SERVER_IP -p 6432 -U citizix -d postgres

# Connection string
psql "postgresql://citizix:your_password@YOUR_DB_SERVER_IP:6432/postgres"
```

### Application Connection Examples

**Python (psycopg2)**:

```python
import psycopg2

# Connect via PgBouncer
conn = psycopg2.connect(
    host="YOUR_DB_SERVER_IP",
    port=6432,
    database="postgres",
    user="citizix",
    password="your_password"
)
```

**Node.js (pg)**:

```javascript
const { Pool } = require("pg");

const pool = new Pool({
  host: "YOUR_DB_SERVER_IP",
  port: 6432,
  database: "postgres",
  user: "citizix",
  password: "your_password",
  max: 20,
});
```

**Go (pgx)**:

```go
import "github.com/jackc/pgx/v5/pgxpool"

connString := "postgresql://citizix:your_password@YOUR_DB_SERVER_IP:6432/postgres"
pool, err := pgxpool.New(context.Background(), connString)
```

## Managing Users and Databases

### Adding a New User

Update `/srv/pillar/common.sls`:

```yaml
postgresql:
  # Add new password
  myapp_password: "new_secure_password"
```

Add to `/srv/salt/postgresql/init.sls`:

```yaml
# Create myapp user
create-myapp-user:
  cmd.run:
    - name: |
        sudo -u postgres psql -c "CREATE USER myapp WITH LOGIN INHERIT;"
    - unless: sudo -u postgres psql -c "SELECT 1 FROM pg_roles WHERE rolname='myapp'" | grep -q "1 row"
    - require:
        - service: postgresql-service

# Set myapp user password
set-myapp-password:
  cmd.run:
    - name: |
        sudo -u postgres psql -c "ALTER USER myapp WITH PASSWORD '{{ pillar['postgresql']['myapp_password'] }}';"
    - require:
        - cmd: create-myapp-user
```

Apply the changes:

```bash
sudo salt 'db-server-*' saltutil.refresh_pillar
sudo salt 'db-server-*' state.apply postgresql
sudo salt 'db-server-*' state.apply pgbouncer
```

### Creating a New Database

Add to `/srv/salt/postgresql/init.sls`:

```yaml
# Create myapp database
create-myapp-db:
  cmd.run:
    - name: |
        sudo -u postgres psql -c "CREATE DATABASE myapp WITH OWNER myapp ENCODING 'UTF8' LC_COLLATE='en_US.UTF-8' LC_CTYPE='en_US.UTF-8';"
    - unless: sudo -u postgres psql -c "SELECT 1 FROM pg_database WHERE datname='myapp'" | grep -q "1 row"
    - require:
        - cmd: create-myapp-user

# Grant privileges
grant-myapp-privileges:
  cmd.run:
    - name: |
        sudo -u postgres psql -d myapp -c "GRANT ALL PRIVILEGES ON DATABASE myapp TO myapp;"
        sudo -u postgres psql -d myapp -c "GRANT ALL PRIVILEGES ON SCHEMA public TO myapp;"
        sudo -u postgres psql -d myapp -c "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO myapp;"
    - require:
        - cmd: create-myapp-db
```

Apply:

```bash
sudo salt 'db-server-*' state.apply postgresql
```

## Adding New IPs to Whitelist

To allow a new IP address to connect:

1. Edit `/srv/pillar/common.sls`:

```yaml
postgresql:
  allowed_ips:
    - 10.0.0.5/32
    - 10.0.0.7/32 # New IP added

  firewall_allowed_ips:
    - 10.0.0.5/32
    - 10.0.0.7/32 # New IP added

pgbouncer:
  firewall_allowed_ips:
    - 10.0.0.5/32
    - 10.0.0.7/32 # New IP added
```

1. Apply the changes:

```bash
# Refresh pillar
sudo salt 'db-server-*' saltutil.refresh_pillar

# Apply firewall and postgresql states
sudo salt 'db-server-*' state.apply firewall
sudo salt 'db-server-*' state.apply postgresql

# Verify new firewall rules
sudo salt 'db-server-*' cmd.run 'firewall-cmd --list-rich-rules | grep "10.0.0.7"'
```

## Monitoring and Maintenance

### Check PgBouncer Pool Status

```bash
# Connect to admin console
sudo -u postgres psql -h localhost -p 6432 -d pgbouncer

# Show pools
SHOW POOLS;

# Show statistics
SHOW STATS;

# Show connections
SHOW CLIENTS;
SHOW SERVERS;
```

### Check PostgreSQL Connections

```bash
# Active connections
sudo -u postgres psql -c "SELECT count(*) FROM pg_stat_activity;"

# Connections per database
sudo -u postgres psql -c "SELECT datname, count(*) FROM pg_stat_activity GROUP BY datname;"

# Connection details
sudo -u postgres psql -c "SELECT usename, application_name, client_addr, state FROM pg_stat_activity;"
```

### View Logs

```bash
# PostgreSQL logs
sudo tail -f /var/lib/pgsql/18/data/log/postgresql-*.log

# PgBouncer logs
sudo tail -f /var/log/pgbouncer/pgbouncer.log

# Failed connection attempts
sudo grep "authentication failed" /var/lib/pgsql/18/data/log/postgresql-*.log
```

## Backup and Restore

### Creating Backups

```bash
# Full database backup
sudo -u postgres pg_dump -Fc myapp > myapp_backup.dump

# All databases
sudo -u postgres pg_dumpall > all_databases_backup.sql

# Specific schema
sudo -u postgres pg_dump -Fc -n public myapp > myapp_public_schema.dump
```

### Restoring Backups

```bash
# Restore full database
sudo -u postgres pg_restore -d myapp myapp_backup.dump

# Restore all databases
sudo -u postgres psql < all_databases_backup.sql

# Drop and recreate
sudo -u postgres dropdb myapp
sudo -u postgres createdb myapp
sudo -u postgres pg_restore -d myapp myapp_backup.dump
```

## Security Best Practices

1. **Use Strong Passwords**: Generate cryptographically secure passwords for all database users
2. **Keep Pillars Secure**: Restrict access to `/srv/pillar` directory
3. **Regular Updates**: Keep PostgreSQL and system packages updated
4. **Audit Logs**: Regularly review PostgreSQL and PgBouncer logs
5. **Limit Connections**: Only whitelist IPs that need access
6. **Use SCRAM-SHA-256**: Modern, secure authentication method
7. **Network Isolation**: Keep database servers in private networks when possible
8. **Backup Encryption**: Encrypt backups at rest and in transit

## Troubleshooting

### Cannot Connect from Remote IP

```bash
# Check firewall rules
sudo firewall-cmd --list-rich-rules | grep 5432

# Check if PostgreSQL is listening
sudo ss -tlnp | grep 5432

# Check pg_hba.conf
sudo cat /var/lib/pgsql/18/data/pg_hba.conf

# Test with telnet
telnet YOUR_DB_SERVER_IP 5432
```

### Authentication Failed

```bash
# Verify user exists
sudo -u postgres psql -c "SELECT usename FROM pg_user WHERE usename='citizix';"

# Reset password
sudo -u postgres psql -c "ALTER USER citizix WITH PASSWORD 'new_password';"

# Test local connection
sudo -u postgres psql -U citizix -d postgres
```

### PgBouncer Not Starting

```bash
# Check logs
sudo journalctl -fu pgbouncer

# Test configuration
sudo -u pgbouncer pgbouncer -t /etc/pgbouncer/pgbouncer.ini

# Verify userlist.txt
sudo cat /etc/pgbouncer/userlist.txt

# Regenerate userlist
sudo salt 'db-server-*' state.apply pgbouncer
```

## Scaling to Multiple Servers

To add more database servers:

1. Install Salt minion on new server
2. Set the server role:

```bash
sudo salt 'new-db-server' state.apply grains
```

1. Apply all states:

```bash
sudo salt 'new-db-server' state.apply
```

That's it! Salt handles the rest.

## Conclusion

You now have a production-ready PostgreSQL 18 setup on AlmaLinux 10, managed with Salt. This configuration provides:

- Automated deployment across multiple servers
- Secure firewall configuration with IP whitelisting
- Connection pooling with PgBouncer for better performance
- User and database management
- Easy scaling to multiple servers
- Infrastructure as code for version control

The beauty of this approach is that you can now deploy identical database servers with a single command, maintain consistency across your infrastructure, and scale effortlessly.

For more Salt-related content and infrastructure automation guides, check out my other articles at [citizix.com](/).
