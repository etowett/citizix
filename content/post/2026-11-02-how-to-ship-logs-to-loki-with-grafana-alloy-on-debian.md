---
title: "How to Ship Logs to Loki With Grafana Alloy on Debian 12/13"
description: "Install Grafana Alloy, Loki and Grafana on Debian 12/13 from the Grafana APT repo, ship /var/log files and the systemd journal, and migrate off EOL Promtail."
author: Eutychus Towett
type: post
url: /how-to-ship-logs-to-loki-with-grafana-alloy-on-debian/
date: 2026-11-02T11:52:06+00:00
categories:
  - Logging
  - Monitoring
tags:
  - grafana-alloy
  - loki
  - grafana
  - logging
  - debian
  - observability
draft: false
---

**Grafana Alloy** is the agent Grafana Labs now recommends for shipping logs to **Grafana Loki**. It replaces Promtail, which reached end of life on March 2, 2026 and no longer receives updates or security fixes. In this guide you will install Loki, Grafana and Alloy on **Debian 12 (bookworm) or Debian 13 (trixie)** from the official Grafana APT repository, ship both plain log files under `/var/log` and the **systemd journal** to Loki, and query them in Grafana. If you already run Promtail, the last section shows how to convert its config to Alloy in one command.

The versions used here are Loki 3.7, Alloy 1.21 and Grafana 13. The APT repository always installs the latest release, so check your version numbers against the [Loki](https://grafana.com/docs/loki/latest/) and [Alloy](https://grafana.com/docs/alloy/latest/) docs if your output looks different.

## How the pieces fit together

- **Loki** stores logs. It indexes only a small set of labels per log stream (such as `job`, `host`, `unit`), not the log text, which keeps it cheap to run.
- **Alloy** runs on every machine you want logs from. It finds log sources, attaches labels, and pushes the lines to Loki's HTTP API.
- **Grafana** is the UI. You add Loki as a data source and query logs with LogQL.

In this guide all three run on one Debian server. To collect logs from more servers, install only Alloy on each of them and point it at the Loki server.

## Prerequisites

- A Debian 12 or 13 server with `sudo` access.
- Ports `3000` (Grafana) and `3100` (Loki) reachable where needed. Loki has no authentication in this setup, so do not expose port `3100` to the internet.

Update the system first:

```bash
sudo apt update
sudo apt upgrade -y
```

## Step 1: Add the Grafana APT repository

Loki, Alloy and Grafana are all published to the same repository at `apt.grafana.com`. Add its signing key and source list:

```bash
sudo apt install -y wget
sudo mkdir -p /etc/apt/keyrings
sudo wget -O /etc/apt/keyrings/grafana.asc https://apt.grafana.com/gpg-full.key
sudo chmod 644 /etc/apt/keyrings/grafana.asc
echo "deb [signed-by=/etc/apt/keyrings/grafana.asc] https://apt.grafana.com stable main" \
  | sudo tee /etc/apt/sources.list.d/grafana.list
sudo apt update
```

The `signed-by=` option ties the key to this one repository. Older guides use `apt-key add`, which is deprecated and has been removed from current APT.

## Step 2: Install and configure Loki

```bash
sudo apt install -y loki
```

The package creates a `loki` system user, installs a systemd unit, and writes a default config to `/etc/loki/config.yml`. That default stores data under `/tmp/loki`, which is wiped on reboot, so replace it with a config that keeps data under `/var/lib/loki`:

```bash
sudo mkdir -p /var/lib/loki
sudo chown -R loki: /var/lib/loki
```

```bash
sudo tee /etc/loki/config.yml <<'EOF'
auth_enabled: false

server:
  http_listen_port: 3100
  grpc_listen_port: 9096

common:
  instance_addr: 127.0.0.1
  path_prefix: /var/lib/loki
  storage:
    filesystem:
      chunks_directory: /var/lib/loki/chunks
      rules_directory: /var/lib/loki/rules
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
  working_directory: /var/lib/loki/compactor
  retention_enabled: true
  delete_request_store: filesystem

analytics:
  reporting_enabled: false
EOF
```

A few notes on this config:

- `store: tsdb` with `schema: v13` is the schema Loki 3.x expects. The older `boltdb-shipper` and `v11`/`v12` schemas you will see in older guides still load, but they do not support newer features such as structured metadata.
- `retention_period: 744h` (31 days) plus `retention_enabled: true` on the compactor makes Loki delete logs older than a month. Without it Loki keeps everything forever and the disk fills up.
- `analytics.reporting_enabled: false` turns off the anonymous usage report Loki sends to Grafana Labs by default.

Check the config, then restart Loki and enable it at boot:

```bash
sudo -u loki loki -config.file=/etc/loki/config.yml -verify-config
sudo systemctl restart loki
sudo systemctl enable loki
```

The first command should print `msg="config is valid"`. Loki takes about 15 seconds to become ready after it starts:

```bash
curl -s http://127.0.0.1:3100/ready
```

```text
ready
```

## Step 3: Install Grafana

```bash
sudo apt install -y grafana
sudo systemctl enable --now grafana-server
```

Grafana listens on port `3000`. If you use `ufw`, allow it:

```bash
sudo ufw allow 3000/tcp
```

Open `http://<server-ip>:3000` and log in with `admin` / `admin`. Grafana asks you to change the password on first login.

## Step 4: Install Grafana Alloy

```bash
sudo apt install -y alloy
```

The package:

- creates an `alloy` system user and adds it to the `adm` and `systemd-journal` groups, so it can read `/var/log/*.log` and the journal without running as root;
- installs a systemd unit that reads its config from `/etc/alloy/config.alloy`, and extra flags from `/etc/default/alloy`;
- keeps its state (such as how far it has read each file) in `/var/lib/alloy/data`.

## Step 5: Configure Alloy to ship logs

Alloy configs are written in Alloy's own syntax: a set of named **components**, each wired to the next. The config below has three parts:

1. `local.file_match` + `loki.source.file` tail every `*.log` file under `/var/log`.
2. `loki.source.journal` reads the systemd journal. `loki.relabel` keeps the systemd unit and the log priority as labels, because Alloy drops the raw `__journal_*` fields otherwise.
3. `loki.write` sends everything to Loki.

Replace the sample config the package installs:

```bash
sudo tee /etc/alloy/config.alloy <<'EOF'
// Ship plain-text log files under /var/log
local.file_match "varlogs" {
  path_targets = [{
    __path__ = "/var/log/*.log",
    job      = "varlogs",
    host     = constants.hostname,
  }]
}

loki.source.file "varlogs" {
  targets    = local.file_match.varlogs.targets
  forward_to = [loki.write.local.receiver]
}

// Ship the systemd journal, keeping the unit name as a label
loki.relabel "journal" {
  forward_to = []

  rule {
    source_labels = ["__journal__systemd_unit"]
    target_label  = "unit"
  }
  rule {
    source_labels = ["__journal_priority_keyword"]
    target_label  = "level"
  }
}

loki.source.journal "read" {
  max_age       = "12h"
  relabel_rules = loki.relabel.journal.rules
  labels        = {job = "systemd-journal", host = constants.hostname}
  forward_to    = [loki.write.local.receiver]
}

// Where the logs go
loki.write "local" {
  endpoint {
    url = "http://127.0.0.1:3100/loki/api/v1/push"
  }
}
EOF
```

Check the syntax, then restart Alloy:

```bash
sudo alloy fmt /etc/alloy/config.alloy > /dev/null && echo "config OK"
sudo systemctl restart alloy
sudo systemctl enable alloy
sudo systemctl status alloy --no-pager
```

`alloy fmt` needs `sudo` because `/etc/alloy` is only readable by root and the `alloy` group. It exits non-zero and prints the line number if the config has a syntax error. After later edits you can apply changes without a restart with `sudo systemctl reload alloy`.

On a remote server, change the `loki.write` URL to your Loki server, for example `http://10.0.0.5:3100/loki/api/v1/push`.

### Optional: open the Alloy UI

Alloy has a built-in web UI on port `12345` that shows every component, its health, and the data flowing between them. It only listens on `127.0.0.1` by default. To reach it from another machine, set `CUSTOM_ARGS` in `/etc/default/alloy`:

```bash
CUSTOM_ARGS="--server.http.listen-addr=0.0.0.0:12345"
```

Then restart Alloy with `sudo systemctl restart alloy` and open `http://<server-ip>:12345`. Restrict the port with a firewall: the UI has no login.

## Step 6: Add Loki to Grafana and query your logs

1. In Grafana, go to **Connections** → **Data sources** → **Add data source** and pick **Loki**.
2. Set the URL to `http://127.0.0.1:3100` (Loki runs on the same host, over plain HTTP).
3. Click **Save & test**. Grafana should report that it connected to Loki.

Go to **Explore**, pick the Loki data source, switch the query editor to **Code**, and try these LogQL queries:

```text
{job="varlogs"}
{job="systemd-journal", unit="ssh.service"}
{job="systemd-journal", level="error"} |= "failed"
```

The first shows lines from `/var/log/*.log`, the second shows SSH daemon logs from the journal, and the third shows journal errors containing the word "failed". To check from the shell instead, query Loki's API directly:

```bash
curl -sG http://127.0.0.1:3100/loki/api/v1/query_range \
  --data-urlencode 'query={job="varlogs"}' \
  --data-urlencode 'limit=5'
```

## Migrating from Promtail

If a server already runs Promtail, Alloy can convert its config for you:

```bash
sudo alloy convert --source-format=promtail \
  --output=/etc/alloy/config.alloy /etc/promtail/config.yaml
```

For a simple Promtail config that tails `/var/log/*log`, the output looks like this:

```text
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
	legacy_positions_file = "/data/promtail/positions.yaml"
}

loki.write "default" {
	endpoint {
		url = "http://127.0.0.1:3100/loki/api/v1/push"
	}
	external_labels = {}
}
```

`legacy_positions_file` makes Alloy start from where Promtail stopped reading, so the switch does not ship duplicate lines. Review the output, then swap the services:

```bash
sudo systemctl disable --now promtail
sudo systemctl restart alloy
```

Promtail's own metrics have different names from Alloy's, so update any dashboards or alerts that watched Promtail. See the [official Promtail migration guide](https://grafana.com/docs/alloy/latest/set-up/migrate/from-promtail/) for the conversion's limits.

## Troubleshooting

- **No logs from a file:** the `alloy` user must be able to read it. Files in `/var/log` owned by `root:adm` work out of the box; for other files, add `alloy` to the owning group, or adjust permissions.
- **No journal logs:** run `sudo journalctl -u alloy -n 50` and look for permission errors from `loki.source.journal`. The `alloy` user needs to be in the `systemd-journal` group (`id alloy`).
- **A flood of old logs on first start:** `max_age = "12h"` on the journal source limits how far back Alloy reads the journal the first time it runs. Raise it if you want more history.

## Conclusion

You installed Loki, Grafana and Grafana Alloy from the Grafana APT repository on Debian, set Loki up with the current TSDB schema and a 31-day retention, and configured Alloy to ship both `/var/log` files and the systemd journal. You also saw how to convert an existing Promtail config. To collect logs from more servers, install Alloy on each one with the same config and point `loki.write` at this Loki server.

## Related content

- [How to Setup Promtail, Grafana and Loki for Free Log Management in Debian 11/12](/how-to-setup-promtail-grafana-and-loki-for-free-log-management-in-debian-11/): the Promtail version of this guide
- [How to Export Kubernetes Logs to Grafana Loki with Helm](/how-to-export-kubernetes-logs-to-grafana-loki/): run Alloy as a DaemonSet in Kubernetes
- [How to Run Grafana Loki with Docker and Docker Compose](/how-to-run-grafana-loki-with-docker-and-docker-compose/)
