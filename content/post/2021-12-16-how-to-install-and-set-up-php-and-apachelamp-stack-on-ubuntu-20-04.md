---
title: "Install PHP and Apache (LAMP Stack) on Ubuntu 20.04"
description: "Install PHP 7.4 and Apache (LAMP stack) on Ubuntu 20.04, then create and enable an Apache virtual host to serve PHP content and test it with a phpinfo page."
author: Eutychus Towett
type: post
date: 2021-12-16T18:41:03+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-and-set-up-php-and-apachelamp-stack-on-ubuntu-20-04/
categories:
  - Linux
tags:
  - apache
  - php
  - ubuntu

---
In this guide we are going to Install and set up Apache virtual host to serve PHP content on a Ubuntu 20.04 system.

The Apache HTTP Server(Apache), is one of the most popular free and open-source cross-platform web server software, released under the terms of Apache License 2.0. Apache is popular as part of the LAMP setup, being the A in the Acronym. The apache server functionality can be extended with the many available modules.

PHP is a general-purpose scripting language geared towards web development. It is one of the popular programming languages for the web. Popular tools such as WordPress are coded using php. Big companies like Facebook also uses php heavily.

#### Related Content:

  * [How to install and set up PHP and Apache(LAMP stack) on Ubuntu 22.04](/how-to-install-and-set-up-php-and-apachelamp-stack-on-ubuntu-22-04/)
  * [How to install and set up PHP and Apache(LAMP stack) on OpenSUSE Leap 15.3](/how-to-install-and-set-up-php-and-apachelamp-stack-on-opensuse-leap-15-3/)
  * [How to Install Apache PHP 7.4 (LAMP) stack on Rocky Linux/Centos 8](/install-apache-php-7-4-lamp-stack-on-centos-8/)
  * [How to Install and set up PHP and Nginx (LEMP) on OpenSUSE Leap 15.3](/how-to-install-and-set-up-php-and-nginx-lemp-on-opensuse-leap-15-3/)
  * [How to Install and set up PHP and Nginx (LEMP) on Ubuntu 22.04](/how-to-install-and-set-up-php-and-nginx-lemp-on-ubuntu-22-04/)
  * [How to install and set up PHP and Apache(LAMP stack) on Debian 11](/how-to-install-and-set-up-php-and-apachelamp-stack-on-debian-11/)
  * [How to Install and set up PHP and Nginx (LEMP) on Debian 11](/how-to-install-and-set-up-php-and-nginx-lemp-on-debian-11/)
  * [How to Install and set up PHP and Nginx (LEMP) on Rocky Linux/Alma Linux 8](/how-to-install-and-set-up-php-and-nginx-lemp-on-rocky-linux-alma-linux-8/)

## Prerequisites

To follow along this guide, please ensure you have the following:

  * An uodated Ubuntu 20.04 server
  * Root access to the server or User with sudo access
  * Internet access

## Table of Content

  1. Ensuring that the server is up to date
  2. Installing PHP on Ubuntu 20.04
  3. Installing Apache on Ubuntu 20.04
  4. Configuring virtual host

### 1. Ensuring that the server is up to date

Before proceeding, it is always a good practice to ensure that the server is up to date. Use these commands to achieve this

```sh
sudo apt update
sudo apt upgrade -y
```

### 2. Installing PHP on Ubuntu 20.04

PHP is available in the default Ubuntu 20.04 repos. The latest version of PHP as of writing this blog is PHP 7.4.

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
  Installed: 2:7.4+75
  Candidate: 2:7.4+75
  Version table:
 *** 2:7.4+75 500
        500 http://us-west-2.ec2.archive.ubuntu.com/ubuntu focal/main amd64 Packages
        100 /var/lib/dpkg/status
```

Check the installed php version using this command:

```sh
$ php -v
PHP 7.4.3 (cli) (built: Nov 25 2021 23:16:22) ( NTS )
Copyright (c) The PHP Group
Zend Engine v3.4.0, Copyright (c) Zend Technologies
    with Zend OPcache v7.4.3, Copyright (c), by Zend Technologies
```

### 3. Installing apache on Ubuntu 20.04

Apache packages are available in the default Ubuntu 20.04 repositories as `apache2`. Install it using this command:

```sh
sudo apt install -y apache2
```

Confirm the installed packages using this command:

```sh
$ apt-cache policy apache2
apache2:
  Installed: 2.4.41-4ubuntu3.8
  Candidate: 2.4.41-4ubuntu3.8
  Version table:
 *** 2.4.41-4ubuntu3.8 500
        500 http://us-west-2.ec2.archive.ubuntu.com/ubuntu focal-updates/main amd64 Packages
        100 /var/lib/dpkg/status
     2.4.41-4ubuntu3.6 500
        500 http://security.ubuntu.com/ubuntu focal-security/main amd64 Packages
     2.4.41-4ubuntu3 500
        500 http://us-west-2.ec2.archive.ubuntu.com/ubuntu focal/main amd64 Packages
```

The service will be started by default. Check the status using this command:

```sh
$ sudo systemctl status apache2
● apache2.service - The Apache HTTP Server
     Loaded: loaded (/lib/systemd/system/apache2.service; enabled; vendor preset: enabled)
     Active: active (running) since Thu 2021-12-16 18:36:59 UTC; 1min 8s ago
       Docs: https://httpd.apache.org/docs/2.4/
   Main PID: 33818 (apache2)
      Tasks: 6 (limit: 4631)
     Memory: 10.3M
     CGroup: /system.slice/apache2.service
             ├─33818 /usr/sbin/apache2 -k start
             ├─33821 /usr/sbin/apache2 -k start
             ├─33822 /usr/sbin/apache2 -k start
             ├─33823 /usr/sbin/apache2 -k start
             ├─33824 /usr/sbin/apache2 -k start
             └─33825 /usr/sbin/apache2 -k start

Dec 16 18:36:59 ip-10-2-40-129 systemd[1]: Starting The Apache HTTP Server...
Dec 16 18:36:59 ip-10-2-40-129 systemd[1]: Started The Apache HTTP Server.
```

To enable the service on boot, use this command

```sh
sudo systemctl enable apache2
```

To confirm that Apache is installed and working fine, please visit the server’s IP address in the browser (http://server_ip). If you don’t know the server IP, get it using this command in your terminal:

```sh
curl -4 icanhazip.com
```

If all is well, you should see the&nbsp;****Apache2 Ubuntu Default Page****.

### 4. Configuring virtual hosts

With Apache, it is possible to host multiple sites on the same server where the Apache is running. This can always be achieved using multiple domains each representing a site that the server is hosting.

Apache virtual hosts are similar to Nginx server blocks. Each virtual host will have configuration details for a single host. You can have as many virtual hosts as you want.

In this example, we will use the domain `site1.citizix.com` for the virtual host but be free to use the domain of your choice. Please note that the DNS for the domain to be used should already be configured to point to the IP address of the server.  
Confirm that with:

```sh
dig -t A site1.citizix.com
```

#### Creating directory and sample content

The default page of apache is configured as a default virtual host serving content from /`var/www/html`. It’s a best practice to create the directory of your site in the `/var/www` directory since its a best practice to serve from there.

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

Finally, lets make sure that the`$USER` user owns the site directory:

```sh
sudo chown -R $USER:$GROUP /var/www/site1.citizix.com
```

### Creating virtual host

Apache Virtual host files specifies the configuration of each sites and tell the Apache web server how to respond to various domain requests.

The Apache configurations will be stored in the directory `/etc/httpd/conf.d/`. Lets create a config for our site:

```sh
sudo vim /etc/apache2/sites-available/site1.citizix.com.conf
```

Add the following content:

```text
<VirtualHost *:80>
    ServerName site1.citizix.com
    ServerAlias site1.citizix.com
    DocumentRoot /var/www/site1.citizix.com
    DirectoryIndex index.php
    ErrorLog /var/log/apache2/site1.citizix.com.error.log
    CustomLog /var/log/apache2/site1.citizix.com.requests.log combined
</VirtualHost>
```

This will tell Apache the following:

  * `ServerName` and `ServerAlias` – name of the host to serve
  * `DocumentRoot` – where to find the root directly that holds the publicly accessible web documents
  * `DirectoryIndex` – The file that apache will serve when the site is accessed
  * `ErrorLog` – where to store error logs for this site
  * `CustomLog` – where to store request logs for this particular site

Save and close the file when you are finished

Enable the site

```sh
$ sudo a2ensite site1.citizix.com
Enabling site site1.citizix.com.
To activate the new configuration, you need to run:
  systemctl reload apache2
```

Then reload apache2 config

```sh
sudo systemctl reload apache2
```

### Testing the Virtual Host

Now that the configuration is in place, we need to test that everything is working as expected. Since we created the `index.php` file above, let us access it by going to `http://server_url/`. In my case this is `http://site1.citizix.com/`. You should see the php info page.

## Conclusion

In this guide, we managed to set up Apache to serve PHP site on a Ubuntu 20.04 server.
