---
title: "Set Up Central Logging Server with Rsyslog on Ubuntu 22.04"
description: "Set up a central logging server with Rsyslog on Ubuntu 22.04: configure UDP and TCP reception on port 514, open the firewall, and forward client logs to it."
author: Eutychus Towett
type: post
date: 2022-10-23T15:42:28+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-setup-central-logging-server-with-rsyslog-in-ubuntu-22-04/
categories:
  - Linux
  - Logging
tags:
  - rsyslog

---
Rsyslog is an open-source software utility used on UNIX and Unix-like computer systems for forwarding log messages in an IP network. It is an open-source utility for log processing. It permits the logging of data from different types of systems in a central repository. Rsyslog is a Syslog protocol with more extensions, features, and benefits.

Rsyslog can deliver over one million messages per second to local destinations when limited processing is applied making it so powerful. By default, Linux uses the syslog daemon to record logs about how the system is running and then putting these logs into a central repository in: /var/log where we can examine and investigate them.  
In simple terms of meaning everything from kernel events to user actions is logged by Linux, allowing you to see al most any action performed on your pc or servers.

Logging is really beneficial. The log information can really help you to see what is exactly happened on your system, or what exactly is going on under the hood. For example if you have an application that crashes unexpectedly, the messages in the logs can help identify the cause.

In this tutorial we learn how to install and configure rsyslog on Ubuntu 20.04.

Directory where different sorts of logs stored are:

  * /**var/log/syslog&nbsp;**– Stores all startup messages, application startup messages etc. Practically stores all global system logs.
  * **/var/log/cron**&nbsp;– The Cron jobs are basically kind of scheduled and automated task created in the system, that runs periodically and repeatedly. You can see what this logs directory would store.
  * **/var/log/kern.log**&nbsp;– it stores kernel logs. No matter what logs they are. Event logs, errors, or warning logs.
  * **/var/log/auth.log**&nbsp;– Authentication logs
  * **/var/log.boot.log&nbsp;**– System boot logs
  * **/var/log/mysql.d**&nbsp;– Mysql logs
  * **/var/log/httpd&nbsp;**– Apache logs directory
  * **/var/log/maillog**&nbsp;– Mail server logs

Related content:

  * [How to Setup Central Logging Server with Rsyslog in Ubuntu 20.04](/how-to-setup-central-logging-server-with-rsyslog-in-ubuntu-20-04/ "How to Setup Central Logging Server with Rsyslog in Ubuntu 20.04")

## Prerequisites

  * Two Ubuntu servers one to be set up as a rsyslog server (10.2.11.10 in my case) and a client (10.2.11.11).

## Table of Content

  1. Ensure that the server is up to date
  2. Ensure that the Rsyslog is installed
  3. Configuring Rsyslog
  4. Configure firewall rules for Rsyslog
  5. Configure the rsyslog client system
  6. View Client’s log files

### 1. Ensure that the server is installed

Before proceeding ensure that the system has updated packages. Use this command:

```sh
sudo apt update
sudo apt upgrade -y
```

### 2. Ensure that Rsyslog is installed

Rsyslog package comes pre installed in Ubuntu. Use this command to ensure it is present:

```sh
sudo apt install rsyslog
```

Confirm the version with this command:

```sh
$ rsyslogd -v
rsyslogd  8.2112.0 (aka 2021.12) compiled with:
	PLATFORM:				x86_64-pc-linux-gnu
	PLATFORM (lsb_release -d):
	FEATURE_REGEXP:				Yes
	GSSAPI Kerberos 5 support:		Yes
	FEATURE_DEBUG (debug build, slow code):	No
	32bit Atomic operations supported:	Yes
	64bit Atomic operations supported:	Yes
	memory allocator:			system default
	Runtime Instrumentation (slow code):	No
	uuid support:				Yes
	systemd support:			Yes
	Config file:				/etc/rsyslog.conf
	PID file:				/run/rsyslogd.pid
	Number of Bits in RainerScript integers: 64

See https://www.rsyslog.com for more information.
```

Please check that the service is up and running using this command:

```sh
$ sudo systemctl status rsyslog
● rsyslog.service - System Logging Service
     Loaded: loaded (/lib/systemd/system/rsyslog.service; enabled; vendor preset: enabled)
     Active: active (running) since Mon 2022-10-17 20:19:46 UTC; 5 days ago
TriggeredBy: ● syslog.socket
       Docs: man:rsyslogd(8)
             man:rsyslog.conf(5)
             https://www.rsyslog.com/doc/
   Main PID: 9553 (rsyslogd)
      Tasks: 4 (limit: 4392)
     Memory: 4.4M
        CPU: 1.772s
     CGroup: /system.slice/rsyslog.service
             └─9553 /usr/sbin/rsyslogd -n -iNONE

Oct 23 15:41:19 unstable-ubuntusrv rsyslogd[9553]: action 'action-7-builtin:omfile' suspended (module 'builtin:omfile'), retry 0. There should be messages before this one giving the reason for suspension. [v8.2112.0 try https://www.rsyslog.com/e/2007 ]
Oct 23 15:41:19 unstable-ubuntusrv rsyslogd[9553]: action 'action-7-builtin:omfile' resumed (module 'builtin:omfile') [v8.2112.0 try https://www.rsyslog.com/e/2359 ]
Oct 23 15:41:19 unstable-ubuntusrv rsyslogd[9553]: action 'action-7-builtin:omfile' suspended (module 'builtin:omfile'), retry 0. There should be messages before this one giving the reason for suspension. [v8.2112.0 try https://www.rsyslog.com/e/2007 ]
Oct 23 15:41:19 unstable-ubuntusrv rsyslogd[9553]: action 'action-7-builtin:omfile' resumed (module 'builtin:omfile') [v8.2112.0 try https://www.rsyslog.com/e/2359 ]
Oct 23 15:41:19 unstable-ubuntusrv rsyslogd[9553]: action 'action-7-builtin:omfile' suspended (module 'builtin:omfile'), retry 0. There should be messages before this one giving the reason for suspension. [v8.2112.0 try https://www.rsyslog.com/e/2007 ]
Oct 23 15:41:19 unstable-ubuntusrv rsyslogd[9553]: action 'action-7-builtin:omfile' resumed (module 'builtin:omfile') [v8.2112.0 try https://www.rsyslog.com/e/2359 ]
Oct 23 15:41:19 unstable-ubuntusrv rsyslogd[9553]: action 'action-7-builtin:omfile' suspended (module 'builtin:omfile'), retry 0. There should be messages before this one giving the reason for suspension. [v8.2112.0 try https://www.rsyslog.com/e/2007 ]
Oct 23 15:41:19 unstable-ubuntusrv rsyslogd[9553]: action 'action-7-builtin:omfile' resumed (module 'builtin:omfile') [v8.2112.0 try https://www.rsyslog.com/e/2359 ]
Oct 23 15:41:19 unstable-ubuntusrv rsyslogd[9553]: action 'action-7-builtin:omfile' suspended (module 'builtin:omfile'), retry 0. There should be messages before this one giving the reason for suspension. [v8.2112.0 try https://www.rsyslog.com/e/2007 ]
Oct 23 15:41:19 unstable-ubuntusrv rsyslogd[9553]: action 'action-7-builtin:omfile' suspended (module 'builtin:omfile'), next retry is Sun Oct 23 15:41:49 2022, retry nbr 0. There should be messages before this one giving the reason for suspension. [v8.2112.0 try https://www.rsyslog.com/e/2007 ]
```

### 3. Configuring Rsyslog

Let us configure rsyslog to run in server mode. Rsyslog config file is located in this file path `/etc/rsyslog.conf` . Open it with your prefered text editor:

```sh
sudo vim /etc/rsyslog.conf
```

Uncomment the following lines to allow for UDP and TCP syslog reception from remote clients.

```sh
# provides UDP syslog reception
module(load="imudp")
input(type="imudp" port="514")

# provides TCP syslog reception
module(load="imtcp")
input(type="imtcp" port="514")
```

Then add the following likes to define the template that the Rsyslog daemon will use to store incoming logs from client systems.

```text
$template remote-incoming-logs,"/var/log/%HOSTNAME%/%PROGRAMNAME%.log"
*.* ?remote-incoming-logs
```

The log files will use the following naming convention:

  * **/%HOSTNAME%/**&nbsp;– This is the hostname of the client system.
  * **/%PROGRAMNAME%/**&nbsp;– This identifies the client program that created the log file.

To apply the changes, restart the rsyslog daemon.

```sh
sudo systemctl restart rsyslog
```

By default, rsyslog listens to port 514. You can confirm that this is the port that the rsyslog daemon is listening to by executing the ss command.

```sh
$ sudo ss -tunlp | grep 514
udp    UNCONN  0       0                                         0.0.0.0:514                                         0.0.0.0:*                                   users:(("rsyslogd",pid=263425,fd=7))
udp    UNCONN  0       0                                            [::]:514                                            [::]:*                                   users:(("rsyslogd",pid=263425,fd=8))
tcp    LISTEN  0       25                                        0.0.0.0:514                                         0.0.0.0:*                                   users:(("rsyslogd",pid=263425,fd=9))
tcp    LISTEN  0       25                                           [::]:514                                            [::]:*                                   users:(("rsyslogd",pid=263425,fd=10))
```

### 4. Configure firewall rules for rsyslog

If you are running a UFW firewall, be sure to allow port 514 so as to allow incoming incoming log messages.

```sh
$ sudo ufw allow 514/tcp
$ sudo ufw allow 514/udp
```

Then reload the firewall to apply the firewall rule as follows.

```sh
$ sudo ufw reload
```

### 5. Configure the rsyslog client system

The final step is to configure the client system to send log files to the rsyslog server. Login to the client and once again, ensure that the rsyslog daemon is installed and running.

Next, edit the rsyslog configuration file.

```sh
sudo vim /etc/rsyslog.conf
```

And allow preservation of FQDN: Alternatively, to have rsyslog send with the fully-qualified domain name (FQDN, such as system1.example.com) instead of simply the hostname (system1), use the directive:

```text
$PreserveFQDN on
```

Navigate to the very end of the file and add these lines.

```text
#Enable sending system logs over UDP to rsyslog server
*.* @rsyslog-ip-address:514

#Enable sending system logs over TCP to rsyslog server
*.* @@rsyslog-ip-address:514
```

These lines instruct the client to send the log files over both UDP and TCP protocols to the rsyslog server. Note that the first line has a single @ symbol which signifies UDP and the second line has two @@ symbols to signify TCP protocol.

Should the remote server experience any downtime and you want to preserve your logs, you can set the disk queue buffer by appending the lines shown.

Set disk queue when rsyslog server will be down:

```text
$ActionQueueFileName queue
$ActionQueueMaxDiskSpace 1g
$ActionQueueSaveOnShutdown on
$ActionQueueType LinkedList
$ActionResumeRetryCount -1
```

Save and exit the file. Now restart the rsyslog service for the changes to take effect.

```sh
sudo systemctl restart rsyslog
```

At this point, the client system should be sending the log files over to the rsyslog server. Let’s head back to the server and find out.

### 6. View Client’s log files

All the log files (including the servers) are stored in the /var/log/ directory. To view the client’s logs, run the following command:

```sh
$ ls /var/log/
```

The client’s log files will be saved in a directory that corresponds to the hostname of the client system. For me there is a directory with client hostname `dev-client-ubuntusrv`.

You can further view the log files contained in the main log directory.

```sh
$ sudo ls -l /var/log/dev-client-ubuntusrv/
total 20
-rw-r--r-- 1 syslog syslog   96 Jan 20 19:58 dhclient.log
-rw-r--r-- 1 syslog syslog 2871 Jan 20 19:59 loki.log
-rw-r--r-- 1 syslog syslog  465 Jan 20 19:58 rsyslogd.log
-rw-r--r-- 1 syslog syslog   99 Jan 20 19:58 sudo.log
-rw-r--r-- 1 syslog syslog  422 Jan 20 19:58 systemd.log
```

You can tail follow any of the log files to see the content in real time.

### Conclusion

We have successfully installed rsyslog and configured it to allow the sending of log files to the rsyslog server from the client system. You can now configure as many client systems as you wish to send logs to rsyslog server in order to achieve a centralized log management structure.
