---
title: "How to Monitor Docker With Prometheus and Grafana on Linux"
description: "Run Prometheus and Grafana with Docker Compose to find busy containers, graph Linux CPU and disk activity, and test an alert when an exporter goes offline."
author: Eutychus Towett
type: post
url: /prometheus-grafana-docker-compose-monitoring/
date: 2026-12-21T17:08:28+00:00
image: /og-default.png
categories:
  - Monitoring
  - Containers
tags:
  - prometheus
  - grafana
  - docker-compose
  - docker
---

When a server slows down at 2 a.m., running `docker stats` over breakfast tells you very little about what happened. In this guide we will run Prometheus and Grafana with Docker Compose so we can go back to that time, check the load on the server and identify the containers that were using CPU.

We will collect two views of the same machine. Node Exporter gives us Linux CPU, memory and disk counters. cAdvisor gives us resource usage by control group (cgroup), the Linux mechanism Docker uses to account for container resources. Prometheus collects both every 15 seconds. Grafana queries Prometheus when we open a dashboard.

## 1. Prepare the Docker host

Use a dedicated Linux machine with Docker Engine, the Compose plugin, OpenSSL and curl. I tested these images on an ARM64 Linux VM in OrbStack. On a Mac, the Linux metrics describe the Docker VM. The VM has its own CPU and memory limits.

The exporters mount host directories read-only. Treat them as trusted software since they can read host data. This setup leaves the Docker socket unmounted and runs without privileged mode. We will match cgroup IDs to container names ourselves.

Start in a new directory. Keep the generated password file out of version control.

```bash
docker compose version
mkdir docker-monitoring && cd docker-monitoring
(umask 077 && printf 'GRAFANA_PASSWORD=%s\n' "$(openssl rand -hex 24)" > .env)
echo '.env' >> .gitignore
```

## 2. Configure Prometheus and Grafana

Save the following as `prometheus.yml`. The targets are Compose service names. Using `localhost:9100` here would send Prometheus back to its own container.

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
rule_files: [/etc/prometheus/alerts.yml]
scrape_configs:
  - job_name: node
    static_configs:
      - targets: ['node:9100']
  - job_name: cadvisor
    static_configs:
      - targets: ['cadvisor:8080']
```

Create `alerts.yml`. Prometheus writes a sample called `up` for each target. A failed scrape sets it to zero. Requiring a minute of failures gives an exporter time to restart.

```yaml
groups:
  - name: monitoring
    rules:
      - alert: ExporterDown
        expr: up{job=~"node|cadvisor"} == 0
        for: 1m
        annotations:
          summary: 'Cannot scrape {{ $labels.instance }}'
```

Save this as `datasource.yml`. Grafana reads the [data source provisioning file](https://grafana.com/docs/grafana/latest/administration/provisioning/) at startup. The URL uses the internal port even though we will publish a different port for the browser.

```yaml
apiVersion: 1
datasources:
  - name: Prometheus
    type: prometheus
    uid: localprom
    access: proxy
    url: http://prometheus:9090
    isDefault: true
```

## 3. Start the four services with Docker Compose

Save `compose.yaml` alongside the three files. I used high ports on the loopback interface so the stack can coexist with an existing Grafana instance on port 3000. Only Grafana and Prometheus publish ports.

```yaml
services:
  prometheus:
    image: prom/prometheus:v3.15.0
    restart: unless-stopped
    ports: ["127.0.0.1:49123:9090"]
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./alerts.yml:/etc/prometheus/alerts.yml:ro
      - metrics:/prometheus
    healthcheck:
      test: ["CMD", "wget", "-qO-", "http://127.0.0.1:9090/-/ready"]
      interval: 10s
      timeout: 5s
      retries: 6

  grafana:
    image: grafana/grafana:12.3.3
    restart: unless-stopped
    ports: ["127.0.0.1:43123:3000"]
    environment:
      GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_PASSWORD:?Set GRAFANA_PASSWORD in .env}
    volumes:
      - dashboards:/var/lib/grafana
      - ./datasource.yml:/etc/grafana/provisioning/datasources/local.yml:ro
    healthcheck:
      test: ["CMD", "wget", "-qO-", "http://127.0.0.1:3000/api/health"]
      interval: 10s
      timeout: 5s
      retries: 6

  node:
    image: prom/node-exporter:v1.10.2
    restart: unless-stopped
    command: ["--path.rootfs=/host"]
    volumes:
      - /:/host:ro

  cadvisor:
    image: ghcr.io/google/cadvisor:0.55.1
    restart: unless-stopped
    volumes:
      - /:/rootfs:ro
      - /sys:/sys:ro

volumes:
  metrics:
  dashboards:
```

Validate the Compose file and let the same Prometheus image we will run check the scrape configuration and alert syntax.

```bash
docker compose config -q
docker compose run --rm --no-deps --entrypoint promtool prometheus check config /etc/prometheus/prometheus.yml
docker compose up -d --wait
docker compose ps
```

The named volumes keep the metrics and Grafana database across container replacements. The health checks verify that the web services respond. We still need to verify the path from Grafana through Prometheus to the exporters.

## 4. Verify the data before building a dashboard

If Docker runs on a remote server, forward both ports from your laptop. Replace the SSH destination with your own.

```bash
ssh -N -L 43123:127.0.0.1:43123 -L 49123:127.0.0.1:49123 user@server
```

After two scrape intervals, run these commands in the project directory on the server.

```bash
curl -fsS 'http://127.0.0.1:49123/api/v1/query?query=up'
curl -fsS -u admin http://127.0.0.1:43123/api/datasources/uid/localprom/health
```

The second command prompts for the password from `.env`. In my test, `node:9100` and `cadvisor:8080` both returned **1**, and Grafana reported **Successfully queried the Prometheus API**.

Open [Grafana](http://127.0.0.1:43123) as `admin`. In **Explore**, select **Prometheus**, switch to Code mode and run this query in table view.

```promql
count by (id) (container_cpu_usage_seconds_total{job="cadvisor"})
```

Look for paths ending in `docker-<64 hex digits>.scope` or `docker/<64 hex digits>`. Match the long ID on the Docker host.

```bash
docker ps -a --no-trunc --format '{{.ID}} {{.Names}}'
```

Record the match during an incident. Recreating a container gives it a new ID, and Docker removes the old mapping when you remove the container.

## 5. Build a dashboard for a slow server

Create a dashboard under **Dashboards**, add a visualization and select **Prometheus**. Use one time series panel per query below. Set the time range to the last 15 minutes and refresh every 15 seconds. Give the collectors a couple of minutes to accumulate samples.

### How busy was the host?

Set the unit to percent (0–100). This averages the idle fraction across CPUs and subtracts it from one.

```promql
100 * (1 - avg(rate(node_cpu_seconds_total{job="node",mode="idle"}[2m])))
```

### Which containers were using CPU?

Use cores as the unit. One second of CPU time per second means one fully occupied core. Grouping by ID also works when the exporter emits separate counters for each CPU.

```promql
sum by (id) (
  rate(container_cpu_usage_seconds_total{job="cadvisor",id=~".*docker[-/][a-f0-9]{64}.*"}[2m])
)
```

For example, on a four-core server, a container using two cores can account for roughly half the machine. If the host is busy but the container lines stay low, check processes running directly on the host. Use the same time range on both panels.

### Was memory running low?

Graph available host memory in bytes. Linux can reclaim some cached data, which is why available memory is more useful here than free memory alone.

```promql
node_memory_MemAvailable_bytes{job="node"}
```

In a separate panel, look for a growing working set in the minutes before available memory dropped.

```promql
container_memory_working_set_bytes{job="cadvisor",id=~".*docker[-/][a-f0-9]{64}.*"}
```

### Were disk reads or network transfers rising?

Use bytes per second for both panels. Keep disk devices separate so a partition and its parent device are never added together.

```promql
rate(node_disk_read_bytes_total{job="node"}[2m])
```

For incoming traffic, keep the interface and cgroup labels visible. Inspect the results in table view first.

```promql
rate(container_network_receive_bytes_total{job="cadvisor",interface!="lo"}[2m])
```

In my VM the network counters existed, but filtering them by Docker ID returned no series. Only attribute traffic to a container if its ID is present. A blank panel after filtering can mean missing labels even while traffic is flowing.

Save the dashboard as **Docker host overview**. To investigate an incident, select an absolute time range covering the slowdown and compare the peaks across panels.

## 6. Test the exporter alert

Open [Prometheus alerts](http://127.0.0.1:49123/alerts). Stop just the Node Exporter in this project.

```bash
docker compose stop node
```

Wait about 90 seconds to allow for the scrape interval, the one-minute hold and rule evaluation. Check the active alerts, then bring the exporter back.

```bash
curl -fsS http://127.0.0.1:49123/api/v1/alerts
docker compose start node
```

I saw `ExporterDown` firing for `node:9100`. After the next successful scrape and evaluation the active alert list was empty again. This tests the rule locally. For notifications, [configure Alertmanager](/how-to-install-and-configure-prometheus-alertmanager-in-linux/) and connect Prometheus to it. A server that loses power cannot send its own outage alert, so monitor reachability from another machine as well.

## 7. Troubleshoot and back up the stack

- **A target is down.** Check [Targets](http://127.0.0.1:49123/targets) for the scrape error and run `docker compose logs --tail 50 node cadvisor`. Check service names and internal ports first.
- **The target is up but CPU panels are empty.** Inspect the unfiltered IDs in step 4. Adjust the expression for your cgroup layout. If you see only the root group, check the VM's cgroup visibility before changing permissions.
- **Grafana rejects a new password.** The environment variable initializes the first admin account. Changing it after the database exists leaves the stored password in place. Keep the volume and use Grafana's password reset procedure.

Keep a copy of the four YAML files and store the password separately. Export the dashboard JSON after editing it. For a cold backup, stop the stack during a maintenance window, snapshot both named volumes using your storage backup tool and start the stack again. Test the restore on a separate host. A plain `docker compose down` preserves named volumes. Adding `-v` removes them.

## Related Content

- [Run Prometheus with Docker and Docker Compose](/how-to-run-prometheus-with-docker-and-docker-compose/)
- [Run Grafana OSS in Docker and Docker Compose](/how-to-run-grafana-oss-in-docker-and-docker-compose/)
- [Monitor Linux servers using Node Exporter](/how-to-monitor-linux-servers-using-prometheus-node-exporter/)

## Conclusion

The next time the server slows down, start with the host CPU graph, then compare the container IDs at the same timestamp. If a graph stops abruptly, check `up` before concluding that the workload stopped.
