---
title: "Gatus Health Check Monitoring With Docker Compose"
description: "Gatus health check monitoring with Docker Compose: define YAML conditions for HTTP, TCP, ICMP, and DNS checks, run the dashboard, and wire up Slack alerts."
keywords: ["gatus", "healthcheck", "monitoring", "docker", "docker-compose", "containers", "monitoring"]
author: Eutychus Towett
type: post
date: 2022-06-09T18:44:50+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-and-configure-gatus-for-health-check-monitoring-using-docker-compose/
categories:
  - Containers
  - Monitoring
tags:
  - gatus
---
Gatus is a health dashboard that gives you the ability to monitor your services using HTTP, ICMP, TCP, and even DNS queries as well as evaluate the result of said queries by using a list of conditions on values like the status code, the response time, the certificate expiration, the body and many others. The icing on top is that each of these health checks can be paired with alerting via Slack, PagerDuty, Discord, Twilio and more.

In this guide, we will configure Gatus as a health dashboard tool using docker compose.

## Prerequisites

- Latest version of Docker installed on the system
- Latest version of docker-compose installed

## Ensure Docker and docker-compose is installed

Docker allows us to manage applications in the system as containers without worrying about OS dependencies. Ensure that docker is installed in the system. If you are on Ubuntu, checkout [How to Install and Use Docker Engine on Ubuntu 26.04 LTS](/how-to-install-and-use-docker-on-ubuntu-26-04/). For other OS systems, check docker website on how to go about it.

Docker Compose is a tool for defining and running multi-container Docker applications. With Compose, you use a YAML file to configure your application’s services. Then, with a single command, you create and start all the services from your configuration.

Docker Compose is a python application thus it can be installed as a python package using pip. Ensure that you have Latest python and pip on your system before proceeding. On an Ubuntu system, I use this command:

```sh
sudo apt install -y python3 python3-dev python3-pip
```

Then use pip to install docker-compose:

```sh
sudo pip3 install docker-compose
```

Confirm that it is installed by checking the version

```sh
$ docker-compose version

docker-compose version 1.29.2, build unknown
docker-py version: 5.0.3
CPython version: 3.10.4
OpenSSL version: OpenSSL 3.0.2 15 Mar 2022
```

## Creating Gatus configuration file

We need a config that will let Gatus know what we are monitoring. Gatus uses yaml

Create the directory where we will store our configurations:

```sh
mkdir gatus
cd gatus/
```

Save the following as `config.yaml`. Be sure to update slack url with your slack webhook.

```yml
alerting:
  slack:
    webhook-url: ""
    default-alert:
      enabled: true
      description: "Health check failed"
      send-on-resolved: true
      failure-threshold: 5
      success-threshold: 5

endpoints:
  - name: Citizix Web
    url: "https://citizix.com/health"
    interval: 30s
    conditions:
      - "[STATUS] == 200"
      - "[RESPONSE_TIME] < 1000"
    alerts:
    - type: slack
      failure-threshold: 3
      success-threshold: 2
  - name: Citizix Grafana
    url: "https://grafana.citizix.com/"
    interval: 30s
    conditions:
      - "[STATUS] == 200"
      - "[RESPONSE_TIME] < 1000"
    alerts:
    - type: slack
      failure-threshold: 3
      success-threshold: 2

storage:
  type: sqlite
  path: data.db
  ```

The `alerting` section configures alerting when monitoring thresholds are met.

Gatus supports multiple alerting providers, such as Slack and PagerDuty, and supports different alerts for each individual endpoints with configurable descriptions and thresholds. Note that if an alerting provider is not properly configured, all alerts configured with the provider’s type will be ignored. In this example we are using slack. We are defining a Slack Webhook URL and failure thresholds.

The endpoints defines a list of endpoints and parameters for the endpoints.

The storage section defines data persistence layer. The default database is sqlite but there is a postgres option. I am defining that the database should be in the current path named `data.db`.

## Running Gatus with docker

We can run the latest version of Gatus using this command:

```sh
docker run -p 8080:8080 twinproduction/gatus:latest
```

If you have a configuration file `config.yaml` like defined above, you can use it by running this command:

```sh
docker run --name gatus -p 8080:8080 \
    --mount type=bind,source="$(pwd)"/config.yaml,target=/config/config.yaml \
    twinproduction/gatus:latest
```

That will run Gatus as a docker container and expose gatus port (8080) in the OS. To access head over to http://server_ip:8080.

## Creating a docker-compose file

Docker Compose allows us to define the configurations as yaml. This makes it easy to manage the containers and to understand the various parameters.

Create `docker-compose.yaml` with this content:

```yml
version: '3.9'

services:
  app:
    image: twinproduction/gatus:latest
    restart: always
    ports:
      - 8080:8080
    volumes:
      - type: bind
        source: ./config.yaml
        target: /config/config.yaml
      - type: bind
        source: ./db
        target: /db
```

The above file will will run the latest gatus image `twinproduction/gatus:latest` and ensure that it is always restarted even if the container crashes. We are binding the port to our local system then finally binding the configuration file and the database path to the local `./db` directory.

You can then run the container using this command:

```sh
docker-compose up -d
```

The container will be started and will listen on the local port `:8080`

## (Optional) Adding Nginx virtual host to proxy traffic

It is easier to remember names than server IPs. You can opt to proxy traffic from to Gatus using nginx.

If you are using ubuntu, install nginx using this command:

```sh
sudo apt install nginx
```

Then create gatus configuration file:

```sh
sudo vim /etc/nginx/conf.g/gatus.conf
```

Add this content to the file to allow all traffic from `gatus.example.com` to the gatus port:

```cfg
server {
    listen 80;
    server_tokens off;
    server_name gatus.example.com;

    if ($host !~* ^(gatus.example.com)$) {
        return 444;
    }

    location / {
        proxy_redirect     off;
        proxy_set_header   Host $host;
        proxy_set_header   X-Real-IP $remote_addr;
        proxy_set_header   X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header   X-Forwarded-Host $server_name;
        proxy_pass http://127.0.0.1:8080;
    }
}
```

Then ensure that Nginx is started and enabled on boot:

```sh
sudo systemctl start nginx
sudo systemctl enable nginx
```

Now you can visit your site using the specified domain.

To enable ssl on your domain, check [How to Secure Nginx with Letsencrypt on Ubuntu 20.04/22.04](/how-to-secure-nginx-with-letsencrypt-on-ubuntu-20-04/ "How to Secure Nginx with Letsencrypt on Ubuntu 20.04/22.04").

## Conclusion

In this guide, we were able to set up docker and docker compose and use it to run Gatus which can be used to do health check monitor on sites.
