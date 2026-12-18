---
title: How to install Erlang on Ubuntu 20.04
description: "Install Erlang on Ubuntu 20.04 from the default apt repos, then compile and run a simple Hello World program in the Erlang/OTP shell to verify the setup."
author: Eutychus Towett
type: post
date: 2021-11-16T17:43:39+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-erlang-on-ubuntu-20-04/
categories:
  - How-To
  - Linux
tags:
  - erlang
  - ubuntu

---
Erlang is a functional, general-purpose, concurrent programming language and garbage-collected runtime environment built for concurrency, fault tolerance, and distributed application architectures. It is supported and maintained by Ericsson OTP product unit.

In this guide, we will install Erlang/OTP in a Ubuntu 20.04.

#### Related Content

  * [How to install Erlang on FreeBSD 13](/how-to-install-erlang-on-freebsd-13/ "https://citizix.com/how-to-install-erlang-on-freebsd-13/")
  * [How to install Erlang on Opensuse Leap 15.3](/how-to-install-erlang-on-opensuse-leap-15-3/ "https://citizix.com/how-to-install-erlang-on-opensuse-leap-15-3/")
  * [How to install RabbitMQ in OpenSUSE Leap 15.3](/how-to-install-rabbitmq-in-opensuse-leap-15-3/)
  * [How to install Erlang on Fedora 35](/how-to-install-erlang-on-fedora-35/)
  * [How to install RabbitMQ in Fedora 35](/how-to-install-rabbitmq-in-fedora-35/)
  * [How to install Erlang on Rocky Linux/Alma Linux/CentOS 8](/how-to-install-erlang-on-rocky-linux-alma-linux-centos-8/)
  * [How to install Rabbitmq in Rocky Linux/Alma Linux/Centos 8](/how-to-install-rabbitmq-in-rocky-linux-centos-8/)

### Prerequisites

You need the following to follow along

  * Updated Ubuntu Server
  * Root access or user with root access
  * Internet access from the server

## Table of Content

  1. Updating the system
  2. Installing Erlang
  3. Creating Hello world program

### 1. Updating the system

Let us ensure that our server packages are up to date using this command:

```sh
sudo apt update
sudo apt upgrade -y
```

Let us also install some common packages

```sh
sudo apt install -y vim
```

### 2. Installing Erlang

The erlang package is found on the default Ubuntu Leap repos. Install it using this command:

```sh
sudo apt install -y erlang
```

You should now have erlang installed.

### 3. Creating Hello world program

Create `hello.erl` file

```sh
vim hello.erl
```

Add this to the file

```text
% This is a test Hello World Erlang Code
-module(hello).
-import(io,[fwrite/1]).
-export([helloworld/0]).

helloworld() ->
   fwrite("Hello from Citizix, Erlang World!\n").
```

Compile it from the Erlang shell. Don’t forget the full-stop (“period“) at the end of each command:

```sh
$ erl
Erlang/OTP 22 [erts-10.6.4] [source] [64-bit] [smp:2:2] [ds:2:2:10] [async-threads:1]

Eshell V10.6.4  (abort with ^G)
1> c(hello).
{ok,hello}
2> hello:helloworld().
Hello from Citizix, Erlang World!
ok
3>
```

You have successfully installed Erlang in your system.

## Conclusion

Thanks for using this tutorial for installing the Erlang programming language on your Ubuntu system. For additional help or useful information, we recommend you to check [the official Erlang website](https://www.erlang.org/).
