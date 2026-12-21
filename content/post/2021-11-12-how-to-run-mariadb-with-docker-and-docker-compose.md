---
title: "How to Run MariaDB 12 with Docker and Docker Compose"
description: "Run MariaDB 12.3 LTS with Docker Compose: pinned image, MARIADB_* env vars, built-in healthcheck, init scripts, mariadb-dump backup and restore, and upgrades."
keywords:
  [
    "mariadb docker",
    "mariadb docker compose",
    "run mariadb in docker",
    "mariadb container",
    "docker mariadb volume",
    "mariadb 3306",
  ]
author: Eutychus Towett
type: post
date: 2021-11-12T06:12:31+00:00
lastmod: 2026-12-21T15:45:44+00:00
url: /how-to-run-mariadb-with-docker-and-docker-compose/
categories:
  - Containers
  - Database
tags:
  - docker
  - docker-compose
  - mariadb
  - database
  - mysql
---
**MariaDB** is a popular open source, MySQL-compatible relational database. Running **MariaDB with Docker Compose** lets you use it locally, in CI or on a small server without installing it on the host, run several versions side by side, and keep the data in a volume that survives container restarts. In this guide you will run the official `mariadb:12.3.4` image (the current **LTS** release) with a pinned tag, credentials in an `.env` file, a named volume, the image's built-in healthcheck, init scripts and tuned settings. You will then back the database up with `mariadb-dump`, restore it into a fresh volume, and upgrade from an older major version.

Everything below was tested on Docker Engine 29 with MariaDB 12.3.4.

**Here is the Compose file this guide builds.** Save it as `compose.yaml`, create the `.env` file from [Step 2](#step-2-store-the-credentials-in-an-env-file), and run `docker compose up -d --wait`:

```yaml
services:
  mariadb:
    image: mariadb:12.3.4
    container_name: mariadb
    restart: unless-stopped
    env_file: .env
    ports:
      - "127.0.0.1:3306:3306"
    volumes:
      - mariadb_data:/var/lib/mysql
      - ./initdb:/docker-entrypoint-initdb.d:ro
    command:
      - --innodb-buffer-pool-size=256M
      - --max-connections=200
      - --character-set-server=utf8mb4
      - --collation-server=utf8mb4_uca1400_ai_ci
    healthcheck:
      test: ["CMD", "healthcheck.sh", "--connect", "--innodb_initialized"]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 30s

volumes:
  mariadb_data:
```

**Related database-in-Docker guides:**

- [How to Run PostgreSQL 18 with Docker and Docker Compose](/how-to-run-postgresql-with-docker-and-docker-compose/)
- [How to run MySQL 8 with Docker and Docker Compose](/how-to-run-mysql-8-with-docker-and-docker-compose/)
- [How to Run Redis 8 with Docker and Docker Compose](/how-to-run-redis-with-docker-and-docker-compose/)
- [How to Run RabbitMQ 4 with Docker and Docker Compose](/how-to-run-rabbitmq-4-with-docker-and-docker-compose/)
- [How to run MS SQL Server 2019 with Docker and Docker Compose](/how-to-run-mssql-server-2019-with-docker-and-docker-compose/)
- [How to Set Up MariaDB in Kubernetes using Helm and Kustomize](/how-to-set-up-mariadb-in-kubernetes-using-helm-and-kustomize/)

## Which MariaDB image tag to use

MariaDB now ships a **long-term support (LTS)** release once a year, with short-lived **rolling** releases in between. At the time of writing:

| Release | Type | Supported until |
|---|---|---|
| 12.3 | LTS (current) | June 2029 |
| 11.8 | LTS | June 2028 |
| 11.4 | LTS | May 2029 |
| 10.11 | LTS | February 2028 |
| 13.x | Rolling | Until the next release |

Use the latest LTS for anything you want to keep. The `latest` tag follows the rolling releases (13.x at the time of writing), and the floating `lts` tag moves to the next LTS when one comes out, so both can change major version under you on the next `docker compose pull`. Pin the full version (`12.3.4`) and bump it on purpose. Check the [mariadb tags on Docker Hub](https://hub.docker.com/_/mariadb/tags) and the [MariaDB release list](https://mariadb.org/mariadb/all-releases/) for newer versions.

## What changed in recent MariaDB images

If you copy an older Compose file written for MariaDB 10.x, three things are different:

- **The `mysql` client is gone from the image.** Use `mariadb`, `mariadb-dump` and `mariadb-admin`. Running `mysql` inside the container fails with `executable file not found`.
- **Use the `MARIADB_*` variables.** The old `MYSQL_ROOT_PASSWORD`, `MYSQL_USER`, `MYSQL_PASSWORD` and `MYSQL_DATABASE` still work as aliases, but the image documents the `MARIADB_*` names, and new options such as `MARIADB_AUTO_UPGRADE` have no `MYSQL_*` form.
- **There is a built-in healthcheck script.** `healthcheck.sh` ships in the image, so you do not need to put a password in a `mysqladmin ping` healthcheck.

## Prerequisites

To follow along, ensure you have the following:

1. Docker Engine with the Compose plugin (`docker compose`). On Ubuntu see [How to Install and Use Docker Engine on Ubuntu 26.04 LTS](/how-to-install-and-use-docker-on-ubuntu-26-04/).
2. Port `3306` free on the host, or pick another host port below.
3. Basic knowledge of the command line.

```bash
docker version --format '{{.Server.Version}}'
docker compose version
```

This guide uses the `docker compose` (v2) plugin. The old `docker-compose` v1 binary is no longer maintained.

## Quick start with docker run

For a throwaway database, one command is enough:

```bash
docker run -d \
  --name mariadb-test \
  -p 127.0.0.1:3306:3306 \
  -v mariadb-test-data:/var/lib/mysql \
  -e MARIADB_ROOT_PASSWORD=change-me-root-password \
  -e MARIADB_DATABASE=citizix_db \
  -e MARIADB_USER=citizix_user \
  -e MARIADB_PASSWORD=change-me-user-password \
  mariadb:12.3.4
```

In the above command:

- `-d` runs the container in the background and prints its ID.
- `-p 127.0.0.1:3306:3306` maps container port `3306` to the same port on the host, on the loopback address only, so the service is reachable at `localhost:3306` but not from other machines.
- `-v` mounts the named volume `mariadb-test-data` at `/var/lib/mysql`, where MariaDB keeps its data. Without a volume, the data is lost when the container is removed.
- `-e` sets environment variables. The image uses them on the first start to set the root password and create a database and a user with full rights on it.

Connect with the `mariadb` client inside the container:

```bash
docker exec -it mariadb-test mariadb -u citizix_user -p citizix_db
```

Remove it when you are done with `docker rm -f mariadb-test && docker volume rm mariadb-test-data`. For anything you want to keep, use Compose.

## Step 1: Create the project directory

```bash
mkdir -p ~/mariadb/initdb && cd ~/mariadb
```

## Step 2: Store the credentials in an .env file

Create `.env`:

```bash
MARIADB_ROOT_PASSWORD=change-me-to-a-long-random-root-password
MARIADB_DATABASE=citizix_db
MARIADB_USER=citizix_user
MARIADB_PASSWORD=change-me-to-a-long-random-password
```

Lock it down and keep it out of Git:

```bash
chmod 600 .env
echo ".env" >> .gitignore
```

- `MARIADB_ROOT_PASSWORD`: the password for `root`. One of this, `MARIADB_ALLOW_EMPTY_ROOT_PASSWORD` or `MARIADB_RANDOM_ROOT_PASSWORD` is required, or the container exits.
- `MARIADB_DATABASE`: a database created on the first start.
- `MARIADB_USER` and `MARIADB_PASSWORD`: a user created on the first start, with all privileges on `MARIADB_DATABASE`.

Each variable also has a `_FILE` form (for example `MARIADB_ROOT_PASSWORD_FILE=/run/secrets/mariadb_root_password`) that reads the value from a file, which is how you use Docker or Compose **secrets** instead of environment variables.

These variables are only applied when the data directory is **empty**, on the first start. Changing them later does nothing. Change passwords with SQL instead ([Step 6](#step-6-manage-users-and-databases)).

## Step 3: Add an init script (optional)

Any `*.sql`, `*.sql.gz`, `*.sql.xz`, `*.sql.zst` or `*.sh` file in `/docker-entrypoint-initdb.d` runs once, in alphabetical order, when the database is first created. SQL files run against `MARIADB_DATABASE`. Create `initdb/01-app.sql`:

```sql
CREATE TABLE IF NOT EXISTS notes (
  id    INT AUTO_INCREMENT PRIMARY KEY,
  body  VARCHAR(255) NOT NULL,
  added TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO notes (body) VALUES ('hello from docker-entrypoint-initdb.d');
```

Like the `.env` values, init scripts do not run again on an existing volume. This is also the easiest way to seed a database from a dump: drop a `.sql.gz` file in `initdb/`.

## Step 4: Create the Compose file

Create `compose.yaml` with the file from the top of this guide. Key points:

- **Pinned tag** (`12.3.4`): minor updates within 12.3 (12.3.4 to 12.3.5) are safe to apply by bumping the tag. A **major** version change needs the upgrade in [Step 9](#step-9-upgrade-from-an-older-mariadb-version).
- **`mariadb_data:/var/lib/mysql`**: a named volume, managed by Docker, so you do not have to fix host directory ownership. You can still use a bind mount such as `./data:/var/lib/mysql` if you want the files in the project directory.
- **`127.0.0.1:3306:3306`**: the database is reachable from the host only. Other containers in the same project connect to `mariadb:3306` over the Compose network without any port mapping. Only bind to all interfaces if a firewall restricts who can reach it.
- **`command`**: options passed to `mariadbd`, so you do not need to maintain a full `my.cnf`. Start with `innodb-buffer-pool-size` at about half to three quarters of the memory you give the container. For many settings, mount a file into `/etc/mysql/conf.d/` instead.
- **Healthcheck**: `healthcheck.sh --connect --innodb_initialized` passes once the server accepts connections and InnoDB has finished starting. It logs in with a `healthcheck` user that the entrypoint creates on the first start, so no password appears in the Compose file. Application services can wait with `depends_on: { mariadb: { condition: service_healthy } }`.

The top-level `version:` key is obsolete in Compose v2 and is left out.

## Step 5: Start MariaDB

```bash
docker compose up -d --wait
docker compose ps --format 'table {{.Service}}\t{{.Image}}\t{{.Status}}'
```

```text
SERVICE   IMAGE            STATUS
mariadb   mariadb:12.3.4   Up 11 seconds (healthy)
```

Check the version, the settings and the init script:

```bash
docker exec mariadb mariadb -u citizix_user -p citizix_db -e \
  "select version(); select @@innodb_buffer_pool_size/1024/1024 as buffer_mb, @@collation_server; select body from notes;"
```

```text
version()
12.3.4-MariaDB-ubu2404
buffer_mb	@@collation_server
256.00000000	utf8mb4_uca1400_ai_ci
body
hello from docker-entrypoint-initdb.d
```

Open an interactive shell with:

```bash
docker exec -it mariadb mariadb -u citizix_user -p citizix_db
```

Or connect from the host with any MySQL-compatible client on `127.0.0.1:3306`:

```text
mysql://citizix_user:<password>@127.0.0.1:3306/citizix_db
```

## Step 6: Manage users and databases

Give each application its own user and database instead of using `root`. The root password is already in the container's environment, so read it from there instead of typing it on the command line:

```bash
docker exec mariadb sh -c 'exec mariadb -uroot -p"$MARIADB_ROOT_PASSWORD"' <<'SQL'
CREATE DATABASE app_db;
CREATE USER 'app_user'@'%' IDENTIFIED BY 'another-long-random-password';
GRANT ALL PRIVILEGES ON app_db.* TO 'app_user'@'%';
SQL
```

The `'%'` host lets the user connect from other containers and through the published port. Change a password with:

```sql
ALTER USER 'citizix_user'@'%' IDENTIFIED BY 'new-long-random-password';
```

Then update `.env` so it matches. For more on users and grants, see [How to Install and Secure MariaDB 11 on Rocky Linux 9 Using Ansible](/how-to-install-and-secure-mariadb-11-on-rocky-linux-9-using-ansible/).

## Step 7: Check persistence

Recreate the container and confirm the data survived:

```bash
docker compose down
docker compose up -d --wait
docker exec mariadb mariadb -u citizix_user -p citizix_db -Nse "select count(*) from notes"
```

```text
1
```

`docker compose down` keeps the volume. `docker compose down -v` **deletes it, with all your data**.

## Step 8: Back up and restore with mariadb-dump

`mariadb-dump` (formerly `mysqldump`) writes a logical SQL backup. `--single-transaction` gives a consistent snapshot of InnoDB tables without locking them, and `--databases` adds the `CREATE DATABASE` and `USE` statements so the dump restores into the right place. Dump from the running container to a compressed file on the host:

```bash
docker exec mariadb sh -c 'exec mariadb-dump -uroot -p"$MARIADB_ROOT_PASSWORD" \
  --single-transaction --routines --triggers --events --databases citizix_db' \
  | gzip > citizix_db-$(date +%F).sql.gz
```

Use `--all-databases` instead of `--databases citizix_db` to include every database, and the users and grants in the `mysql` system database.

To restore, pipe the dump into the `mariadb` client. Here it goes into a **fresh** container and volume (for example a second Compose project with the same `.env`, or the same project after `docker compose down -v`):

```bash
gunzip -c citizix_db-2026-12-21.sql.gz \
  | docker exec -i mariadb sh -c 'exec mariadb -uroot -p"$MARIADB_ROOT_PASSWORD"'
```

Note the `-i` on the restore: without it the dump is not passed to the container's stdin. In testing, a row added after the init script was back after restoring into an empty volume:

```text
id	body
1	hello from docker-entrypoint-initdb.d
2	row added before backup
```

Schedule the dump with cron and copy it off the host. For large databases where a logical dump is too slow, use [mariadb-backup](https://mariadb.com/docs/server/server-usage/backup-and-restore/mariadb-backup/mariadb-backup-overview), which copies the data files while the server runs. For more dump options, see [How to Backup and Restore Databases in MySQL or MariaDB](/how-to-backup-and-restore-databases-in-mysql-or-mariadb/).

## Step 9: Upgrade from an older MariaDB version

Unlike PostgreSQL, MariaDB can open a data directory written by an older version. After a major upgrade you still have to run `mariadb-upgrade` to update the system tables. The image does it for you if you set `MARIADB_AUTO_UPGRADE`:

1. Take a backup first (Step 8).
2. Change the image tag, for example from `mariadb:11.8.10` to `mariadb:12.3.4`, and add the variable:

   ```yaml
       env_file: .env
       environment:
         MARIADB_AUTO_UPGRADE: "1"
   ```

3. Recreate the container:

   ```bash
   docker compose up -d --wait
   docker compose logs mariadb | grep -E 'Backing up|mariadb-upgrade'
   ```

   ```text
   [Note] [Entrypoint]: Backing up system database to system_mysql_backup_11.8.10-MariaDB.sql.zst
   [Note] [Entrypoint]: Backing up complete
   [Note] [Entrypoint]: Starting mariadb-upgrade
   [Note] [Entrypoint]: Finished mariadb-upgrade
   ```

The entrypoint saves a copy of the `mysql` system database in the volume before it upgrades. Downgrading the data directory is not supported, so keep the backup from the first step until you are sure the new version works. The steps above were tested from 11.8 to 12.3. For a bigger jump, such as from 10.x, read the MariaDB upgrade notes for each release in between, or dump and restore into a new volume.

## Troubleshooting

- **`exec: "mysql": executable file not found in $PATH`**: the image no longer ships `mysql` or `mysqldump`. Use `mariadb` and `mariadb-dump`.
- **New passwords in `.env` are ignored, or `Access denied for user 'root'@'localhost'`**: the `MARIADB_*` variables only apply to an empty data directory. If the volume was created with other values, use the old password, change it with `ALTER USER`, or remove the volume to start over.
- **The container stays `health: starting` or turns `unhealthy`**: the first start (or a large init script, or an auto-upgrade) can take longer than the healthcheck allows on a slow host. Watch `docker compose logs -f mariadb`, and raise `start_period`.
- **`ERROR at line 1: Unknown command '\-'` when restoring**: recent `mariadb-dump` versions write a `/*M!999999\- enable the sandbox mode */` first line that older `mysql` clients do not understand. Restore with the `mariadb` client, or remove the first line.
- **`Bind for 127.0.0.1:3306 failed: port is already allocated`**: another MySQL or MariaDB is using the port. Change the host side, for example `"127.0.0.1:3307:3306"`.

## Useful commands

```bash
docker compose logs -f mariadb                                       # follow the server log
docker exec mariadb healthcheck.sh --connect --innodb_initialized && echo ok
docker exec -it mariadb mariadb -u citizix_user -p citizix_db        # SQL shell
docker exec mariadb sh -c 'exec mariadb-admin -uroot -p"$MARIADB_ROOT_PASSWORD" status'
docker compose pull && docker compose up -d --wait                   # apply a minor update after bumping the tag
```

## Frequently Asked Questions (FAQ)

### What is MariaDB?

**MariaDB** is an open source, community-developed relational database that started as a fork of MySQL. It uses the same client protocol and works with MySQL clients and drivers. The official [MariaDB Docker image](https://hub.docker.com/_/mariadb) is maintained on Docker Hub.

### Which MariaDB Docker tag should I use?

Pin the current LTS release with a full version, such as `mariadb:12.3.4`. Avoid `latest` for data you want to keep: it follows the rolling releases and can move to a new major version on the next pull.

### What port does MariaDB use in Docker?

**MariaDB** listens on **TCP port 3306** inside the container. Map it to the host with `-p 127.0.0.1:3306:3306` (or in Compose: `ports: - "127.0.0.1:3306:3306"`) to connect from the host. Other containers on the same Compose network use `mariadb:3306` and need no port mapping.

### How do I persist MariaDB data in Docker?

Mount a named volume or a host directory at `/var/lib/mysql` inside the container: `-v mariadb_data:/var/lib/mysql` with `docker run`, or `volumes: - mariadb_data:/var/lib/mysql` in Compose. Without a volume, data is lost when the container is removed.

### Can I use the same volume for docker run and Docker Compose?

Yes. Use the same volume name or host path in both, for example a bind mount `~/apps/mariadb/data:/var/lib/mysql`. Note that Compose prefixes named volumes with the project name (`mariadb_mariadb_data`), so to reuse a volume created by `docker run`, declare it with `external: true` and its exact name. Only let one container use the volume at a time.

## Conclusion

You now have **MariaDB 12.3 LTS** running with **Docker Compose**: a pinned image, credentials outside the Compose file, a named volume, init scripts, tuned settings, the built-in healthcheck, and tested `mariadb-dump` backup, restore and upgrade steps. For other databases in Docker, see [PostgreSQL 18](/how-to-run-postgresql-with-docker-and-docker-compose/), [MySQL 8](/how-to-run-mysql-8-with-docker-and-docker-compose/) or [Redis 8](/how-to-run-redis-with-docker-and-docker-compose/).
