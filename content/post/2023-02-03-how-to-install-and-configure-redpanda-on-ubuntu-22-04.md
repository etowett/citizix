---
title: "Install and Configure Redpanda on Ubuntu 22.04"
description: "Install and configure Redpanda, the Kafka-compatible streaming platform, on Ubuntu 22.04: add the APT repo, enable production mode, start it, and add rpk."
keywords:
  [
    "redpanda ubuntu 22.04",
    "redpanda install",
    "kafka alternative ubuntu",
    "redpanda jammy",
    "streaming platform linux",
  ]
author: Eutychus Towett
type: post
date: 2023-02-03T15:46:42+00:00
lastmod: 2026-07-28T10:14:28+00:00
url: /how-to-install-and-configure-redpanda-on-ubuntu-22-04/
categories:
  - Caching
  - Queueing
tags:
  - kafka
  - redpanda
  - ubuntu
---

**Redpanda** is a **Kafka®-compatible** streaming data platform: JVM-free, ZooKeeper-free, and distributed as a single binary. It is designed for high throughput and lower resource use and works with existing Kafka clients and tools. In this guide you install and configure **Redpanda** on **Ubuntu 22.04 LTS (Jammy)**, enable production mode, start the service, and optionally install **rpk** (CLI) and **Redpanda Console** (UI).

**In this guide you'll:**

- Add the Redpanda APT repository and install the `redpanda` package
- Switch from development to production mode and run system tuning
- Start and enable the Redpanda service and confirm it listens on port 9092
- Optionally install the **rpk** CLI (standalone) and **Redpanda Console** (Docker or package)

**Related:** [Redpanda on Debian 11](/how-to-install-and-configure-redpanda-on-debian-11/) · [Apache Kafka on Ubuntu 22.04](/how-to-install-apache-kafka-on-ubuntu-22-04/) · [Apache Kafka on Rocky/Alma Linux 9](/how-to-install-apache-kafka-on-alma-linux-9/) · [Apache Kafka in Docker](/how-to-run-apache-kafka-in-docker/)

---

## Prerequisites

- **Ubuntu 22.04 LTS (Jammy)** with sudo and internet access.
- **curl** (install with `sudo apt install curl` if needed).
- For **Redpanda Console** via Docker: **Docker** installed; for the native package, the same Redpanda APT repo is used.

## Table of contents

1. [Install Redpanda](#1-install-redpanda)
2. [Start and enable Redpanda](#2-start-and-enable-redpanda)
3. [Optional: Install rpk standalone](#3-optional-install-rpk-standalone)
4. [Optional: Install Redpanda Console](#4-optional-install-redpanda-console)

## 1. Install Redpanda

Update the system and add the Redpanda APT repository. Check [Redpanda docs](https://docs.redpanda.com/current/get-started/quick-start/) for the current setup URL if needed:

```sh
sudo apt update
sudo apt upgrade -y
curl -1sLf 'https://dl.redpanda.com/nzc4ZYQK3WRGd9sy/redpanda/cfg/setup/bash.deb.sh' | sudo -E bash
```

You should see "OK: Installing 'redpanda/redpanda' repository" and "You're ready to rock!". Then install:

```sh
sudo apt install -y redpanda
```

Redpanda defaults to **development mode**. For production, switch mode and run the system tuner:

```sh
sudo rpk redpanda mode production
sudo rpk tune all
```

## 2. Start and enable Redpanda

Start the service and enable it on boot:

```sh
sudo systemctl start redpanda
sudo systemctl enable redpanda
```

Check status: `sudo systemctl status redpanda`. You should see `active (running)` and a line like `redpanda is ready! - v22.3.x`. The broker listens on **port 9092** (Kafka API). You now have a single-node Redpanda cluster; use it with any Kafka client or tool.

## 3. Optional: Install rpk standalone

**rpk** (Redpanda Keeper) is the CLI for managing Redpanda. It is installed with the `redpanda` package on the server; this section is for installing **rpk** on another machine (e.g. your laptop). Download the binary for Linux amd64:

```sh
curl -LO https://github.com/redpanda-data/redpanda/releases/latest/download/rpk-linux-amd64.zip
mkdir -p ~/.local/bin
unzip rpk-linux-amd64.zip -d ~/.local/bin/
```

Add `~/.local/bin` to your PATH (use `$HOME` so it expands correctly):

```sh
export PATH="$HOME/.local/bin:$PATH"
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
```

Verify: `rpk version` (e.g. `v22.3.11 (rev 9eefb907c)`).

## 4. Optional: Install Redpanda Console

**Redpanda Console** is a web UI for browsing topics, consumer groups, and cluster state. You can run it in **Docker** or install the **Debian/Ubuntu package** (same repo as Redpanda).

### Run Console with Docker (local broker)

```sh
docker run --network=host \
  -e KAFKA_BROKERS=localhost:9092 \
  docker.redpanda.com/vectorized/console:latest
```

Open **<http://localhost:8080>** in your browser.

### Run Console with Docker (remote broker with TLS/SASL)

```sh
docker run -p 8080:8080 \
  -e KAFKA_BROKERS=your-broker:9092 \
  -e KAFKA_TLS_ENABLED=true \
  -e KAFKA_SASL_ENABLED=true \
  -e KAFKA_SASL_MECHANISM=SCRAM-SHA-256 \
  -e KAFKA_SASL_USERNAME=your-username \
  -e KAFKA_SASL_PASSWORD=your-password \
  docker.redpanda.com/vectorized/console:latest
```

### Install Console as a Debian/Ubuntu package

If you already added the Redpanda APT repo in step 1:

```sh
sudo apt-get install -y redpanda-console
sudo systemctl start redpanda-console
```

The console listens on **port 8080**; open it in your browser.

---

## Frequently Asked Questions (FAQ)

### What is Redpanda?

**Redpanda** is a Kafka®-compatible streaming platform implemented in C++. It is JVM- and ZooKeeper-free, uses a single binary, and is designed for lower latency and resource use while supporting the Kafka API and many Kafka tools.

### What port does Redpanda use?

The Kafka API is on **TCP 9092** by default. Redpanda Console uses **8080**. Configure ports in `/etc/redpanda/redpanda.yaml` if needed.

### Can I use Kafka clients with Redpanda?

Yes. Redpanda is Kafka API–compatible. Use the same bootstrap servers (e.g. `localhost:9092`) and existing Kafka clients (librdkafka, kafka-python, etc.).

### Where is the Redpanda config file?

Main config: **/etc/redpanda/redpanda.yaml**. Use `rpk cluster config edit` or edit the file and restart the service.

---

## Conclusion

You installed **Redpanda** on **Ubuntu 22.04 LTS**: added the APT repo, installed the package, enabled production mode and tuning, and started the service. The broker listens on port **9092**. You can optionally install **rpk** on other machines and run **Redpanda Console** via Docker or the Ubuntu package for a web UI. For the same steps on **Debian 11**, see [Redpanda on Debian 11](/how-to-install-and-configure-redpanda-on-debian-11/). For Apache Kafka, see [Kafka on Ubuntu 22.04](/how-to-install-apache-kafka-on-ubuntu-22-04/) or [Kafka in Docker](/how-to-run-apache-kafka-in-docker/).
