---
title: "How to Run Grafana Loki with Docker and Docker Compose"
description: "Run Grafana Loki 3.7 with Docker Compose: tested Loki, Grafana Alloy and Grafana stack with healthchecks that ships Docker container logs you query with LogQL."
keywords:
  [
    "grafana loki docker",
    "loki docker compose",
    "loki log aggregation",
    "logql grafana",
    "grafana explore logs",
  ]
author: Eutychus Towett
type: post
date: 2022-07-05T10:14:42+00:00
lastmod: 2026-12-21T15:45:44+00:00
url: /how-to-run-grafana-loki-with-docker-and-docker-compose/
categories:
  - Logging
  - Monitoring
tags:
  - docker
  - docker-compose
  - grafana
  - loki
  - grafana-alloy
  - promtail
  - logging
  - observability
---

**Grafana Loki** is a horizontally scalable **log aggregation** system inspired by Prometheus: it indexes only labels per log stream instead of full text, so it uses less storage and is easier to run—especially if you already use Prometheus or Kubernetes. **Grafana Alloy** collects logs (Docker container output and files under `/var/log`) and ships them to Loki; **Grafana** is the UI where you query logs with **LogQL**. This guide walks you through running **Grafana Loki**, **Alloy**, and **Grafana** with **Docker Compose** for local or dev use, then querying logs with the Loki API and in **Grafana Explore**.

Everything below was tested on Docker Engine 29 with Loki 3.7.11, Alloy 1.23.0 and Grafana 13.4.0. The image tags are pinned; check the [Loki](https://github.com/grafana/loki/releases), [Alloy](https://github.com/grafana/alloy/releases) and [Grafana](https://github.com/grafana/grafana/releases) release pages for newer versions.

**Here is the Compose file this guide builds.** It needs three small config files next to it, which Steps 2 to 4 create: `loki-config.yaml`, `config.alloy` and a Grafana data source file.

```yaml
networks:
  grafana_loki:

volumes:
  loki_data:
  alloy_data:
  grafana_data:

services:
  loki:
    image: grafana/loki:3.7.11
    command: -config.file=/etc/loki/config.yaml
    ports:
      - "127.0.0.1:3100:3100"
    volumes:
      - ./loki-config.yaml:/etc/loki/config.yaml:ro
      - loki_data:/loki
    networks:
      - grafana_loki
    restart: unless-stopped

  alloy:
    image: grafana/alloy:v1.23.0
    command:
      - run
      - /etc/alloy/config.alloy
      - --storage.path=/var/lib/alloy/data
      - --server.http.listen-addr=0.0.0.0:12345
    ports:
      - "127.0.0.1:12345:12345"
    volumes:
      - ./config.alloy:/etc/alloy/config.alloy:ro
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - /var/log:/var/log:ro
      - alloy_data:/var/lib/alloy/data
    healthcheck:
      test: ["CMD", "bash", "-c", "exec 3<>/dev/tcp/127.0.0.1/12345 && printf 'GET /-/ready HTTP/1.0\\r\\n\\r\\n' >&3 && grep -q ' 200 ' <&3"]
      interval: 10s
      timeout: 5s
      retries: 6
    depends_on:
      - loki
    networks:
      - grafana_loki
    restart: unless-stopped

  grafana:
    image: grafana/grafana:13.4.0
    env_file: grafana.env
    ports:
      - "3000:3000"
    volumes:
      - ./grafana/provisioning:/etc/grafana/provisioning:ro
      - grafana_data:/var/lib/grafana
    healthcheck:
      test: ["CMD", "curl", "-fsS", "http://localhost:3000/api/health"]
      interval: 10s
      timeout: 5s
      retries: 6
    depends_on:
      - loki
    networks:
      - grafana_loki
    restart: unless-stopped
```

For production, use Loki in distributed mode with [Helm](https://helm.sh/) or [Tanka](https://tanka.dev/) and object storage (e.g. S3, GCS).

> **Promtail is end of life** as of March 2, 2026 and gets no further updates. Earlier versions of this guide used it; it now uses Grafana Alloy, its replacement. If you still run Promtail, see [Migrating from Promtail](#migrating-from-promtail) below.

**Related guides:**

- [How to Ship Logs to Loki With Grafana Alloy on Debian 12/13](/how-to-ship-logs-to-loki-with-grafana-alloy-on-debian/)
- [How to run Grafana OSS in Docker and Docker Compose](/how-to-run-grafana-oss-in-docker-and-docker-compose/)
- [How to run Prometheus with Docker and Docker Compose](/how-to-run-prometheus-with-docker-and-docker-compose/)
- [How to Setup and Run Jaeger With Docker and Docker Compose](/how-to-setup-and-run-jaeger-with-docker-and-docker-compose/)
- [How to run Grafana Loki with Helm and Kustomize in Kubernetes](/how-to-run-grafana-loki-with-helm-and-kustomize-in-kubernetes/)
- [How to set up Promtail, Grafana and Loki for log management in Debian 11](/how-to-setup-promtail-grafana-and-loki-for-free-log-management-in-debian-11/)

## Prerequisites: Docker and Docker Compose

You need **Docker** and **Docker Compose** installed. On Ubuntu, see [How to Install and Use Docker Engine on Ubuntu 26.04 LTS](/how-to-install-and-use-docker-on-ubuntu-26-04/).

Confirm that Docker and the Compose plugin are working:

```bash
docker version
docker compose version
```

This guide uses the `docker compose` (v2) plugin. The old `docker-compose` v1 binary is no longer maintained. Ports `3000` (Grafana), `3100` (Loki) and `12345` (Alloy UI) must be free on the host.

## Step 1: Create the project directory

```bash
mkdir -p loki/grafana/provisioning/datasources && cd loki
```

## Step 2: Write the Loki config

**Loki** is the log backend; **Alloy** is the agent that collects logs and sends them to Loki. Save this as `loki-config.yaml`:

```yaml
auth_enabled: false

server:
  http_listen_port: 3100
  grpc_listen_port: 9096

common:
  instance_addr: 127.0.0.1
  path_prefix: /loki
  storage:
    filesystem:
      chunks_directory: /loki/chunks
      rules_directory: /loki/rules
  replication_factor: 1
  ring:
    kvstore:
      store: inmemory

schema_config:
  configs:
    - from: 2024-04-01
      store: tsdb
      object_store: filesystem
      schema: v13
      index:
        prefix: index_
        period: 24h

limits_config:
  retention_period: 744h

compactor:
  working_directory: /loki/compactor
  retention_enabled: true
  delete_request_store: filesystem

analytics:
  reporting_enabled: false
```

A few notes on this config:

- `store: tsdb` with `schema: v13` is the schema Loki 3.x expects. Older guides (including earlier versions of this one) use `boltdb-shipper` with `v11`, which does not support newer features such as structured metadata.
- `retention_period: 744h` (31 days) plus `retention_enabled: true` on the compactor makes Loki delete logs older than a month. Without it Loki keeps everything forever.
- `auth_enabled: false` means anyone who can reach port 3100 can push and read logs. That is why the Compose file publishes it on `127.0.0.1` only.
- `analytics.reporting_enabled: false` turns off the anonymous usage report Loki sends to Grafana Labs by default.

You can check the file before you start Loki:

```bash
docker run --rm -v "$(pwd)/loki-config.yaml":/etc/loki/config.yaml:ro \
  grafana/loki:3.7.11 -config.file=/etc/loki/config.yaml -verify-config
```

```text
level=info caller=main.go:109 msg="config is valid"
```

## Step 3: Write the Alloy config

This config collects the output of every container on the Docker host, plus the files matching `/var/log/*log`. Save it as `config.alloy`:

```hcl
// Find every container on this Docker host
discovery.docker "containers" {
  host             = "unix:///var/run/docker.sock"
  refresh_interval = "5s"
}

// Turn Docker metadata into Loki labels
discovery.relabel "containers" {
  targets = []

  rule {
    source_labels = ["__meta_docker_container_name"]
    regex         = "/(.*)"
    target_label  = "container"
  }
  rule {
    source_labels = ["__meta_docker_container_label_com_docker_compose_service"]
    target_label  = "service"
  }
}

// Ship container stdout/stderr
loki.source.docker "containers" {
  host          = "unix:///var/run/docker.sock"
  targets       = discovery.docker.containers.targets
  relabel_rules = discovery.relabel.containers.rules
  labels        = {job = "docker"}
  forward_to    = [loki.write.local.receiver]
}

// Ship plain-text log files from the host's /var/log
local.file_match "varlogs" {
  path_targets = [{
    __path__ = "/var/log/*log",
    job      = "varlogs",
  }]
}

loki.source.file "varlogs" {
  targets    = local.file_match.varlogs.targets
  forward_to = [loki.write.local.receiver]
}

// Where the logs go
loki.write "local" {
  endpoint {
    url = "http://loki:3100/loki/api/v1/push"
  }
}
```

`discovery.docker` checks for new containers every 60 seconds by default; `refresh_interval = "5s"` picks them up faster, so short-lived containers are much less likely to be missed. The `container` and `service` labels come from the container name and its Compose service name.

**Tip:** Alloy needs the Docker socket to discover containers, and access to the socket is root-equivalent on the host. The `:ro` flag only stops the container replacing the socket file; it does **not** restrict the Docker API, so anything that can reach the socket can control the host. For a narrower grant, put a socket proxy such as [tecnativa/docker-socket-proxy](https://github.com/Tecnativa/docker-socket-proxy) (with `CONTAINERS=1`) in front of it. Also do not expose port `12345` beyond your machine: the Alloy UI has no login.

## Step 4: Provision the Grafana data source and admin password

Grafana can add the Loki data source for you at startup. Save this as `grafana/provisioning/datasources/loki.yaml`:

```yaml
apiVersion: 1

datasources:
  - name: Loki
    uid: loki
    type: loki
    access: proxy
    url: http://loki:3100
    isDefault: true
    editable: false
```

The fixed `uid` lets you check the data source through the API in Step 6. Then set the Grafana admin password in `grafana.env`, instead of logging in with the default `admin`/`admin`:

```bash
echo 'GF_SECURITY_ADMIN_PASSWORD=change-me-to-a-long-random-password' > grafana.env
chmod 600 grafana.env
```

Like database init variables, this only applies when Grafana creates its database on the first start (see [Troubleshooting](#troubleshooting)).

## Step 5: Start the stack with Docker Compose

Save the Compose file from the top of this guide as `compose.yaml`. The directory should now look like this:

```text
loki/
├── compose.yaml
├── config.alloy
├── grafana.env
├── grafana/provisioning/datasources/loki.yaml
└── loki-config.yaml
```

Start everything and wait for the healthchecks to pass:

```bash
docker compose up -d --wait
docker compose ps --format 'table {{.Service}}\t{{.Image}}\t{{.Status}}'
```

```text
SERVICE   IMAGE                    STATUS
alloy     grafana/alloy:v1.23.0    Up 31 seconds (healthy)
grafana   grafana/grafana:13.4.0   Up 31 seconds (healthy)
loki      grafana/loki:3.7.11      Up 31 seconds
```

A few notes on the Compose file:

- The top-level `version:` key is obsolete in Compose v2 and is left out.
- The Loki image is distroless: it has no shell, `wget` or `curl`, so it cannot run a Docker healthcheck. Check it from the host with `curl http://localhost:3100/ready`. The Alloy image has no `curl` either, so its healthcheck uses Bash’s `/dev/tcp` to call Alloy’s `/-/ready` endpoint.
- Named volumes keep Loki’s chunks, Alloy’s read positions and Grafana’s database across restarts. `docker compose down -v` deletes them.
- Loki and the Alloy UI are published on `127.0.0.1` only. Grafana, which has a login, is on all interfaces at port 3000.

## Step 6: Check that logs reach Loki

Loki takes about 15 seconds after startup to report ready:

```bash
curl -s http://localhost:3100/ready
```

```text
ready
```

Start a throwaway container that prints a line, then ask Loki’s API for it:

```bash
docker run -d --name log-test busybox:1.37 sh -c 'echo hello-loki; sleep 30'
sleep 15
curl -sG http://localhost:3100/loki/api/v1/query_range \
  --data-urlencode 'query={container="log-test"} |= "hello-loki"' \
  --data-urlencode 'limit=5' | python3 -m json.tool
docker rm -f log-test
```

The response contains the stream and the line (trimmed):

```json
{
    "status": "success",
    "data": {
        "resultType": "streams",
        "result": [
            {
                "stream": {
                    "container": "log-test",
                    "detected_level": "unknown",
                    "job": "docker",
                    "service_name": "log-test"
                },
                "values": [
                    [
                        "1797867788726588510",
                        "hello-loki"
                    ]
                ]
            }
        ]
    }
}
```

`detected_level` and `service_name` are added by Loki itself. Check that Grafana can reach Loki through the provisioned data source:

```bash
curl -s -u admin:change-me-to-a-long-random-password \
  http://localhost:3000/api/datasources/uid/loki/health
```

```json
{"message":"Data source successfully connected.","status":"OK"}
```

## Step 7: Query logs in Grafana

1. **Log in to Grafana** at `http://localhost:3000` (or `http://your_server_ip:3000`) as `admin` with the password from `grafana.env`.
2. **Loki is already added:** the provisioning file creates a **Loki** data source pointing at `http://loki:3100`. If you run Grafana without provisioning, open the menu → **Connections** → **Data sources** → **Add data source** → **Loki**, set the URL to `http://loki:3100`, and click **Save & test**.
3. **Query logs:** Go to **Explore**, select **Loki**, then use the label browser to pick `job` → `docker` (container logs) or `job` → `varlogs` (for `/var/log/*log`). Run a query such as:

```logql
{job="docker", service="grafana"}
```

To see logs from one container that contain the word “error”:

```logql
{container="loki-loki-1"} |= "error"
```

Compose names containers `<project>-<service>-<n>`, where the project is the directory name, so adjust the container name to match `docker compose ps`. For system logs, parse `logfmt` lines and hide lines that fail parsing with:

```logql
{job="varlogs"} | logfmt | __error__=""
```

You should see logs from your containers and system streaming in.

## Run it without Compose

If you prefer plain `docker run`, the same three containers work on a user-defined network, so they can reach each other by name. From the same directory:

```bash
docker network create grafana_loki

docker run -d --name loki --network grafana_loki \
  -v "$(pwd)/loki-config.yaml":/etc/loki/config.yaml:ro \
  -v loki_data:/loki -p 127.0.0.1:3100:3100 \
  grafana/loki:3.7.11 -config.file=/etc/loki/config.yaml

docker run -d --name alloy --network grafana_loki \
  -v "$(pwd)/config.alloy":/etc/alloy/config.alloy:ro \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -v /var/log:/var/log:ro \
  -v alloy_data:/var/lib/alloy/data -p 127.0.0.1:12345:12345 \
  grafana/alloy:v1.23.0 run /etc/alloy/config.alloy \
  --storage.path=/var/lib/alloy/data --server.http.listen-addr=0.0.0.0:12345

docker run -d --name grafana --network grafana_loki \
  --env-file grafana.env \
  -v "$(pwd)/grafana/provisioning":/etc/grafana/provisioning:ro \
  -v grafana_data:/var/lib/grafana -p 3000:3000 \
  grafana/grafana:13.4.0
```

The `grafana/grafana` image is the OSS edition; the older `grafana/grafana-oss` image name is no longer updated. Remove them with `docker rm -f loki alloy grafana` before switching to Compose, so the names and ports are free.

## Back up and restore

The data lives in three named volumes. Compose prefixes them with the project name, so with a `loki` directory they are `loki_loki_data`, `loki_alloy_data` and `loki_grafana_data` (check with `docker volume ls`). Stop Loki so its files are consistent, archive the volume, then start it again:

```bash
docker compose stop loki
docker run --rm -v loki_loki_data:/data:ro -v "$(pwd)":/backup busybox:1.37 \
  tar czf /backup/loki_data-$(date +%F).tar.gz -C /data .
docker compose start loki
```

Restore into an empty volume (for example after `docker compose down -v`, before `up`) by reversing it:

```bash
docker volume create loki_loki_data
docker run --rm -v loki_loki_data:/data -v "$(pwd)":/backup:ro busybox:1.37 \
  tar xzf /backup/loki_data-2026-12-21.tar.gz -C /data
```

Back up `grafana_data` the same way if you build dashboards in the UI. Logs are often disposable; the config files in this directory are what you most need to keep, so put them in Git (without `grafana.env`).

## Upgrade Loki, Alloy and Grafana

Bump the tags in `compose.yaml`, then:

```bash
docker compose pull
docker compose up -d --wait
```

Read the release notes before a minor or major jump: the [Loki upgrade guide](https://grafana.com/docs/loki/latest/setup/upgrade/) lists config options that were renamed or removed, and Alloy and Grafana list breaking changes in their release notes. Run `-verify-config` (Step 2) against the new Loki image first. If a future Loki version needs a new schema, **add** a new entry under `schema_config.configs` with a `from` date in the future; never edit the existing entry, or Loki can no longer read the logs already stored.

## Troubleshooting

- **`curl http://localhost:3100/ready` returns `Ingester not ready: waiting for 15s after being ready`**: normal right after startup. Wait 15 seconds and try again.
- **Grafana rejects the password from `grafana.env` (HTTP 401)**: `GF_SECURITY_ADMIN_PASSWORD` only applies when the `grafana_data` volume is new. On an existing volume, the old password still works. Reset it with `docker compose exec grafana grafana cli admin reset-admin-password <new-password>`.
- **No `job="docker"` streams**: open the Alloy UI at `http://localhost:12345` and check that `discovery.docker` and `loki.source.docker` are healthy. On rootless Docker the socket is not `/var/run/docker.sock`; mount `$XDG_RUNTIME_DIR/docker.sock` instead.
- **Grafana shows the Loki data source but queries fail**: the URL must be `http://loki:3100`, the service name on the Compose network. `localhost` inside the Grafana container is Grafana itself.
- **The Loki container exits on start**: run the `-verify-config` command from Step 2 and read `docker compose logs loki`. A schema or storage setting from an old Loki 2.x guide is the usual cause.

## Migrating from Promtail

If you already run Promtail in Docker, Alloy can convert its config for you. For example, with the `promtail-config.yaml` that earlier versions of this guide used, in the current directory:

```bash
docker run --rm -v "$(pwd)":/work -w /work grafana/alloy:v1.23.0 \
  convert --source-format=promtail --output=/work/promtail.alloy /work/promtail-config.yaml
```

Writing to `promtail.alloy` keeps your existing `config.alloy` intact. The output for a config that tails `/var/log/*log` looks like this:

```hcl
loki.source.file "system" {
	targets = [{
		__address__ = "localhost",
		__path__    = "/var/log/*log",
		job         = "varlogs",
	}]
	forward_to = [loki.write.default.receiver]

	file_match {
		enabled = true
	}
	legacy_positions_file = "/positions/positions.yaml"
}

loki.write "default" {
	endpoint {
		url = "http://loki:3100/loki/api/v1/push"
	}
	external_labels = {}
}
```

The converted config has only what Promtail did (here, the `/var/log` file source); it has no Docker discovery. Merge its blocks into the `config.alloy` above rather than replacing it, or the `job="docker"` queries return nothing. `legacy_positions_file` makes Alloy start from where Promtail stopped reading: add Promtail’s positions volume to the `alloy` service (for example `- promtail_positions:/positions`, and declare `promtail_positions:` under the top-level `volumes:`) to avoid shipping duplicate lines. Then replace the `promtail` service with the `alloy` service from the Compose file above, and run `docker compose up -d --remove-orphans`. See the [official Promtail migration guide](https://grafana.com/docs/alloy/latest/set-up/migrate/from-promtail/) for the conversion’s limits, and [How to Ship Logs to Loki With Grafana Alloy on Debian 12/13](/how-to-ship-logs-to-loki-with-grafana-alloy-on-debian/) for the same migration on a host without Docker.

## Frequently Asked Questions (FAQ)

### What is Grafana Loki?

**Grafana Loki** is a log aggregation system that indexes only label metadata for log streams (similar to how Prometheus indexes metrics), not full log content. That reduces storage and operational cost. You query logs with **LogQL** in Grafana after adding Loki as a data source.

### What is Grafana Alloy, and what happened to Promtail?

**Grafana Alloy** is Grafana Labs’ collector for logs, metrics and traces. For Loki it does what **Promtail** used to do: it discovers log sources (Docker containers, files under `/var/log`, the systemd journal), adds labels, and pushes log lines to Loki. Promtail reached end of life on March 2, 2026 and gets no further updates, so new setups should use Alloy. `alloy convert --source-format=promtail` converts an existing Promtail config.

### How do I run Loki with Docker Compose?

Create a `compose.yaml` with services for `loki`, `alloy`, and `grafana` on a shared network. Mount `loki-config.yaml` and `config.alloy`, mount `/var/run/docker.sock` into Alloy, use named volumes for Loki, Alloy and Grafana data, and provision the Loki data source in Grafana. Then run `docker compose up -d --wait`. Loki listens on port 3100, Grafana on 3000.

### Can I use this Loki Docker setup in production?

This guide uses single-binary Loki with filesystem storage and in-memory ring, which is suitable for local or dev. For production, run Loki in [distributed mode](https://grafana.com/docs/loki/latest/configure/) with persistent object storage (S3, GCS) and deploy via Helm or Tanka.

### What is LogQL?

**LogQL** is Loki’s query language (inspired by PromQL). In Grafana **Explore** with Loki selected, you use it to filter by labels (e.g. `{job="docker"}`) and optionally parse or filter log lines (e.g. `|= "error"` or `| logfmt`).

## Conclusion

You ran **Grafana**, **Loki**, and **Grafana Alloy** with **Docker Compose**, provisioned Loki as a Grafana data source, checked the pipeline through the Loki and Grafana APIs, and queried container and system logs in **Grafana Explore** using **LogQL**. For next steps, add dashboards and alerts, pair this stack with [Prometheus in Docker](/how-to-run-prometheus-with-docker-and-docker-compose/) for metrics and logs together, or send it the logs of your [PostgreSQL](/how-to-run-postgresql-with-docker-and-docker-compose/), [MariaDB](/how-to-run-mariadb-with-docker-and-docker-compose/) or [Redis](/how-to-run-redis-with-docker-and-docker-compose/) containers: Alloy picks up any container on the same host.
