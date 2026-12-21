---
title: How to install and configure Teleport Ubuntu 24.04
description: "Install and configure Teleport on Ubuntu 24.04: add the apt repository, deploy the open source certificate authority, and set up secure SSH and resource access."
author: Eutychus Towett
type: post
date: 2024-10-12T00:00:00+00:00
lastmod: 2026-07-27T17:13:30+00:00
draft: true
url: /how-to-install-and-configure-teleport-ubuntu-24-04/
categories:
  - Security
  - Linux
tags:
  - teleport
  - ubuntu
  - ssh
---

Learn how to host your own open source Teleport deployment on a standalone Linux server.

Teleport is a certificate authority and access plane for your infrastructure. With Teleport you can:

- Use a single solution to access your SSH servers, Kubernetes clusters, databases, desktops, and web applications.
- Define sophisticated access policies for every component of your infrastructure, with fine-grained audit logs and session recordings.
- Automatically on– and off-board users via integrations with single sign-on providers like GitHub, Okta, and Google Workspace.

## Installing teleport

All installations include `teleport`, `tsh`, `tctl`, and `tbot`.

### Security tips

When running Teleport in production, we recommend that you follow the practices below to avoid security incidents. These practices may differ from the examples used in this guide, which are intended for demo environments:

- Avoid using `sudo` in production environments unless it’s necessary.
- Create new, non-root, users and use test instances for experimenting with Teleport.
- Run Teleport’s services as a non-root user unless required. Only the SSH Service requires root access. Note that you will need root permissions (or the `CAP_NET_BIND_SERVICE` capability) to make Teleport listen on a port numbered < `1024` (e.g. `443`).
- Follow the “Principle of Least Privilege” (PoLP). Don’t give users permissive roles when giving them more restrictive roles will do instead. For example, assign users the built-in `access,editor` roles.
- When joining a Teleport resource service (e.g., the Database Service or Application Service) to a cluster, save the invitation token to a file. Otherwise, the token will be visible when examining the `teleport` command that started the agent, e.g., via the `history` command on a compromised system.

Download Teleport’s PGP public key

```sh
sudo curl https://apt.releases.teleport.dev/gpg \
  -o /usr/share/keyrings/teleport-archive-keyring.asc
```

Source variables about OS version

```sh
source /etc/os-release
```

Add the Teleport APT repository for v10. You’ll need to update this file for each major release of Teleport.

```sh
echo "deb [signed-by=/usr/share/keyrings/teleport-archive-keyring.asc] \
  https://apt.releases.teleport.dev/${ID?} ${VERSION_CODENAME?} stable/v10" \
| sudo tee /etc/apt/sources.list.d/teleport.list > /dev/null
```

Update and install teleport

```sh
sudo apt-get update
sudo apt-get install teleport
```

Start Teleport

```sh
sudo systemctl start teleport
```

Status:

```sh
$ sudo systemctl status teleport
● teleport.service - Teleport SSH Service
     Loaded: loaded (/lib/systemd/system/teleport.service; disabled; vendor preset: enabled)
     Active: active (running) since Sat 2022-10-01 08:46:01 UTC; 28s ago
   Main PID: 20390 (teleport)
      Tasks: 7 (limit: 4392)
     Memory: 40.5M
        CPU: 10.315s
     CGroup: /system.slice/teleport.service
             └─20390 /usr/local/bin/teleport start --pid-file=/run/teleport.pid

Oct 01 08:46:05 unstable-ubuntusrv teleport[20390]: [AUDIT:1]   INFO Creating directory /var/lib/teleport/log/upload/streaming/default. pid:20390.1 service/service.go:2473
Oct 01 08:46:05 unstable-ubuntusrv teleport[20390]: [PROXY:SER] INFO SSH proxy service 10.3.1:v10.3.1-0-g2fa9454 is starting on . pid:20390.1 utils/cli.go:285
Oct 01 08:46:05 unstable-ubuntusrv teleport[20390]: [PROXY]        SSH proxy service 10.3.1:v10.3.1-0-g2fa9454 is starting on .
Oct 01 08:46:05 unstable-ubuntusrv teleport[20390]: [PROXY:SER] INFO SSH proxy service 10.3.1:v10.3.1-0-g2fa9454 is starting on [::]:3080 pid:20390.1 service/service.go:3612
Oct 01 08:46:05 unstable-ubuntusrv teleport[20390]: [PROC:1]    INFO The new service has started successfully. Starting syncing rotation status with period 10m0s. pid:20390.1 service/connect.go:673
Oct 01 08:46:05 unstable-ubuntusrv teleport[20390]: [DB:SERVIC] INFO Starting Database Postgres proxy server on [::]:3080. pid:20390.1 service/service.go:3771
Oct 01 08:46:05 unstable-ubuntusrv teleport[20390]: [DB:SERVIC] INFO Starting Database TLS proxy server on [::]:3080. pid:20390.1 service/service.go:3789
Oct 01 08:46:05 unstable-ubuntusrv teleport[20390]: [PROXY:SER] INFO Starting proxy gRPC server on [::]:3080. pid:20390.1 service/service.go:3823
Oct 01 08:46:05 unstable-ubuntusrv teleport[20390]: [PROXY:SER] INFO Starting TLS ALPN SNI proxy server on [::]:3080. pid:20390.1 service/service.go:3856
Oct 01 08:46:08 unstable-ubuntusrv teleport[20390]: [PROXY:1]   WARN Restart watch on error: empty proxy list. pid:20390.1 resource-kind:proxy services/watcher.go:220
```

## Teleport configure

use the following command to create a configuration file for running teleport:
