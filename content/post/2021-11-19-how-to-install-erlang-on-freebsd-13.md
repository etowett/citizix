---
title: How to install Erlang on FreeBSD 13
description: "Install Erlang on FreeBSD 13 from the default pkg repos, then compile and run a simple Hello World program in the Erlang/OTP shell to confirm the install works."
author: Eutychus Towett
type: post
date: 2021-11-19T11:10:51+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-erlang-on-freebsd-13/
categories:
  - Programming
tags:
  - erlang
  - freebsd
---
Erlang is a functional, general-purpose, concurrent programming language and garbage-collected runtime environment built for concurrency, fault tolerance, and distributed application architectures. It is supported and maintained by Ericsson OTP product unit.

In this guide, we will install Erlang/OTP in a FreeBSD 13.

## Related Content

- [How to install Erlang on Ubuntu 20.04](/how-to-install-erlang-on-ubuntu-20-04/ "https://citizix.com/how-to-install-erlang-on-ubuntu-20-04/")
- [How to install Erlang on Opensuse Leap 15.3](/how-to-install-erlang-on-opensuse-leap-15-3/)
- [How to install RabbitMQ in OpenSUSE Leap 15.3](/how-to-install-rabbitmq-in-opensuse-leap-15-3/)
- [How to install Erlang on Fedora 35](/how-to-install-erlang-on-fedora-35/)
- [How to install RabbitMQ in Fedora 35](/how-to-install-rabbitmq-in-fedora-35/)
- [How to install Erlang on Rocky Linux/Alma Linux/CentOS 8](/how-to-install-erlang-on-rocky-linux-alma-linux-centos-8/)
- [How to install Rabbitmq in Rocky Linux/Alma Linux/Centos 8](/how-to-install-rabbitmq-in-rocky-linux-centos-8/)

## Prerequisites

You need the following to follow along

- Updated FreeBSD Server
- Root access or user with root access
- Internet access from the server

## Updating the system

Let us ensure that our server packages are up to date using this command:

```sh
pkg update
pkg upgrade
```

Let us also install some common packages

```sh
pkg install -y vim
```

## Installing Erlang

The erlang package is found on the default FreeBSD repos. Install it using this command:

```sh
pkg install -y erlang
```

This is the output on my server

```sh
# pkg install erlang
Updating FreeBSD repository catalogue...
FreeBSD repository is up to date.
All repositories are up to date.
The following 2 package(s) will be affected (of 0 checked):

New packages to be INSTALLED:
	erlang: 24.1.1,4
	erlang-man: 24.1

Number of packages to be installed: 2

The process will require 97 MiB more space.
36 MiB to be downloaded.

Proceed with this action? [y/N]: y
[1/2] Fetching erlang-24.1.1,4.pkg: 100%   35 MiB  36.8MB/s    00:01
[2/2] Fetching erlang-man-24.1.pkg: 100%    1 MiB   1.2MB/s    00:01
Checking integrity... done (0 conflicting)
[1/2] Installing erlang-man-24.1...
[1/2] Extracting erlang-man-24.1: 100%
[2/2] Installing erlang-24.1.1,4...
[2/2] Extracting erlang-24.1.1,4: 100%
=====
Message from erlang-24.1.1,4:

--
Installation tips:

You can find an emacs mode for Erlang here:

    /usr/local/lib/erlang/lib/tools-3.5.1/emacs
```

You should now have erlang installed.

## Creating Hello world program

Create `hello.erl` file

```sh
vim hello.erl
```

Add this to the file

```erl
% This is a test Hello World Erlang Code
-module(hello).
-import(io,[fwrite/1]).
-export([helloworld/0]).

helloworld() ->
   fwrite("Hello from Citizix, Erlang World!\n").
```

Compile it from the Erlang shell. Don't forget the full-stop ("period") at the end of each command:

```sh
# erl
Erlang/OTP 24 [erts-12.1.1] [source] [64-bit] [smp:2:2] [ds:2:2:10] [async-threads:1] [jit] [dtrace]

Eshell V12.1.1  (abort with ^G)
1> c(hello).
{ok,hello}
2> hello:helloworld().
Hello from Citizix, Erlang World!
ok
3>
```

You have successfully installed Erlang in your system.

## Conclusion

Thanks for using this tutorial for installing the Erlang programming language on your FreeBSD system. For additional help or useful information, we recommend you to check [the official Erlang website](https://www.erlang.org/).
