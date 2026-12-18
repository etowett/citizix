---
title: How to install and use Podman in Rocky Linux/Alma Linux 8
description: "Podman in Rocky Linux/Alma Linux 8: install the daemonless container engine with dnf, run containers using Docker-compatible commands, and manage via systemd."
author: Eutychus Towett
type: post
date: 2021-11-11T10:11:56+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-and-use-podman-in-rocky-linux-centos-8/
categories:
  - Containers
  - Linux
tags:
  - centos
  - docker
  - podman
  - rocky-linux

---
Podman is a container engine that’s compatible with the OCI Containers specification. It is part of RedHat Linux, but can also be installed on other distributions. As it’s OCI-compliant, Podman can be used as a drop-in replacement for the better-known Docker runtime. Most Docker commands can be directly translated to Podman commands. Podman implements almost all the Docker CLI commands (apart from the ones related to Docker Swarm). 

Podman complements Buildah and Skopeo by offering an experience similar to the Docker command line: allowing users to run standalone (non-orchestrated) containers. And Podman doesn’t require a daemon to run containers and pods, so we can easily say goodbye to big fat daemons. There are no daemons in the background doing stuff, and this means that Podman can be integrated into system services through `systemd`.

In this guide we will learn how to install Podman in Rocky Linux/Alma Linux 8. This post also works for RHEL 8 derivatives such as Oracle Linux.

#### Related posts

  * [How to install and use Podman in Rocky/Alma Linux 9](/how-to-install-and-use-podman-in-rocky-alma-linux-9/ "How to install and use Podman in Rocky/Alma Linux 9")
  * [How to install and use Podman in Debian 11](/how-to-install-and-use-podman-in-debian-11/ "https://citizix.com/how-to-install-and-use-podman-in-debian-11/")
  * [How to install and use Podman in Fedora 34/35](/how-to-install-and-use-podman-in-fedora-34-35/)
  * [How to install and use Podman in OpenSUSE Leap 15.3](/how-to-install-and-use-podman-in-opensuse-leap-15-3/)
  * [How to install and configure docker In Rocky Linux 8](/how-to-install-and-configure-docker-in-centos-8/)
  * [Getting Started With Docker Compose With Examples](/getting-started-with-docker-compose-with-examples/)
  * [Docker as a build agent – Run Jenkins builds on Docker](/how-to-run-jenkins-builds-on-docker/)

## Prerequisites

To follow along, ensure that you have the following:

  * An updated Rocky Linux 8
  * Root access or User with sudo access
  * Access to the internet

## Table of content

  1. Ensuring that the server is up to date
  2. Installing podman
  3. Command line examples
  4. Run a postgres persistent container
  5. Managing containers as system services through systemd and Podman

### 1. Ensuring that the server is up to date

Use this command to ensure that our server packages are updated

```sh
sudo dnf update -y
```

Let us ensure common packages are installed

```sh
sudo dnf install -y vim
```

### 2. Installing Podman

Podman is available in the default AppStream repo for Rocky Linux 8. Install it using this command:

```sh
sudo dnf install -y podman
```

This command will install Podman and also its dependencies: `atomic-registries`, `runC`, `skopeo-containers`, and SELinux policies.

That’s all. Now we can now play with Podman.

### 3. Command line examples

Let us explore running Rocky Linux Container using podman.

On docker we would use this command to run a rocky linux container:

```sh
docker run -it rockylinux/rockylinux:8.4 sh
```

This will fail since there is no `docker` command on my Rocky Linux Server. We can replace docker with podman:

```text
podman run -it rockylinux/rockylinux:8.4 sh
```

Let us run some commands to confirm that it is working as expected:

```sh
$ podman run -it rockylinux/rockylinux:8.4 sh
✔ docker.io/rockylinux/rockylinux:8.4
Trying to pull docker.io/rockylinux/rockylinux:8.4...
Getting image source signatures
Copying blob 1b474f8e669e done
Copying config 333da17614 done
Writing manifest to image destination
Storing signatures
sh-4.4# ps ax
    PID TTY      STAT   TIME COMMAND
      1 pts/0    Ss     0:00 sh
      6 pts/0    R+     0:00 ps ax
sh-4.4# exit
exit
```

To check the container status use `podman ps` command

```sh
$ podman ps -a
CONTAINER ID  IMAGE                                COMMAND     CREATED        STATUS                    PORTS       NAMES
5f81814c698e  docker.io/rockylinux/rockylinux:8.4  sh          3 minutes ago  Exited (0) 3 minutes ago              competent_pasteur
```

To delete the container, use `podman rm`:

```sh
$ podman rm 5f81814c698e
5f81814c698ef09484c66d4427fda5de21c4dca1766a67ee108d256117460d71
```

To list the images:

```sh
$ podman images
REPOSITORY                       TAG         IMAGE ID      CREATED       SIZE
docker.io/rockylinux/rockylinux  8.4         333da17614b6  4 months ago  234 MB
```

We can delete the image using the image `podman image rm` command:

```sh
$ podman image rm rockylinux/rockylinux
Untagged: docker.io/rockylinux/rockylinux:8.4
Deleted: 333da17614b642a228c30edcb2bddfdf17b2d713ae71b7930c44b714ff8b92e7
```

From the above, we can confirm that the podman commandn uses the same syntax as docker

## Run a Postgres persistent container

Next, let us explore how we can run a persistent container. In this example, we are going to run a Postgres 14 container and mount the postgres data to a local volume so it can persist restarts. Since containers are ephimeral, data will be lost if we do not save in a local volume.

Pull 

`docker.io/library/postgres:14.0-alpine` image

```sh
$ podman pull docker.io/library/postgres:14.0-alpine
✔ docker.io/library/postgres:14.0-alpine
Trying to pull docker.io/library/postgres:14.0-alpine...
Getting image source signatures
Copying blob 82e9eb77798b done
Copying blob c6b2245b2f36 done
Copying blob a0d0a0d46f8b done
Copying blob 3da258773353 done
Copying blob ccd761727716 done
Copying blob 5034a66b99e6 done
Copying blob 2c7ee7bc69e8 done
Copying blob 028554d3b6cc done
Copying config 87440f4e7f done
Writing manifest to image destination
Storing signatures
87440f4e7f9e60607dc11a4f0590a1c69b3a1c075211df478e22b0c27fb263e6
```

Confirm images

```sh
$ podman images
REPOSITORY                  TAG          IMAGE ID      CREATED      SIZE
docker.io/library/postgres  14.0-alpine  87440f4e7f9e  2 weeks ago  198 MB
```

Inspect the image with

```sh
$ podman inspect 87440f4e7f9e
```

Let’s set up a folder that will handle Postgres data once we start our container:

```sh
$ mkdir -p ~/apps/postgres/data
```

Run it

```sh
podman run -d \
    -p 5432:5432 \
    -v ~/apps/postgres/data:/var/lib/postgresql/data:Z \
    -e POSTGRES_PASSWORD=Sup3rSecre7 \
    -e POSTGRES_USER=citizix_user \
    -e POSTGRES_DB=citizix_db \
    docker.io/library/postgres:14.0-alpine
```

This is my output

```sh
$ podman run -d \
>     -p 5432:5432 \
>     -v ~/apps/postgres/data:/var/lib/postgresql/data:Z \
>     -e POSTGRES_PASSWORD=Sup3rSecre7 \
>     -e POSTGRES_USER=citizix_user \
>     -e POSTGRES_DB=citizix_db \
>     docker.io/library/postgres:14.0-alpine
9aa1fb68beeeb7c68a9ea5afb4ca91bf07acf3fef92bf21249a6d8a4e43f5dbd
```

Check processes:

```sh
$ podman ps
CONTAINER ID  IMAGE                                   COMMAND     CREATED         STATUS             PORTS                   NAMES
9aa1fb68beee  docker.io/library/postgres:14.0-alpine  postgres    46 seconds ago  Up 47 seconds ago  0.0.0.0:5432->5432/tcp  gracious_jemison
```

Confirm the container logs with this. You can see that it is initializing the db

```sh
$ podman logs 9aa1fb68beee | head
performing post-bootstrap initialization ... sh: locale: not found
2021-11-11 09:05:00.481 UTC [30] WARNING:  no usable system locales were found
The files belonging to this database system will be owned by user "postgres".
This user must also own the server process.

The database cluster will be initialized with locale "en_US.utf8".
The default database encoding has accordingly been set to "UTF8".
The default text search configuration will be set to "english".

Data page checksums are disabled.

fixing permissions on existing directory /var/lib/postgresql/data ... ok
```

Let us connect to the database and do some operations

```sh
$ podman exec -it 9aa1fb68beee /bin/bash
bash-5.1# psql -U citizix_user -d citizix_db;
psql (14.0)
Type "help" for help.

citizix_db=# select version();
                                                   version
--------------------------------------------------------------------------------------------------------------
 PostgreSQL 14.0 on x86_64-pc-linux-musl, compiled by gcc (Alpine 10.3.1_git20210424) 10.3.1 20210424, 64-bit
(1 row)

citizix_db=#
```

Next let us explore killing and removing the container. We can use `podman kill` to stop the container. This will stop the container, but it will still be there. Use `podman ps -a` to list. To complately remove it then `podman rm -f`.

```sh
$ podman kill 9aa1fb68beee
9aa1fb68beee
$ podman ps -a
CONTAINER ID  IMAGE                                   COMMAND     CREATED         STATUS                       PORTS                   NAMES
9aa1fb68beee  docker.io/library/postgres:14.0-alpine  postgres    14 minutes ago  Exited (137) 20 seconds ago  0.0.0.0:5432->5432/tcp  gracious_jemison
$ podman rm -f 9aa1fb68beee
9aa1fb68beeeb7c68a9ea5afb4ca91bf07acf3fef92bf21249a6d8a4e43f5dbd
```

## Managing containers as system services through systemd and Podman

We can manage podman containers through systemd. Let us create a `systemd` resource file for handling the postgres container we just created above.

Create a postgres podman file:

```sh
sudo vim /etc/systemd/system/postgres-podman.service
```

Add this content

```ini
[Unit]
Description=Custom Postgres Podman Container
After=network.target

[Service]
Type=simple
TimeoutStartSec=5m
ExecStartPre=-/usr/bin/podman rm -f postgrespodman

ExecStart=/usr/bin/podman run \
    -p 5432:5432 \
    -v /home/rocky/apps/postgres/data:/var/lib/postgresql/data:Z \
    -e POSTGRES_PASSWORD=Sup3rSecre7 \
    -e POSTGRES_USER=citizix_user \
    -e POSTGRES_DB=citizix_db \
    docker.io/library/postgres:14.0-alpine

ExecReload=-/usr/bin/podman stop postgrespodman
ExecReload=-/usr/bin/podman rm postgrespodman
ExecStop=-/usr/bin/podman stop postgrespodman
Restart=always
RestartSec=30

[Install]
```

Then we can reload the `systemd` catalog and start the service:

```sh
sudo systemctl daemon-reload
sudo systemctl start postgres-podman
```

Confirm the service status

```text
$ sudo systemctl status postgres-podman
● postgres-podman.service - Custom Postgres Podman Container
   Loaded: loaded (/etc/systemd/system/postgres-podman.service; static; vendor preset: disabled)
   Active: active (running) since Thu 2021-11-11 10:07:09 UTC; 21s ago
  Process: 71868 ExecStop=/usr/bin/podman stop postgrespodman (code=exited, status=125)
  Process: 71943 ExecStartPre=/usr/bin/podman rm -f postgrespodman (code=exited, status=1/FAILURE)
 Main PID: 71973 (podman)
    Tasks: 11 (limit: 23167)
   Memory: 27.8M
   CGroup: /system.slice/postgres-podman.service
           ├─71973 /usr/bin/podman run -p 5432:5432 -v /home/rocky/apps/postgres/data:/var/lib/postgresql/data:Z -e POSTGRES_PASSWORD=Sup3rSecre7 -e POSTGRES_USER=citizix_user -e POSTGRE>
           └─72073 /usr/bin/conmon --api-version 1 -c 03e82c0f88fe4d69630b308f59f2e62bb23b19021a0de5ab0b267950c9367103 -u 03e82c0f88fe4d69630b308f59f2e62bb23b19021a0de5ab0b267950c9367103>

Nov 11 10:07:09 ip-10-2-40-72.us-west-2.compute.internal systemd[1]: Starting Custom Postgres Podman Container...
Nov 11 10:07:09 ip-10-2-40-72.us-west-2.compute.internal podman[71943]: Error: no container with name or ID "postgrespodman" found: no such container
Nov 11 10:07:09 ip-10-2-40-72.us-west-2.compute.internal systemd[1]: Started Custom Postgres Podman Container.
Nov 11 10:07:10 ip-10-2-40-72.us-west-2.compute.internal podman[71973]: PostgreSQL Database directory appears to contain a database; Skipping initialization
Nov 11 10:07:10 ip-10-2-40-72.us-west-2.compute.internal podman[71973]: 2021-11-11 10:07:10.428 UTC [1] LOG:  starting PostgreSQL 14.0 on x86_64-pc-linux-musl, compiled by gcc (Alpine 10>
Nov 11 10:07:10 ip-10-2-40-72.us-west-2.compute.internal podman[71973]: 2021-11-11 10:07:10.429 UTC [1] LOG:  listening on IPv4 address "0.0.0.0", port 5432
Nov 11 10:07:10 ip-10-2-40-72.us-west-2.compute.internal podman[71973]: 2021-11-11 10:07:10.429 UTC [1] LOG:  listening on IPv6 address "::", port 5432
Nov 11 10:07:10 ip-10-2-40-72.us-west-2.compute.internal podman[71973]: 2021-11-11 10:07:10.432 UTC [1] LOG:  listening on Unix socket "/var/run/postgresql/.s.PGSQL.5432"
Nov 11 10:07:10 ip-10-2-40-72.us-west-2.compute.internal podman[71973]: 2021-11-11 10:07:10.437 UTC [20] LOG:  database system was shut down at 2021-11-11 10:07:09 UTC
Nov 11 10:07:10 ip-10-2-40-72.us-west-2.compute.internal podman[71973]: 2021-11-11 10:07:10.440 UTC [1] LOG:  database system is ready to accept connections
```

We just set up a custom system service based on a container managed through Podman!

## Conclusion

We managed to explore how to install Podman in our Rocky Linux 8 server in this guide.
