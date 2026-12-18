---
title: How to install Java 17 in Ubuntu 20.04
description: "Install Java 17 on Ubuntu 20.04 using OpenJDK from the apt repository. Set up the JDK and JRE, test a sample app, switch versions, and configure JAVA_HOME."
author: Eutychus Towett
type: post
date: 2021-10-22T11:00:20+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-java-17-in-ubuntu-20-04/
categories:
  - How-To
  - Linux
tags:
  - java
  - linux
  - ubuntu

---
In this guide we are going to explore how to install Java Runtime Environment (JRE) and the Java Developer Kit (JDK) in Ubuntu 20.04.

Java and the JVM (Java’s virtual machine) are required for many kinds of software, including [Tomcat][1], [Jetty][2], [Glassfish][3], [Cassandra][4] and [Jenkins][5].

Java is a high-level, class-based, object-oriented programming language that is designed to have as few implementation dependencies as possible. Java was developed by&nbsp;_Sun Microsystems_&nbsp;(which is now the subsidiary of Oracle) in the year 1995.&nbsp;_James Gosling_&nbsp;is known as the father of Java. 

Related Content:

  * [How to install Java 17 in Ubuntu 22.04](/how-to-install-java-17-in-ubuntu-22-04/ "How to install Java 17 in Ubuntu 22.04")
  * [How to install Java 17 in FreeBSD 13](/how-to-install-java-17-in-freebsd-13/ "https://citizix.com/how-to-install-java-17-in-freebsd-13/")
  * [How to install Java 17 in Debian 11](/how-to-install-java-17-in-debian-11/ "Install Java Debian 11")
  * [How to install Java 17 in OpenSUSE Leap 15.3](/how-to-install-java-17-in-opensuse-leap-15-3/ "https://citizix.com/how-to-install-java-17-in-opensuse-leap-15-3/")
  * [How to install Java 17 in Fedora 35](/how-to-install-java-17-in-fedora-35/)
  * [How to install Java 17 On Rocky Linux 8/Centos 8](/how-to-install-java-17-on-rocky-linux-8-centos-8/ "Install Java Rocky Linux 8/Centos 8")
  * [Install Java on Ubuntu 20.04 with apt package manager](/install-java-on-ubuntu-20-04-with-apt/)
  * [How to upgrade from Ubuntu 20.04/21.10 to 22.04 LTS](/how-to-upgrade-from-ubuntu-20-04-21-10-to-22-04-lts/)

## Prerequisites

  * Up to date Ubuntu 20.04 system
  * Root access or user with sudo access
  * Internet access from the server

## Table of content

  1. Ensuring that the server is up to date
  2. Installing java
  3. Testing the installation
  4. Toggling multiple Java versions
  5. Configuring the Environmental Variable

## Ensuring that the server is up to date

Before proceeding, let us make sure that the server packages and repositories are up to date. Use these commads to achieve the goal:

```sh
sudo apt update
sudo apt -y upgrade
```

If there are packages to upgrade, the above comand may take a couple of minutes.

Let us also install some common packages that we might need. I use vim text editor, please make sure its installed using this command:

```sh
sudo apt install -y vim
```

## Installing Java

Check whether java is installed in your sytem.

```sh
$ java -version

Command 'java' not found, but can be installed with:

sudo apt install openjdk-11-jre-headless  # version 11.0.11+9-0ubuntu2~20.04, or
sudo apt install default-jre              # version 2:1.11-72
sudo apt install openjdk-16-jre-headless  # version 16.0.1+9-1~20.04
sudo apt install openjdk-8-jre-headless   # version 8u292-b10-0ubuntu1~20.04
sudo apt install openjdk-13-jre-headless  # version 13.0.7+5-0ubuntu1~20.04
sudo apt install openjdk-17-jre-headless  # version 17+35-1~20.04
```

If you see `java: command not found` then it means that java is not installed. If java is installed, that command will print out the java version

Ubuntu 20.04’s default repository included Java 17. This is the easiest way to install the JDK using the apt package manage.

You can search java using this command:

```sh
$ sudo apt-cache search openjdk | grep 17
openjdk-17-dbg - Java runtime based on OpenJDK (debugging symbols)
openjdk-17-demo - Java runtime based on OpenJDK (demos and examples)
openjdk-17-doc - OpenJDK Development Kit (JDK) documentation
openjdk-17-jdk - OpenJDK Development Kit (JDK)
openjdk-17-jdk-headless - OpenJDK Development Kit (JDK) (headless)
openjdk-17-jre - OpenJDK Java runtime, using Hotspot JIT
openjdk-17-jre-headless - OpenJDK Java runtime, using Hotspot JIT (headless)
openjdk-17-jre-zero - Alternative JVM for OpenJDK, using Zero
openjdk-17-source - OpenJDK Development Kit (JDK) source files
msopenjdk-17 - OpenJDK Development Kit 17 (JDK) with Hotspot by Microsoft
```

Run the following command to install Java 17 on Ubuntu 20.04. We will install both JDK and JRE in order to run Java applications and applets.

```sh
sudo apt install openjdk-17-jdk openjdk-17-jre -y
```

Once the installation is completed, run the following command in order to check if it works properly. If everything works fine, you should get an output similar to the one shown below.

```sh
$ java -version
openjdk version "17-ea" 2021-09-14
$ java -version
openjdk version "17" 2021-09-14
OpenJDK Runtime Environment (build 17+35-Ubuntu-120.04)
OpenJDK 64-Bit Server VM (build 17+35-Ubuntu-120.04, mixed mode, sharing)
```

To verify if the JDK is installed properly, we will check the version of javac, which is the Java compiler.

```sh
$ javac -version
javac 17
```

## Testing the installation

Let us test that Java 17 is installed properly in this step by creating a simple script that prints out `Java is installed properly`.

Create the directory and switch to it

```sh
mkdir simple-app
cd simple-app
```

I use vim to create and edit text files in my system. Use the text editor of your choice in this step. I will create a file `Simple.java` using this command:

```sh
sudo vim Simple.java
```

Add these content to the file

```conf
public class Simple{
   public static void main(String[] args) {
      System.out.println("Citizix - Java is installed properly");
   }
}
```

Now that we have created our program, we need to compile the Java source code into bytecode (class file) using the javac compiler.

```sh
javac Simple.java
```

You will get a new file called `Simple.class`, which is the compiled Java class file.

```sh
$ ls
Simple.class  Simple.java
```

The command above will only compile the Java source code into bytecode. In order to run the program, we run the java command with the name of our class file as an argument.

```sh
java Simple
```

If everything works well, you’ll see a message “`Citizix - Java is installed properly`” on the screen.

```sh
$ java Simple
Citizix - Java is installed properly
```

## Toggling multiple Java versions

If you have multiple versions of Java installed in your system, you can configure which version the `java` command defaults to.

Use this command to configure that

```sh
sudo update-alternatives --config java
```

You will be given a list of available java installations. In this case I have both java 11 and java 17 installed. The default version is marked with an asterisk(*). You can opt to use a different version by entering the number in the prompt.

```sh
$ sudo update-alternatives --config java
There are 2 choices for the alternative java (providing /usr/bin/java).

  Selection    Path                                         Priority   Status
------------------------------------------------------------
* 0            /usr/lib/jvm/java-17-openjdk-amd64/bin/java   1711      auto mode
  1            /usr/lib/jvm/java-11-openjdk-amd64/bin/java   1111      manual mode
  2            /usr/lib/jvm/java-17-openjdk-amd64/bin/java   1711      manual mode

Press <enter> to keep the current choice[*], or type selection number: 1
update-alternatives: using /usr/lib/jvm/java-11-openjdk-amd64/bin/java to provide /usr/bin/java (java) in manual mode
```

In the above, I entered 1 to the promp to choose Java 11. Let us confirm the java version now:

```sh
$ java -version
openjdk version "11.0.11" 2021-04-20
OpenJDK Runtime Environment (build 11.0.11+9-Ubuntu-0ubuntu2.20.04)
OpenJDK 64-Bit Server VM (build 11.0.11+9-Ubuntu-0ubuntu2.20.04, mixed mode, sharing)
```

## Configuring the Environmental Variable

Some Java applications require the JAVA\_HOME environmental variable in order to run properly. Some programs are very specific in how they are executed. If JAVA\_HOME isn’t set, you’ll get an error. Setting JAVA_HOME will prevent this problem from arising.

To check which Java installations and paths exist, use this command:

```sh
sudo update-alternatives --config java
```

In my case, I get the Java installation binary path to be this `/usr/lib/jvm/java-17-openjdk-amd64/bin/java`

We are going to set this path in an enviroment file `/etc/environment` where all the apps can access.

Open the file with vim:

```sh
sudo vim /etc/environment
```

Now we need to add a line exporting the Java home to the file like this `export JAVA_HOME=...` making the value to be the path we got for our Java installation:

```sh
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64/bin/java
```

This file will set the JAVA_HOME path of OpenJDK 17 as environmental variables for all users in the system.

To apply the change, run the following command.

```sh
source /etc/environment
```

To verify that the path variable has been applied, run the following command.

```sh
echo $JAVA_HOME
```

The path should be set to the path of OpenJDK 17, which you have copied above. This is the value in my case:

```sh
$ echo $JAVA_HOME
/usr/lib/jvm/java-17-openjdk-amd64/bin/java
```

From now on, you don’t have to set the JAVA_HOME path every time when using Java programs. Also, if you want to use other OpenJDK versions instead of 17, adapt the path accordingly.

## Conclusion {#conclusion}

In this tutorial, you have learned how to install Java 17 on a Ubuntu 20.04 system. If you need further information about the Java language, please refer to its official [documentation][6].

 [1]: https://tomcat.apache.org/
 [2]: https://www.eclipse.org/jetty/
 [3]: https://javaee.github.io/glassfish/
 [4]: https://cassandra.apache.org/
 [5]: https://jenkins.io/
 [6]: https://docs.oracle.com/en/
