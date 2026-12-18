---
title: Install Nginx and Configure Virtual Host in Ubuntu 20.04
description: "Install Nginx on Ubuntu 20.04: update apt, configure the UFW firewall, manage the systemd service, and set up a virtual host server block to host a static site."
keywords:
  - install nginx ubuntu 20.04
  - nginx virtual host
  - nginx server block
  - ufw nginx firewall
  - nginx static site
author: Eutychus Towett
type: post
date: 2021-08-24T13:19:30+00:00
lastmod: 2026-07-28T09:46:24+00:00
url: /install-nginx-and-configure-virtual-host-in-ubuntu-20-04/

categories:
  - Linux
tags:
  - linux
  - nginx
  - ubuntu
---
Nginx is one of the most popular web servers. It is used as a web server in the popular LEMP stack, being the E in the acronym. It is a web server that can also be used as a reverse proxy, load balancer, mail proxy and HTTP cache.

In this guide, we will explore how to use Nginx in Ubuntu 20.04, i.e. installing Nginx and configuring it to serve a virtual site.

> **Note:** Ubuntu 20.04 LTS (Focal Fossa) reached the end of its standard five-year support on 31 May 2025. The steps below still work, but for new deployments prefer a supported release such as Ubuntu 24.04 LTS (Noble Numbat); the upgrade path is sequential (20.04 → 22.04 → 24.04). If you must stay on 20.04, keep it patched with Ubuntu Pro (ESM).

## Installing Nginx

update our local package index so that we have access to the most recent package listings

```sh
sudo apt update
```

Install nginx

```sh
sudo apt install nginx
```

## Update firewall

List available ufw apps:

```sh
sudo ufw app list
```

Sample output:

```sh
$ sudo ufw app list

    Available applications:
      Nginx Full
      Nginx HTTP
      Nginx HTTPS
      OpenSSH
```

The listed Nginx profiles:

- `Nginx Full` - Both http - 80 and https - 443
- `Nginx HTTP` - only http traffic 80
- `Nginx HTTPS` - Only https traffic 443 - TLS/SSL encrypted traffic

Enable the profile you want - both http and https in our case:

```sh
sudo ufw allow 'Nginx Full'
```

Verify the change

```sh
sudo ufw status
```

The above command will output which traffic is allowed.

## Configuring nginx

Check installed version

```sh
sudo apt list --installed | grep nginx
```

Check systemd service

```sh
sudo systemctl status nginx
```

You should see this output showing that nginx is running

```sh
● nginx.service - A high performance web server and a reverse proxy server
     Loaded: loaded (/lib/systemd/system/nginx.service; enabled; vendor preset: enabled)
     Active: active (running) since Fri 2021-07-30 14:07:33 UTC; 2min 42s ago
       Docs: man:nginx(8)
   Main PID: 4684 (nginx)
      Tasks: 5 (limit: 9257)
     CGroup: /system.slice/nginx.service
             ├─4684 nginx: master process /usr/sbin/nginx -g daemon on; master_process on;
             ├─4685 nginx: worker process
             ├─4686 nginx: worker process
             ├─4687 nginx: worker process
             └─4688 nginx: worker process

Jul 30 14:07:33 frhb64566ds systemd[1]: Starting A high performance web server and a reverse proxy server...
Jul 30 14:07:33 frhb64566ds systemd[1]: Started A high performance web server and a reverse proxy server.
```

To ensure that the nginx service is always running even after reboots, use this systemnd command to enable:

```sh
sudo systemctl enable nginx
```

You can use these other systemd commands to manage nginx:

```sh
# To start the service
sudo systemctl start nginx

# To restart the service
sudo systemctl restart nginx

# To reload the service config
sudo systemctl reload nginx

# To stop the service
sudo systemctl stop nginx

# To disable the service (do not start on boot)
sudo systemctl disable nginx
```

To confirm that nginx is actually running and is reachable, use this command:

```sh
curl http://server_ip/
```

where `server_ip` is the ip of your server. If by any reason you do not know the public ip of your server use this to check:

```sh
curl -4 https://icanhazip.com
```

Then:

```sh
curl http://178.170.10.54/
```

You should get default nginx page.

## Serving simple static page nginx

Lets take a look at an example to serve static page with nginx. Static page is HTML and CSS that doesn't need any server side rendering. We are going to use the example domain `your.domain.com` in our case.

Steps:

- Create the directory to store our static content (we will use `/var/www/your.domain.com`)

```sh
sudo mkdir -p /var/www/your.domain.com
```

- Ensure the created directory is accessible by the current user

```sh
sudo chown -R ${USER}:${USER} /var/www/your.domain.com

sudo chmod -R 755 /var/www/your.domain.com
```

- Add a sample file to the directory (`/var/www/your.domain.com/index.html`)

```sh
cat > /var/www/your.domain.com/index.html <<EOF

<html>
<head>
<title>Hola from your.domain.com!</title>
</head>
<body>
<h1>Hey!</h1>
<p>Our site <i>your.domain.com</i> is working as expected.</p>
</body>
</html>
EOF
```

- Create nginx configuration in the directory `/etc/nginx/conf.d` where nginx searches for configs to include when serving. We will create the file `/etc/nginx/conf.d/your.domain.com.conf` with the required content. Use this command:

```sh
sudo tee /etc/nginx/conf.d/your.domain.com.conf > /dev/null <<'EOF'
server {
    listen 80;
    server_name your.domain.com;

    root /var/www/your.domain.com;
    index index.html index.htm;

    location / {
        try_files $uri $uri/ =404;
    }
}
EOF
```

> Writing under `/etc/nginx` needs root, so we pipe the heredoc through `sudo tee`. The single-quoted `<<'EOF'` is important: it stops the shell from expanding Nginx variables like `$uri`, which would otherwise leave you with a broken `try_files / =404;`.

- Test to make sure that there are no syntax errors in any of the nginx files

```sh
sudo nginx -t
```

- If there are no errors, restart nginx to reload config

```sh
sudo systemctl restart nginx
```

- To ensure that your domain can reach the server, edit your DNS config to ensure that A records of the site `your.domain.com` is pointing to the server IP.

Your site should now be up and running. Confirm by visiting `http://your.domain.com`

Once the site resolves over HTTP, the next step is to secure it with a free TLS certificate. See [How to secure Nginx with Let's Encrypt on Ubuntu](/how-to-secure-nginx-with-letsencrypt-on-ubuntu-20-04/) to add HTTPS.

## Important Nginx Files and Directories

- `/var/www/html`: This is the web content directory. This contains the default page content in the file `index.nginx-debian.html`. That page is rendered when no specifix server host is defined.

- `/etc/nginx`: This contains all nginx configuration files.

- `/etc/nginx/nginx.conf`: This is the main global nginx configuration file

- `/etc/nginx/sites-available/`: The directory where per-site server blocks can be stored. Nginx will not use the configuration files found in this directory unless they are linked to the `sites-enabled` directory. Typically, all server block configuration is done in this directory, and then enabled by linking to the other directory.

- `/etc/nginx/sites-enabled/`: The directory where enabled per-site server blocks are stored. Typically, these are created by linking to configuration files found in the sites-available directory.

- `/etc/nginx/snippets`: This directory contains configuration fragments that can be included elsewhere in the Nginx configuration. Potentially repeatable configuration segments are good candidates for refactoring into snippets.

- `/var/log/nginx/access.log`: Every request to your web server is recorded in this log file unless Nginx is configured to do otherwise.

- `/var/log/nginx/error.log`: Any Nginx errors will be recorded in this log.

## Related articles

- [How to secure Nginx with Let's Encrypt on Ubuntu](/how-to-secure-nginx-with-letsencrypt-on-ubuntu-20-04/)
- [How to install and set up Nginx as a proxy](/how-to-install-and-set-up-nginx-as-a-proxy-opensuse-leap-15-3/)
- [How to set up a Django application with Postgres, Nginx and Gunicorn](/how-to-set-up-django-application-with-postgres-nginx-and-gunicorn-on-rocky-linux-alma-linux-9/)
