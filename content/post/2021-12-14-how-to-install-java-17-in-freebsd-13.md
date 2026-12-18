---
title: How to Install Java 17 on FreeBSD 13 (OpenJDK)
description: "OpenJDK 17 on FreeBSD 13: install Java 17 with pkg, verify the java runtime and javac compiler, configure JAVA_HOME and PATH, and troubleshoot common errors."
keywords: ["FreeBSD 13", "OpenJDK 17", "Java 17", "JAVA_HOME", "javac"]
author: Eutychus Towett
type: post
date: 2021-12-14T11:08:19+00:00
lastmod: 2026-03-26T10:34:26+00:00
url: /how-to-install-java-17-in-freebsd-13/
categories:
  - BSD
  - Open Source
  - Programming
tags:
  - freebsd
  - java
  - openjdk
  - jdk
---

This guide shows you how to install **OpenJDK 17** on **FreeBSD 13**, verify both the runtime (`java`) and the compiler (`javac`), configure `JAVA_HOME` and `PATH`, and troubleshoot common problems.

Java (and the JVM) is required by many services and tools such as **Tomcat**, **Jetty**, **GlassFish**, **Cassandra**, and **Jenkins**.

Related guides:

- [How to Install Java 17 in OpenSUSE Leap 15.3](/how-to-install-java-17-in-opensuse-leap-15-3/)
- [How to Install Java 17 in Fedora 35](/how-to-install-java-17-in-fedora-35/)
- [How to Install Java 17 in Debian 11](/how-to-install-java-17-in-debian-11/)
- [How to Install Java 17 in Ubuntu 20.04](/how-to-install-java-17-in-ubuntu-20-04/)
- [How to Install Java 17 on Rocky Linux / CentOS 8](/how-to-install-java-17-on-rocky-linux-8-centos-8/)

## Prerequisites

- An up-to-date FreeBSD 13 system
- Root access (or a user with `sudo`)
- Internet access

## 1. Update FreeBSD packages

Run:

```sh
pkg update
pkg upgrade
```

Optionally install common tools:

```sh
pkg install -y vim wget
```

## 2. Check whether Java is installed

```sh
java -version
```

If you get `java: Command not found`, Java is not installed (or `PATH` is not set correctly).

## 3. Install OpenJDK 17

OpenJDK 17 is available in the default FreeBSD 13 repositories.

Search for the package:

```sh
pkg search -o openjdk17
```

Install the JDK:

```sh
pkg install -y openjdk17
```

## 4. Verify the installation (java + javac)

Verify the runtime:

```sh
java -version
```

Verify the compiler (JDK presence):

```sh
javac -version
```

## 5. Test Java 17 with a simple program

Create a working directory:

```sh
mkdir -p simple-app
cd simple-app
```

Create `Simple.java`:

```sh
vim Simple.java
```

Use this code:

```java
public class Simple {
  public static void main(String[] args) {
    System.out.println("Java 17 is installed properly");
  }
}
```

Compile:

```sh
javac Simple.java
```

Run:

```sh
java -cp . Simple
```

You should see:

`Java 17 is installed properly`

## 6. Toggling multiple Java versions (explicit paths or PATH)

If you install multiple OpenJDK versions, avoid guessing which one `java` points to.

### Option A: use explicit paths

For example, check:

```sh
/usr/local/openjdk17/bin/java -version
/usr/local/openjdk17/bin/javac -version
```

If your installation path differs, locate it with:

```sh
pkg info -l openjdk17 | rg '/bin/(java|javac)$'
```

### Option B: adjust PATH for your shell session

```sh
export PATH="/usr/local/openjdk17/bin:$PATH"
java -version
```

## 7. Configure environment variables (JAVA_HOME + PATH)

1. Confirm where `javac` is:

```sh
which javac
```

1. Set `JAVA_HOME` (commonly `/usr/local/openjdk17`).

For `sh`/`bash`:

```sh
echo 'export JAVA_HOME=/usr/local/openjdk17' >> ~/.profile
echo 'export PATH="$JAVA_HOME/bin:$PATH"' >> ~/.profile
. ~/.profile
```

For `csh`/`tcsh`, update `~/.cshrc` instead:

```csh
setenv JAVA_HOME /usr/local/openjdk17
setenv PATH "$JAVA_HOME/bin:$PATH"
```

Verify:

```sh
echo $JAVA_HOME
java -version
javac -version
```

## 8. Troubleshooting

### `java: Command not found`

- Confirm OpenJDK is installed: `pkg info openjdk17`
- Check what `java` points to: `which java`
- Confirm `PATH`: `echo $PATH`

### `javac: Command not found`

You likely installed only a JRE (runtime) package or your PATH is pointing to the wrong Java installation. Install/verify the JDK with `openjdk17`.

### Build tools use the wrong Java version

Always print both versions in your build steps:

```sh
java -version
javac -version
```

## Conclusion

You now have OpenJDK 17 installed on FreeBSD 13, verified with `java` and `javac`, and (optionally) configured for typical `JAVA_HOME`/`PATH` workflows.

For more details, refer to the official Java documentation: [https://docs.oracle.com/en/](https://docs.oracle.com/en/)
