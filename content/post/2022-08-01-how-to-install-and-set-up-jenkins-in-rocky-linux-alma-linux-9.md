---
title: "How to Install Jenkins on Rocky Linux 9 and AlmaLinux 9"
description: "Install Jenkins on Rocky Linux and Alma Linux 9: update packages, install Java, add the Jenkins repo, then start, enable, and unlock Jenkins to run a first job."
author: Eutychus Towett
type: post
date: 2022-08-01T20:25:27+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-and-set-up-jenkins-in-rocky-linux-alma-linux-9/
amazonS3_cache:
  - 'a:6:{s:116:"//i0.wp.com/citizix.fra1.digitaloceanspaces.com/wp-media/uploads/2021/11/23194740/Citizix-Jenkins-install-unlock.png";a:1:{s:9:"timestamp";i:1659385531;}s:125:"//i0.wp.com/citizix.fra1.digitaloceanspaces.com/wp-media/uploads/2021/11/23194740/Citizix-Jenkins-install-unlock-1024x469.png";a:1:{s:9:"timestamp";i:1659385531;}s:111:"//i0.wp.com/citizix.fra1.digitaloceanspaces.com/wp-media/uploads/2021/11/23195018/Citizix-Cuztomize-jenkins.png";a:1:{s:9:"timestamp";i:1659385531;}s:120:"//i0.wp.com/citizix.fra1.digitaloceanspaces.com/wp-media/uploads/2021/11/23195018/Citizix-Cuztomize-jenkins-1024x493.png";a:1:{s:9:"timestamp";i:1659385531;}s:125:"//i0.wp.com/citizix.fra1.digitaloceanspaces.com/wp-media/uploads/2021/08/24033244/Citizix-Jenkins-Create-First-Admin-User.png";a:1:{s:9:"timestamp";i:1659385531;}s:134:"//i0.wp.com/citizix.fra1.digitaloceanspaces.com/wp-media/uploads/2021/08/24033244/Citizix-Jenkins-Create-First-Admin-User-1024x664.png";a:1:{s:9:"timestamp";i:1659385531;}}'
categories:
  - Linux
tags:
  - jenkins
  - rocky-linux
  - alma-linux
---
In this Guide we are going to learn how to install and configure Jenkins in Rocky Linux 9. This will also work for other RHEL 9 derivatives like Alma Linux.

Jenkins is a popular opensource automation tool to perform continuous integration and build automation. Jenkins allows to execute a predefined list of steps, e.g. to compile golang source code to build build binary file. The trigger for this execution can be time or event based.

Possible steps executed by Jenkins are for example:

  * Cloning the code from source control system.
  * execute a command to install dependencies required for the code to run
  * Run tests for the software
  * build the software to get an executable
  * Publish test results
  * publish the resulting binary code

Jenkins monitors the execution of the steps and allows to stop the process, if one of the steps fails. Jenkins can also send out notifications in case of a build success or failure.

Jenkins can be extended by additional plug-ins. For example, you can install plug-ins to support building and testing Android applications.

#### Related Content

  * [How to install and Configure Jenkins in Ubuntu 22.04](/how-to-install-and-configure-jenkins-in-ubuntu-22-04/)
  * [How to install and set up Jenkins in Fedora 35](/how-to-install-and-set-up-jenkins-in-fedora-35/)

## Requirements

  * A Linux system with Rocky Linux 9 server (At least 2GB of Ram)
  * A user account with sudo or root privileges
  * Access to a terminal window/command line
  * Recent Java version installed

## Table of content

  1. Ensuring that the system is up to date
  2. Install Java
  3. Install Jenkins
  4. Starting and enabling jenkins
  5. Accessing Jenkins
  6. Optional – Using an Ansible playbook

## 1. Ensuring that the system is up to date

Ensure that the system packages are up to date using this command:

```sh
sudo dnf -y update
```

Next, let us install common packages that we will need in our tutorial

```sh
sudo dnf install -y curl vim wget
```

## 2. Install Java

In this section, we will install java on our system. We will be using the openjdk version of java. In Rocky Linux 8, to check what software provides the java command line, use the following command to search `dnf search jdk`. Since Jenkins uses Java version 11, we cann filter the result using grep.

```sh
# dnf search jdk | grep 11
Last metadata expiration check: 0:03:42 ago on Wed 24 Nov 2021 06:10:29 AM EAT.
java-11-openjdk.x86_64 : OpenJDK 11 Runtime Environment
java-11-openjdk-demo.x86_64 : OpenJDK 11 Demos
java-11-openjdk-devel.x86_64 : OpenJDK 11 Development Environment
java-11-openjdk-headless.x86_64 : OpenJDK 11 Headless Runtime Environment
java-11-openjdk-javadoc.x86_64 : OpenJDK 11 API documentation
java-11-openjdk-javadoc-zip.x86_64 : OpenJDK 11 API documentation compressed in a single archive
java-11-openjdk-jmods.x86_64 : JMods for OpenJDK 11
java-11-openjdk-src.x86_64 : OpenJDK 11 Source Bundle
java-11-openjdk-static-libs.x86_64 : OpenJDK 11 libraries for static linking
```

We can see that it is jdk 11 is available as `java-11-openjdk`. Install it using the command

```sh
sudo dnf install -y java-11-openjdk java-11-openjdk-devel
```

Confirm the installed version using this command:

```sh
$ java -version
openjdk version "11.0.16" 2022-07-19 LTS
OpenJDK Runtime Environment (Red_Hat-11.0.16.0.8-1.el9_0) (build 11.0.16+8-LTS)
OpenJDK 64-Bit Server VM (Red_Hat-11.0.16.0.8-1.el9_0) (build 11.0.16+8-LTS, mixed mode, sharing)
```

## 3. Install Jenkins

#### Add jenkins repository

Jenkins isn’t included in the default CentOS software repositories. Use the following commands to add and import the GPG key to ensure your software is legitimate.

```sh
sudo wget -O /etc/yum.repos.d/jenkins.repo https://pkg.jenkins.io/redhat-stable/jenkins.repo
sudo rpm --import https://pkg.jenkins.io/redhat-stable/jenkins.io.key
```

#### Install jenkins

If its not yet installed, please use this command to install `epel-release`. This repo contains some dependencies that our jenkins server needs like `daemonize`.

```sh
sudo dnf install epel-release
```

Use the following command to install jenkins

```sh
sudo dnf install jenkins
```

## 4. Starting and enabling jenkins

Now that jenkins is installed, let us start it using this command:

```sh
sudo systemctl start jenkins
```

To display the status of the Jenkins service, enter the following:

```sh
$ sudo systemctl status jenkins
● jenkins.service - Jenkins Continuous Integration Server
     Loaded: loaded (/usr/lib/systemd/system/jenkins.service; disabled; vendor preset: disabled)
     Active: active (running) since Mon 2022-08-01 20:18:21 UTC; 56s ago
   Main PID: 33676 (java)
      Tasks: 42 (limit: 9952)
     Memory: 357.9M
        CPU: 56.592s
     CGroup: /system.slice/jenkins.service
             └─33676 /usr/bin/java -Djava.awt.headless=true -jar /usr/share/java/jenkins.war --webroot=/var/cache/jenkins/war --httpPort=8080

Aug 01 20:17:51 local-kip-rocky9-srv jenkins[33676]: This may also be found at: /var/lib/jenkins/secrets/initialAdminPassword
Aug 01 20:17:51 local-kip-rocky9-srv jenkins[33676]: *************************************************************
Aug 01 20:17:51 local-kip-rocky9-srv jenkins[33676]: *************************************************************
Aug 01 20:17:51 local-kip-rocky9-srv jenkins[33676]: *************************************************************
Aug 01 20:18:21 local-kip-rocky9-srv jenkins[33676]: 2022-08-01 20:18:21.827+0000 [id=28]        INFO        jenkins.InitReactorRunner$1#onAttained: Completed initi>
Aug 01 20:18:21 local-kip-rocky9-srv jenkins[33676]: 2022-08-01 20:18:21.854+0000 [id=22]        INFO        hudson.lifecycle.Lifecycle#onReady: Jenkins is fully up>
Aug 01 20:18:21 local-kip-rocky9-srv systemd[1]: Started Jenkins Continuous Integration Server.
```

Please check to ensure that the status is `active (running)` to know that the installation was successful.

To enable Jenkins on boot, use this:

```sh
sudo systemctl enable jenkins
```

## 5. Accessing the jenkins server

Once installed, open browser and navigate to the jenkins on the url `http://127.0.0.1:8080/`. If you are running on a remote server, replace the ip `127.0.0.1` with that server’s ip.

You will be asked to provide an initial password found in this location `/var/lib/jenkins/secrets/initialAdminPassword`. Get it by running this command on the server.

```sh
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```

 

From here choose whether you want to install the recommended plugins or choose what you want to install.
 

The last page will allow you to set up some initial configuation for the user who will be using the jenkins server.
 

## 6. Optional – Using an Ansible playbook

You can use the following playbook to accomplish the same task. Save it to a file like `install-jenkins.yaml`.  
To run the playbook:

  * Ensure ansible is installed. Checkout guide on [how to install here](/how-to-install-and-configure-ansible-on-rocky-alma-linux-9/).
  * Create a hosts file with connection information
  * Run the command `ansible-playbook -i <hosts-file-path> install-jenkins.yaml -vvv`

```yaml
- name: Install jenkins on rocky linux 9
  hosts: jenkins-srv
  become: yes
  gather_facts: False
  tasks:
      - name: Install required packages
        dnf:
          name:
            - wget
          state: latest

      - name: Install java
        dnf:
          name: java-11-openjdk
          state: latest

      - name: Add jenkins repository
        shell: |
          wget -O /etc/yum.repos.d/jenkins.repo https://pkg.jenkins.io/redhat-stable/jenkins.repo
          rpm --import https://pkg.jenkins.io/redhat-stable/jenkins.io.key
        args:
          warn: no

      - name: Install jenkins
        dnf:
          name: jenkins
          state: latest

      - name: Start jenkins service
        systemd:
          name: jenkins
          state: started

      - name: Enable jenkins service
        systemd:
          name: jenkins
          enabled: yes
```

## Conclusion

We managed to install Jenkins in Rocky Linux 9 server in this guide.
