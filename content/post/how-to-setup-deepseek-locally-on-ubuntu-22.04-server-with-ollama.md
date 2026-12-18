---
title: "Set Up DeepSeek Locally on Ubuntu 22.04 with Ollama"
description: "DeepSeek R1 locally on Ubuntu 22.04 with Ollama and Open WebUI: self-host the LLM for privacy, pull the model, and open it in a browser for offline inference."
keywords:
  ["ai", "ubuntu", "deepseek", "ollama", "open-webui", "llm", "self-hosted"]
url: /how-to-setup-deepseek-locally-on-ubuntu-22.04-server-with-ollama/
type: post
author: Eutychus Towett
date: 2025-02-18T10:40:23+03:00
lastmod: 2026-02-01T15:57:11+00:00
categories:
  - Linux
  - AI
tags:
  - ai
  - ubuntu
  - deepseek
  - ollama
  - open-webui
---

This guide walks you through setting up **DeepSeek** locally (or on a server) on **Ubuntu 22.04** using **Ollama**. Aimed at developers, researchers, and organizations who want more control and privacy in AI-driven applications, Ollama makes it straightforward to deploy and manage large language models (LLMs) on your own hardware or within a private network.

We use **Open WebUI** to access DeepSeek in the browser. Open WebUI is an extensible, self-hosted AI chat interface that works with Ollama and can run entirely offline.

## Prerequisites

- Ubuntu 22.04 server (or desktop) up and running
- SSH access if the server is remote
- Sudo access on the server
- At least **8 GB RAM** (16 GB recommended for smoother inference)
- At least **4 CPUs**; more cores improve throughput

## Ensure server is up to date

Before proceeding, ensure your server is up to date.

```bash
sudo apt update
sudo apt upgrade -y
```

Set hostname in the server. Mine will be `ai-beast.citizix.com`.

```bash
sudo hostnamectl set-hostname ai-beast.citizix.com
```

Edit `/etc/hosts` and add the hostname to fix the name resolution for the hostname

```bash
sudo vim /etc/hosts
```

Update this line

```text
127.0.0.1 localhost ai-beast.citizix.com ai-beast
```

## Install python and git

Install python, git, pip. These are needed for ollama and `open-webui` to run.

```bash
sudo apt install python3 python3-pip git -y
```

Confirm that the versions installed are correct

```text
$ python3 --version
Python 3.12.3

$ pip3 --version
pip 24.0 from /usr/lib/python3/dist-packages/pip (python 3.12)

$ git --version
git version 2.43.0
```

## Install ollama

Use this command to install ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Then confirm installation:

```bash
ollama --version
```

Start the ollama service

```bash
sudo systemctl start ollama
```

Confirm Ollama is running:

```bash
$ sudo systemctl status ollama
● ollama.service - Ollama Service
     Loaded: loaded (/etc/systemd/system/ollama.service; enabled; preset: enabled)
     Active: active (running) since Tue 2025-02-18 08:05:43 UTC; 58s ago
   Main PID: 21515 (ollama)
      Tasks: 7 (limit: 4586)
     Memory: 30.8M (peak: 31.2M)
        CPU: 80ms
     CGroup: /system.slice/ollama.service
             └─21515 /usr/local/bin/ollama serve

Feb 18 08:05:43 ai-beast.citizix.com ollama[21515]: Couldn't find '/usr/share/ollama/.ollama/id_ed25519'. Generating new private key.
Feb 18 08:05:43 ai-beast.citizix.com ollama[21515]: Your new public key is:
Feb 18 08:05:43 ai-beast.citizix.com ollama[21515]: ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGgjIKB86+V3H5Fs8dFiOeryo5kiMCqDAySLlqFa26e5
Feb 18 08:05:43 ai-beast.citizix.com ollama[21515]: 2025/02/18 08:05:43 routes.go:1186: INFO server config env="map[CUDA_VISIBLE_DEVICES: GPU_DEVICE_ORDINAL: HIP_VISIBLE_>
Feb 18 08:05:43 ai-beast.citizix.com ollama[21515]: time=2025-02-18T08:05:43.307Z level=INFO source=images.go:432 msg="total blobs: 0"
Feb 18 08:05:43 ai-beast.citizix.com ollama[21515]: time=2025-02-18T08:05:43.308Z level=INFO source=images.go:439 msg="total unused blobs removed: 0"
Feb 18 08:05:43 ai-beast.citizix.com ollama[21515]: time=2025-02-18T08:05:43.309Z level=INFO source=routes.go:1237 msg="Listening on 127.0.0.1:11434 (version 0.5.11)"
Feb 18 08:05:43 ai-beast.citizix.com ollama[21515]: time=2025-02-18T08:05:43.316Z level=INFO source=gpu.go:217 msg="looking for compatible GPUs"
Feb 18 08:05:43 ai-beast.citizix.com ollama[21515]: time=2025-02-18T08:05:43.329Z level=INFO source=gpu.go:377 msg="no compatible GPUs were discovered"
Feb 18 08:05:43 ai-beast.citizix.com ollama[21515]: time=2025-02-18T08:05:43.329Z level=INFO source=types.go:130 msg="inference compute" id=0 library=cpu variant="" compu>
```

If you see **"no compatible GPUs were discovered"**, Ollama will use CPU for inference. That works fine for smaller models like `deepseek-r1:7b`; add a supported GPU later if you want faster inference.

Enable ollama service to start on boot.

```bash
sudo systemctl enable ollama
```

## Download deepseek model

Download and run deepseek model - `DeepSeek-R1-Distill-Qwen-7B`

```bash
ollama run deepseek-r1:7b
```

Exit the prompt with `Ctrl+d`

List available models

```bash
ollama list
```

Example output:

```text
$ ollama list

NAME              ID              SIZE      MODIFIED
deepseek-r1:7b    0a8c26691023    4.7 GB    27 minutes ago
```

For more DeepSeek and other models, see the [Ollama library](https://ollama.com/library/deepseek-r1).

## Set up open web ui for deepseek

Open Web UI is python based. That means we will need a python environment to set it up. We will use virtualenv.

First install python virtualenv package

```bash
sudo apt install python3-venv -y
```

Then create a virtualenv in the path `~/open-webui-venv` that we can use

```bash
python3 -m venv ~/open-webui-venv
```

Finally activate the virtualenv

```bash
source ~/open-webui-venv/bin/activate
```

Install Open WebUI

```bash
pip install open-webui
```

Start Open WebUI

```bash
open-webui serve
```

This starts the Open WebUI service. It is available at `http://localhost:8080` or `http://<server-ip>:8080`. If you access it from another machine, ensure port 8080 is allowed (e.g. `sudo ufw allow 8080/tcp && sudo ufw reload`).

## Accessing Open Web UI

Once set up, you can load the UI in the browser. After the welcome screen, please proceed to do the following:

- Create the admin account when prompted
- Select the model you installed (e.g. `deepseek-r1:7b`) from the dropdown
- Start interacting with DeepSeek

## Running Open WebUI persistently

The `open-webui serve` process stops when you close the terminal. To keep it running after logout, run it in the background or under a process manager. Example with `nohup`:

```bash
nohup open-webui serve > ~/open-webui.log 2>&1 &
```

For a proper always-on setup, use a [systemd user service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html) or install Open WebUI via Docker; see the [Open WebUI docs](https://docs.openwebui.com/) for options.

## Verifying the setup

- **Ollama**: `curl http://127.0.0.1:11434/api/tags` should return JSON listing your models.
- **Open WebUI**: Open `http://localhost:8080` (or your server IP:8080), sign in, pick `deepseek-r1:7b`, and send a test message.

## Summary

You now have DeepSeek running locally with Ollama and a web interface via Open WebUI. You can add more models with `ollama run <model>` and manage them from the same UI.
