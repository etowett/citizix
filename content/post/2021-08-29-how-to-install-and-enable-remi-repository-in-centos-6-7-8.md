---
title: "How to Enable the Remi Repo on RHEL, Rocky, Alma and CentOS"
description: "Remi is Remi Collet's repo of current PHP for RHEL, Rocky and AlmaLinux. On EL 9 or 10: enable EPEL, install remi-release, then dnf module enable php:remi-8.5."
keywords: ["remi repository", "remi", "php", "dnf", "rhel", "centos", "rocky-linux"]
author: Eutychus Towett
type: post
date: 2021-08-29T11:47:46+00:00
lastmod: 2026-12-21T15:41:45+00:00
url: /how-to-install-and-enable-remi-repository-in-centos-6-7-8/
categories:
  - Linux
tags:
  - alma-linux
  - centos
  - linux
  - php
  - rhel
  - rocky-linux
---

**Remi** (the Remi repository, or "remi repo") is a free third-party RPM repository maintained by Remi Collet, a Fedora and RHEL PHP packager. It ships current PHP versions and PHP extensions for RHEL-family distros (RHEL, Rocky Linux, AlmaLinux, CentOS Stream) and Fedora, far newer than the PHP your distribution ships. To add it on Enterprise Linux 9 or 10, enable EPEL, install the `remi-release` package, then select a PHP stream.

**Quick answer** (Rocky Linux, AlmaLinux or CentOS Stream 9 and 10):

```sh
sudo dnf install epel-release
sudo crb enable
sudo dnf install https://rpms.remirepo.net/enterprise/remi-release-$(rpm -E %rhel).rpm
sudo dnf module reset php
sudo dnf module enable php:remi-8.5
sudo dnf install php php-cli
```

`$(rpm -E %rhel)` expands to your major release, so this installs `remi-release-9.rpm` on EL 9 and `remi-release-10.rpm` on EL 10 (EL 8 works the same way). Swap `remi-8.5` for `remi-8.4` or `remi-8.6` to get a different PHP. EL 10 still uses `dnf module` streams for Remi's PHP: it prints a "modularity is deprecated" warning, but the commands work. On RHEL itself `epel-release` is not in the default repositories; see [How to Enable EPEL on Rocky, AlmaLinux and RHEL 8, 9 and 10](/how-to-install-and-enable-epel-repo-on-rocky-alma-linux-9/). The sections below explain each step, plus the [Software Collection](#installing-php-as-a-software-collection) alternative for running two PHP versions side by side.

> **Still on CentOS Linux 6, 7 or 8?** Those releases are end of life and Remi no longer updates their repositories. See the [migration path](#you-are-on-eol-centos-the-migration-path) at the end of this guide.

## Prerequisites

To follow along this guide, ensure you have the following:

- An Enterprise Linux server (RHEL, CentOS Stream, Alma Linux or Rocky Linux 8/9/10) with root access or a user who can execute sudo commands
- Internet access
- Many packages in the Remi repository depend on EPEL, so enable it first. See [How to Enable EPEL on Rocky, AlmaLinux and RHEL 8, 9 and 10](/how-to-install-and-enable-epel-repo-on-rocky-alma-linux-9/), or install it directly:

```sh
sudo dnf install epel-release
```

- Some Remi packages also need the CodeReady Builder (CRB) repository, which provides build-time dependencies. The `crb` helper ships with `epel-release`:

```sh
sudo crb enable
```

## Enabling the remi repo

To enable the remi repo, install the `rpm` provided by remi at this url `https://rpms.remirepo.net/enterprise/remi-release-<version>.rpm`, version being the Enterprise Linux release version.

Example:

For RHEL 8/Alma Linux 8/Rocky Linux 8:

```sh
sudo dnf install https://rpms.remirepo.net/enterprise/remi-release-8.rpm
```

For RHEL 9/CentOS Stream 9/Alma Linux 9/Rocky Linux 9:

```sh
sudo dnf install https://rpms.remirepo.net/enterprise/remi-release-9.rpm
```

For RHEL 10/CentOS Stream 10/Alma Linux 10/Rocky Linux 10:

```sh
sudo dnf install https://rpms.remirepo.net/enterprise/remi-release-10.rpm
```

Use `dnf install <url>` rather than `rpm -ivh <url>` — `dnf` resolves dependencies and imports the GPG key for you, which bare `rpm` does not.

### Legacy releases (EL 5, 6 and 7)

These are kept for readers maintaining old systems. **They are no longer supported and you should not build anything new on them** — if this is your server, take the [migration path](#you-are-on-eol-centos-the-migration-path) below.

The EL 5 and EL 6 release packages have been removed from the main repository — the URLs below now return `404` — and only exist under [rpms.remirepo.net/archives/](https://rpms.remirepo.net/archives/):

```sh
# Both of these now 404 — kept only to show what the old guides told you to run
sudo rpm -ivh https://rpms.remirepo.net/enterprise/remi-release-5.rpm
sudo rpm -ivh https://rpms.remirepo.net/enterprise/remi-release-6.rpm
```

The EL 7 release package still downloads, but the repository behind it was closed in February 2026 and receives no further updates:

```sh
sudo yum install https://rpms.remirepo.net/enterprise/remi-release-7.rpm
```

Once the installation is done, confirm that the repo is enabled with this command:

```sh
$ sudo dnf repolist

repo id                       repo name
appstream                     Rocky Linux 9 - AppStream
baseos                        Rocky Linux 9 - BaseOS
cloud-kernel                  Rocky Linux 9 - Cloud Kernel
epel                          Extra Packages for Enterprise Linux 9 - x86_64
epel-cisco-openh264           Extra Packages for Enterprise Linux 9 openh264 (From Cisco) - x86_64
extras                        Rocky Linux 9 - Extras
google-cloud-sdk              Google Cloud SDK
google-compute-engine         Google Compute Engine
remi-modular                  Remi's Modular repository for Enterprise Linux 9 - x86_64
remi-safe                     Safe Remi's RPM repository for Enterprise Linux 9 - x86_64
```

If you see remi in the list then it means its been installed.

## Installing packages from Remi repository

To use packages from the remi repository, you need to enable them. Lets list modules providing php using this command:

```sh
$ sudo dnf module list php

Rocky Linux 9 - AppStream
Name            Stream              Profiles                              Summary
php             8.1                 common [d], devel, minimal            PHP scripting language
php             8.2                 common [d], devel, minimal            PHP scripting language
php             8.3                 common [d], devel, minimal            PHP scripting language
php             8.4                 common, devel, minimal                PHP scripting language

Remi's Modular repository for Enterprise Linux 9 - x86_64
Name            Stream              Profiles                              Summary
php             remi-7.4            common [d], devel, minimal            PHP scripting language
php             remi-8.0            common [d], devel, minimal            PHP scripting language
php             remi-8.1            common [d], devel, minimal            PHP scripting language
php             remi-8.2            common [d], devel, minimal            PHP scripting language
php             remi-8.3            common [d], devel, minimal            PHP scripting language
php             remi-8.4            common [d], devel, minimal            PHP scripting language
php             remi-8.5            common [d], devel, minimal            PHP scripting language
php             remi-8.6            common [d], devel, minimal            PHP scripting language

Hint: [d]efault, [e]nabled, [x]disabled, [i]nstalled
```

The streams you actually want today are **`remi-8.5`** (active support until December 2027) or **`remi-8.6`** (released November 2026, active support until December 2028). `remi-8.4` leaves active support at the end of 2026 and gets security fixes only until December 2028. PHP 8.2 reaches end of life on 31 December 2026, and everything at 8.1 and below is already end of life with no security fixes, so do not stand up a new server on `remi-7.4` or `remi-8.0` just because an old tutorial says so.

If you want to install PHP 8.5 for instance, reset the module first so the distro's default stream doesn't conflict, then enable the Remi stream:

```sh
sudo dnf module reset php
sudo dnf module enable php:remi-8.5
```

On EL 8, 9 and 10, which all ship dnf 4, you can collapse both steps into one:

```sh
sudo dnf module switch-to php:remi-8.5/common
```

You can then install it with the dnf install command:

```sh
sudo dnf install php php-cli
```

To search all packages, use this command:

```sh
sudo dnf search php
```

> On EL 10, `dnf module` prints `WARNING: modularity is deprecated, and functionality will be removed in a future release of DNF5.` Red Hat ships no modular content of its own in RHEL 10, so `dnf module list php` shows only Remi's streams and `dnf module reset php` reports "Nothing to do". EL 10 still uses dnf 4, and Remi still publishes a modular repository for it, so the module streams above work there today (tested on Rocky Linux 10.3 and AlmaLinux 10.3). For anything long-lived, also consider the Software Collection below, and check the [Remi configuration wizard](https://rpms.remirepo.net/wizard/) for the current recommendation for your release.

## Installing PHP as a Software Collection

Module streams replace the system PHP, so you only get one version at a time. If you need a specific PHP version *alongside* the one your distro ships — handy when you are migrating an app one version at a time — install it as a Software Collection instead. The packages are versioned (`php84-*`, `php85-*`) and live under `/opt/remi`:

```sh
sudo dnf install php85
```

Run it without touching the system `php`:

```sh
scl enable php85 'php -v'
```

Or call the binary directly, which is what you would point a web server or systemd unit at:

```sh
/opt/remi/php85/root/usr/bin/php -v
```

## You are on EOL CentOS: the migration path

CentOS Linux is end of life — CentOS 8 on 31 December 2021 and CentOS 7 on 30 June 2024 — and Remi has followed suit. In February 2026 the repositories for **Enterprise Linux 7 and older were closed**, and those for EL 6 and older were moved to the [Remi archives](https://rpms.remirepo.net/archives/). No new packages, no security updates.

If your server is CentOS 6, 7 or 8, no repository configuration will get you security updates again — the distro itself is dead, and a newer PHP only treats the symptom. Move to a supported Enterprise Linux first, then come back and enable Remi on it:

- **CentOS 8 → Rocky Linux 8**: [How to migrate from Centos 8 to Rocky Linux 8](/how-to-migrate-from-centos-8-to-rocky-linux-8/)
- **CentOS 8 → Alma Linux 8**: [How to convert Centos 8 Linux to Alma Linux 8](/how-to-convert-centos-8-linux-to-alma-linux-8/)
- **CentOS 6 or 7**: there is no in-place conversion to a same-version clone, because there is no supported EL 6/7 left to convert *to*. Either rebuild on Alma Linux, Rocky Linux or RHEL 9/10, or do a leapp-based major upgrade with [AlmaLinux ELevate](https://almalinux.org/elevate/)

Once you are on a supported release, the EL 8/9/10 instructions above apply as written.

## Related

- [How to migrate from Centos 8 to Rocky Linux 8](/how-to-migrate-from-centos-8-to-rocky-linux-8/)
- [How to convert Centos 8 Linux to Alma Linux 8](/how-to-convert-centos-8-linux-to-alma-linux-8/)
- [How to Enable EPEL on Rocky, AlmaLinux and RHEL 8, 9 and 10](/how-to-install-and-enable-epel-repo-on-rocky-alma-linux-9/)
- [How to Install and set up PHP and Nginx (LEMP) on Rocky Linux/Alma Linux 8](/how-to-install-and-set-up-php-and-nginx-lemp-on-rocky-linux-alma-linux-8/)
- [How to Secure Nginx with Letsencrypt on Rocky Linux/Centos 8](/how-to-secure-nginx-with-letsencrypt-on-centos-8/)
