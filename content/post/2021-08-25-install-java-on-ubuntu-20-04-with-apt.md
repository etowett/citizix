---
title: Install Java on Ubuntu 20.04 with apt package manager
description: "Install Java on Ubuntu 20.04 using apt: check the existing version, then install OpenJRE with default-jre and the JDK via default-jdk for compiling apps."
author: Eutychus Towett
type: post
date: 2021-08-25T10:15:47+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /install-java-on-ubuntu-20-04-with-apt/
categories:
  - Linux
tags:
  - linux
  - ubuntu

---
Java and JVM (Java Virtual Machine) are required for many types of popular software, including Tomcat, Jetty, Glassfish, Cassandra and Jenkins.

check if Java is already installed:

```bash
java -version
```

First, update the package lists:

```bash
sudo apt update
```

Install OpenJRE:

```bash
sudo apt install default-jre
```

Type y (yes) and press Enter to resume installation.

Confirm Java version:

```bash
java -version
```

You may need the Java Development Kit (JDK) in addition to the JRE in order to compile and run some specific Java-based software. To install the JDK, execute the following command, which will also install the JRE:

```bash
sudo apt install default-jdk
```

Verify that the JDK is installed by checking the version of javac, the Java compiler:

```bash
javac -version
```
