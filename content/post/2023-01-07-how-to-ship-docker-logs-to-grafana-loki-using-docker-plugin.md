---
title: How to ship docker logs to Grafana Loki using Docker plugin
description: "Ship Docker logs to Grafana Loki with the Loki Docker driver plugin: install the plugin, set log-driver options per container, and make Loki the daemon default."
author: Eutychus Towett
type: post
date: 2023-01-07T13:22:09+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-ship-docker-logs-to-grafana-loki-using-docker-plugin/
categories:
  - Logging
  - Containers
tags:
  - docker
  - loki
  - grafana

---
Grafana Loki officially supports a Docker plugin that will read logs from Docker containers and ship them to Loki. 

This guide assumes that you have grafana loki up and running. If not, checkout these guides:

  * [How to run Grafana Loki with docker and docker-compose](/how-to-run-grafana-loki-with-docker-and-docker-compose/)
  * [How to run Grafana Loki with Helm and kustomize in kubernetes](/how-to-run-grafana-loki-with-helm-and-kustomize-in-kubernetes/)
  * [How to Setup Promtail, Grafana and Loki for free Log Management in Debian 11](/how-to-setup-promtail-grafana-and-loki-for-free-log-management-in-debian-11/)
  * [How to Ship Logs to Loki With Grafana Alloy on Debian 12/13](/how-to-ship-logs-to-loki-with-grafana-alloy-on-debian/)
  * [How to export Kubernetes logs to Grafana Loki](/how-to-export-kubernetes-logs-to-grafana-loki/)

## Installing the Docker Driver[][1] {#installing}

The Docker plugin must be installed on each Docker host that will be running containers you want to collect logs from.

Run the following command to install the plugin:

```sh
docker plugin install grafana/loki-docker-driver:latest --alias loki --grant-all-permissions
```

To check installed plugins, use the `docker plugin ls` command. Plugins that have started successfully are listed as enabled:

```sh
$ docker plugin ls
ID             NAME          DESCRIPTION           ENABLED
5572cb555698   loki:latest   Loki Logging Driver   true
```

## Configuring the Docker Driver[][2] {#configuring-the-docker-driver}

The Docker daemon on each machine has a default logging driver and each container will use the default driver unless configured otherwise.

The `docker run` command can be configured to use a different logging driver than the Docker daemon’s default with the `--log-driver` flag. Any options that the logging driver supports can be set using the `--log-opt <NAME>=<VALUE>` flag. `--log-opt` can be passed multiple times for each option to be set.

The following command will start Postgres in a container and send logs to local loki installation, using a batch size of 400 entries and no more than 5 retries if a send fails.

```sh
docker run --log-driver=loki \
    --log-opt loki-url="http://localhost:3100/loki/api/v1/push" \
    --log-opt loki-retries=5 \
    --log-opt loki-batch-size=400 \
    postgres:latest
```

The same can be achieved in docker-compose using the following:

```yaml
version: '3.9'

services:
  app:
    image: postgres:latest
    restart: always
    ports:
      - 5432:5432
    logging:
      driver: loki
      options:
        loki-url: "http://localhost:3100/loki/api/v1/push"
```

## Change the default logging driver[][3] {#change-the-default-logging-driver}

If you want the Loki logging driver to be the default for all containers, change Docker’s `daemon.json` file (located in `/etc/docker` on Linux) and set the value of `log-driver` to `loki`:

```json
{
  "debug": true,
  "log-driver": "loki"
}
```

Options for the logging driver can also be configured with `log-opts` in the `daemon.json`:

```json
{
    "debug" : true,
    "log-driver": "loki",
    "log-opts": {
        "loki-url": "http://localhost:3100/loki/api/v1/push",
        "loki-batch-size": "400"
    }
}
```

After changing `daemon.json`, restart the Docker daemon for the changes to take effect. All&#xA0;**newly created**&#xA0;containers from that host will then send logs to Loki via the driver.

## Configure the logging driver for a Swarm service or Compose[][4] {#configure-the-logging-driver-for-a-swarm-service-or-compose}

You can also configure the logging driver for a [swarm service](https://docs.docker.com/engine/swarm/how-swarm-mode-works/services/) directly in your compose file. This also applies for `docker-compose`:

```yaml
version: "3.7"
services:
  logger:
    image: grafana/grafana
    logging:
      driver: loki
      options:
        loki-url: "http://localhost:3100/loki/api/v1/push"
```

You can then deploy your stack using:

```sh
docker stack deploy my_stack_name --compose-file docker-compose.yaml
```

## Upgrading[][5] {#upgrading}

The upgrade process involves disabling the existing plugin, upgrading, then re-enabling and restarting Docker:

```sh
docker plugin disable loki --force
docker plugin upgrade loki grafana/loki-docker-driver:latest --grant-all-permissions
docker plugin enable loki
systemctl restart docker
```

## Uninstalling[][6] {#uninstalling}

To cleanly uninstall the plugin, disable and remove it:

```sh
docker plugin disable loki --force
docker plugin rm loki
```

 [1]: https://grafana.com/docs/loki/latest/clients/docker-driver/#installing
 [2]: https://grafana.com/docs/loki/latest/clients/docker-driver/configuration/#configuring-the-docker-driver
 [3]: https://grafana.com/docs/loki/latest/clients/docker-driver/configuration/#change-the-default-logging-driver
 [4]: https://grafana.com/docs/loki/latest/clients/docker-driver/configuration/#configure-the-logging-driver-for-a-swarm-service-or-compose
 [5]: https://grafana.com/docs/loki/latest/clients/docker-driver/#upgrading
 [6]: https://grafana.com/docs/loki/latest/clients/docker-driver/#uninstalling
