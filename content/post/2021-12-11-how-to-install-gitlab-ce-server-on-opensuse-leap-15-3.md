---
title: How to install Gitlab CE Server on OpenSUSE Leap 15.3
description: "GitLab CE on OpenSUSE Leap 15.3: install the self-hosted Git repository server using the omnibus package, configure dependencies, then access the GitLab web UI."
keywords: ["gitlab", "opensource", "git", "linux", "cicd"]
author: Eutychus Towett
type: post
date: 2021-12-11T07:22:27+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-gitlab-ce-server-on-opensuse-leap-15-3/
categories:
  - CICD
  - Open Source
tags:
  - gitlab
---
GitLab allows you to host an on-premise Git repository that can be accessed from either your local LAN or (if you have an available public IP address) from outside your company. GitLab is an open-source repository manager based on Rails developed by GitLab Inc. It is a web-based git repository manager that allows your team to collaborate on coding, testing, and deploying applications. GitLab provides several features, including wikis, issue tracking, code reviews, and activity feeds.

In this guide, we will install the GitLab CE on the OpenSUSE Leap 15.3. We will install the GitLab CE using the 'omnibus' package provided by GitLab.

Related Content

- [How to install and set up Gitlab CE Server on Debian 11](/how-to-install-and-set-up-gitlab-ce-server-on-debian-11/ "https://citizix.com/how-to-install-and-set-up-gitlab-ce-server-on-debian-11/")
- [How to install and Set up Gitlab CE Server on Ubuntu 20.04](/how-to-install-and-set-up-gitlab-ce-server-on-ubuntu-20-04/)
- [How to install and set up Gitlab CE Server on Rocky Linux/Centos 8](/how-to-install-and-set-up-gitlab-ce-server-on-centos-8/)

## Prerequisites

- Updated OpenSUSE Leap 15.3 server
- Access to the internet
- Ensure that your server is at lease 4GB of RAM with more than 20GB of disk space and 2 CPUs

## Ensure that the server packages are up to date

Before proceeding let us update our Centos 8 server using this command:

```sh
sudo zypper ref
sudo zypper update -y
```

## Install and configure the necessary dependencies

Before proceeding let's ensure that the pakages needed are installed. Use this command:

```sh
sudo zypper install curl openssh perl vim
```

Enable OpenSSH server daemon if not enabled: sudo systemctl status sshd

```sh
sudo systemctl status sshd
sudo systemctl enable sshd
sudo systemctl start sshd
```

Open HTTP, HTTPS and SSH access in the system firewall. This is an optional step, and you can skip it if you intend to access GitLab only from your local network.

```sh
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo systemctl reload firewalld
```

Next, install Postfix to send notification emails. If you want to use another solution to send emails please skip this step and [configure an external SMTP server](https://docs.gitlab.com/omnibus/settings/smtp.html) after GitLab has been installed.

```sh
sudo zypper install postfix
sudo systemctl enable postfix
sudo systemctl start postfix
```

During Postfix installation a configuration screen may appear. Select **Internet Site*- and press enter. Use your server**s external DNS for**mail name*- and press enter. If additional screens appear, continue to press enter to accept the defaults.

## Add the GitLab package repository and install the package

Add the GitLab package repository.

```sh
curl -sS https://packages.gitlab.com/install/repositories/gitlab/gitlab-ce/script.rpm.sh | sudo bash
```

Next, install the GitLab package. Make sure you have correctly [set up your DNS](https://docs.gitlab.com/omnibus/settings/dns.html), and change `https://gitlab.citizix.com` to the URL at which you want to access your GitLab instance. Installation will automatically configure and start GitLab at that URL.

For `https://` URLs, GitLab will automatically [request a certificate with Let's Encrypt](https://docs.gitlab.com/omnibus/settings/ssl.html#lets-encrypthttpsletsencryptorg-integration), which requires inbound HTTP access and a [valid hostname](https://docs.gitlab.com/omnibus/settings/dns.html). You can also [use your own certificate](https://docs.gitlab.com/omnibus/settings/nginx.html#manually-configuring-https) or just use `http://` (without `s`).

If you would like to specify a custom password for the initial administrator user (`root`), check the [documentation](https://docs.gitlab.com/omnibus/installation/index.html#set-up-the-initial-password). If a password is not specified, a random password will be automatically generated.

```sh
sudo EXTERNAL_URL="https://gitlab.example.com" zypper install gitlab-ce
```

## Browse to the hostname and login

Unless you provided a custom password during installation, a password will be randomly generated and stored for 24 hours in `/etc/gitlab/initial_root_password`. Use this password with username `root` to login.

## Configuring Gitlab CE

Now that gitlab is successfully installed, let's configure it. The main configuration file can be found in the file`/etc/gitlab/gitlab.rb`. Open the file (`vim /etc/gitlab/gitlab.rb`) and confirm that the external url is set as defined during installation:

```conf
external_url 'http://gitlab.citizix.com'
```

Save & and run the reconfiguration script

```sh
sudo gitlab-ctl reconfigure
```

Wait for the configuration script to finish. You should see something similar to this:

```sh
Recipe: monitoring::alertmanager
  - runit_service[alertmanager] action restart (up to date)
Recipe: monitoring::postgres-exporter
  - runit_service[postgres-exporter] action restart (up to date)
Recipe: monitoring::grafana
  - runit_service[grafana] action restart (up to date)

Running handlers:
Running handlers complete
Chef Infra Client finished, 189/1108 resources updated in 02 minutes 28 seconds
gitlab Reconfigured!
```

## Accessing Gitlab CE

Once the configuration is complete, Gitlab CE is available in the URL provided (In my case <http://gitlab.citizix.com>. Ensure that the DNS entry for the URL is pointing to the server then access that url in the browser. You should be redirected to the login page.

Unless you provided a custom password during installation, a password will be randomly generated and stored for 24 hours in `/etc/gitlab/initial_root_password`. Use this password with username `root` to login.

```sh
sudo cat /etc/gitlab/initial_root_password
```

Once logged in you can use the gitlab server to create and manange projects and repositories.

## Conclusion

Congratulations, you now have your local GitLab up and running. You can now use your Gitlab CE Server to manage repositories and projects.

Have fun!
