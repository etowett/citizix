---
title: How to Install and set up PHP and Nginx (LEMP) on Debian 11
description: "PHP and Nginx (LEMP) on Debian 11: install PHP and the Nginx web server, then configure a virtual host to serve a PHP info page for a working LEMP stack."
author: Eutychus Towett
type: post
date: 2021-12-11T13:22:49+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-and-set-up-php-and-nginx-lemp-on-debian-11/
categories:
  - Linux
  - Open Source
tags:
  - debian
  - nginx

---
In this guide we are going to install and set up PHP and Nginx in Debian 11. We will also set up a virtual host to serve a simple php info page.

Related content:

- [Install Nginx and Configure Virtual Host in Ubuntu 20.04](/install-nginx-and-configure-virtual-host-in-ubuntu-20-04/)

PHP is a general-purpose scripting language geared towards web development. It is one of the popular programming languages for the web. Popular tools such as WordPress are coded using php. Big companies like Facebook also uses php heavily.

Nginx is a web server that can also be used as a reverse proxy, load balancer, mail proxy and HTTP cache. It started out as a web server designed for maximum performance and stability. Nginx has grown in popularity since its release due to its light-weight resource utilization and its ability to scale easily on minimal hardware. Nginx excels at serving static content quickly and is designed to pass dynamic requests off to other software that is better suited for those purposes.

#### Related Content

  * [How to Install Apache PHP 7.4 (LAMP) stack on Rocky Linux/Centos 8](/install-apache-php-7-4-lamp-stack-on-centos-8/ "https://citizix.com/install-apache-php-7-4-lamp-stack-on-centos-8/")

## Table of Content

  1. Ensuring that the server is up to date
  2. Installing PHP on Debian 11
  3. Installing Nginx on Debian 11
  4. Installing php-fpm in Debian 11
  5. Creating a simple site and configuring virtual host
  6. Testing the configuration

### 1. Ensuring that the server is up to date

Before proceeding, it is always a good practice to ensure that the server is up to date. Use these commands to achieve this

```sh
sudo apt update
sudo apt upgrade -y
```

### 2. Installing PHP on Debian 11

PHP is available in the default Debian 11 repos. The latest version of PHP as of writting this blog is PHP 7.4. 

Install PHP and some common packages using this command:

```sh
sudo apt install -y \
    php \
    php-common \
    php-cli
```

Check the installed version of PHP

```sh
$ apt-cache policy php
php:
  Installed: 2:7.4+76
  Candidate: 2:7.4+76
  Version table:
 *** 2:7.4+76 500
        500 http://cdn-aws.deb.debian.org/debian bullseye/main amd64 Packages
        100 /var/lib/dpkg/status
```

Check the installed php version using this command:

```sh
$ php -v
PHP 7.4.25 (cli) (built: Oct 23 2021 21:53:50) ( NTS )
Copyright (c) The PHP Group
Zend Engine v3.4.0, Copyright (c) Zend Technologies
    with Zend OPcache v7.4.25, Copyright (c), by Zend Technologies
```

### 3. Installing Nginx on Debian 11

We will use Nginx to serve the PHP content. Nginx, as a stable high-performance web server and with a very low consumption of resources, is the perfect match for PHP-FPM. Nginx has an asynchronous architecture that is much more scalable, based on events.

Nginx is available in the default Debian 11 repos. Install it using this command:

```sh
sudo apt install -y nginx
```

Confirm the installed nginx

```sh
$ apt-cache policy nginx
nginx:
  Installed: 1.18.0-6.1
  Candidate: 1.18.0-6.1
  Version table:
 *** 1.18.0-6.1 500
        500 http://cdn-aws.deb.debian.org/debian bullseye/main amd64 Packages
        100 /var/lib/dpkg/status
```

### 4. Installing PHP FPM in Debian 11

PHP-FPM (an acronym of FastCGI Process Manager) is a hugely-popular alternative PHP (Hypertext Processor) FastCGI implementation. PHP-FPM is the most popular alternative implementation of PHP FastCGI. It has additional features which are really useful for high-traffic websites. When using Nginx with PHP-FPM, performance at the level of memory consumption is improved.

PHP runs as a separated service when using PHP-FPM. By using this PHP version as language interpreter, requests are processed through a TCP/IP socket; so that the Nginx web server only handles the HTTP requests and PHP-FPM interprets the PHP code. The fact of having two separate services is key for increasing efficiency.

Install php-fpm using this command:

```sh
sudo apt install -y php-fpm
```

The service will be started by default. Check its status using this command:

```sh
$ sudo systemctl status php7.4-fpm
● php7.4-fpm.service - The PHP 7.4 FastCGI Process Manager
     Loaded: loaded (/lib/systemd/system/php7.4-fpm.service; enabled; vendor preset: enabled)
     Active: active (running) since Sat 2021-12-11 12:39:08 UTC; 58s ago
       Docs: man:php-fpm7.4(8)
    Process: 1597314 ExecStartPost=/usr/lib/php/php-fpm-socket-helper install /run/php/php-fpm.sock /etc/php/7.4/fpm/pool.d/www.conf 74 (code=exited, status=0/SUCCESS)
   Main PID: 1597311 (php-fpm7.4)
     Status: "Processes active: 0, idle: 2, Requests: 0, slow: 0, Traffic: 0req/sec"
      Tasks: 3 (limit: 4626)
     Memory: 9.2M
        CPU: 48ms
     CGroup: /system.slice/php7.4-fpm.service
             ├─1597311 php-fpm: master process (/etc/php/7.4/fpm/php-fpm.conf)
             ├─1597312 php-fpm: pool www
             └─1597313 php-fpm: pool www

Dec 11 12:39:08 ip-10-2-40-122 systemd[1]: Starting The PHP 7.4 FastCGI Process Manager...
Dec 11 12:39:08 ip-10-2-40-122 systemd[1]: Started The PHP 7.4 FastCGI Process Manager.
```

### 5. Creating a simple site and configuring virtual host

Nginx allows you to serve multiple sites using virtual hosts. The concept of virtual hosts allows more than one Web site on one system or Web server. The servers are differentiated by their host name. Visitors to the Web site are routed by host name or IP address to the correct virtual host. Virtual hosting allows companies sharing one server to each have their own domain names.

In this example, we will use the domain site1.citizix.com for the virtual host but be free to use the domain of your choice. Please note that the DNS for the domainto be used should already be configured to point to the IP address of the server. Confirm that with:

```sh
dig -t A site1.citizix.com
```

#### Creating a directory and adding sample content

The default page of nginx is configured as a default virtual host serving content from /var/www/html. It’s a best practice to create the directory of your site in the /var/www directory since its a best practice to serve from there.

Lets create a directory for our site with the following command:

```sh
sudo mkdir /var/www/site1.citizix.com
```

Lets create a simple `index.php` page to serve from our site. You will require vim installed for this to work, if not use this command:

```sh
sudo apt install -y vim
```

Edit the file:

```sh
sudo vim /var/www/site1.citizix.com/index.php
```

Add content to the file:

```php
<?php phpinfo(); ?>
```

#### Creating virtual host (Server blocks)

An Nginx server blocks can be used to encapsulate configuration details and host more than one domain on a single server. We are going to create a virtual host for our site (

site1.citizix.com).

Nginx virtual hosts configurations are stored in the directory `/etc/nginx/conf.d/`. Lets create a config for our site:

```sh
sudo vim /etc/nginx/conf.d/site1.citizix.com.conf
```

Add the following content

```conf
server {
    listen 80;
    server_tokens off;
    client_max_body_size 100M;
    server_name site1.citizix.com;

    access_log /var/log/nginx/site1.citizix.com.log;
    error_log  /var/log/nginx/site1.citizix.com.log;

    root /var/www/site1.citizix.com;
    index index.php;

    if ($host !~* ^(site1.citizix.com)$) {
        return 444;
    }

    location / {
        proxy_read_timeout 600;
        proxy_connect_timeout 600;
        proxy_send_timeout 600;
        try_files $uri $uri/ /index.php?$args;
    }

    location ~ \.php$ {
        fastcgi_index index.php;
        include /etc/nginx/fastcgi_params;
        fastcgi_pass unix:/run/php/php-fpm.sock;
        fastcgi_param SCRIPT_FILENAME $document_root$fastcgi_script_name;
    }
}
```

Let us restart the nginx and php-fpm service for the configuration to apply

```sh
sudo systemctl restart php7.4-fpm
sudo systemctl restart nginx
```

### 6. Testing the configuration

To test the configuration, open your browser and load the domain you set up. In my case it is http://site1.citizix.com. You should see the php info page.

If you haven’t yet configured your DNS settings or simply do not want the site to go live yet, you can modify your computer’s hosts file. To do this, use the following command in your local computer’s CLI

```sh
sudo vim /etc/hosts
```

Then, add the IP address of your actual server followed by the domain name you are configuring, for example:

```sh
# Virtual Hosts Local Test
10.2.11.11 site1.citizix.com
```

Now you should be able to save the file and access it from within a web browser.

## Conclusion {#summary}

Nginx virtual hosts or `server` blocks are a great way to add additional websites to the same origin server. The number of configuration possibilities for a given site are nearly endless when you start modifying the virtual host configuration file to suit your the specific needs of your site.

In this guide we learnt how to set up a virtual host to serve php content in Debian 11.
