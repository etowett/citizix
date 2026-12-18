---
title: "Install an FTP Server on Rocky/AlmaLinux 9 with vsftpd"
description: "Install an FTP server on Rocky and Alma Linux 9 with VSFTPD: set up the Very Secure FTP daemon for fast, stable and secure file transfers over the FTP protocol."
author: Eutychus Towett
type: post
date: 2022-10-10T19:35:49+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-an-ftp-server-on-rocky-alma-linux-9-with-vsftpd/
categories:
  - How-To
  - Linux
tags:
  - sftp
  - vsftpd

---
Vsftpd is a GPL licensed FTP server for UNIX systems, including Linux. It stands for Very Secure File Transfer Protocol Daemon. It is stable, secure and extremely fast.

FTP stands for File Transfer Protocol. It has been a standard method for transferring files between computers for decades.

In this guide we will learn how to install an SFTP server in Rocky linux 9 using vsftp for transferring files between client and server quickly and securely via the FTP protocol.

Related content:

  * [How to set up an SFTP server on Alma/Rocky Linux Server 9](/how-to-set-up-an-sftp-server-on-alma-rocky-linux-server-9/)
  * [How to install and set up sftp server in Ubuntu 20.04](/how-to-install-and-set-up-sftp-server-in-ubuntu-20-04/)
  * [How to set up an SFTP server on OpenSUSE Leap 15.3 Server](/how-to-set-up-an-sftp-server-on-opensuse-leap-15-3-server/)
  * [How to set up an SFTP server on Rocky Linux/CentOS 8 Server](/how-to-set-up-an-sftp-server-on-centos-8-rhel-8-server/)

### Ensure that the server is updated {#ensure-that-the-server-is-updated}

Before proceeding, let us make sure that our server has updated packages. Use this command:

```sh
sudo dnf update -y
```

### Install vsftpd {#install-vsftpd}

VSFTPD is available in the default Rocky linux repos. Install it using this command:

```sh
sudo dnf install -y vsftpd
```

When prompted, type&nbsp;**`Y`**&nbsp;to allow the operation to complete.

### Start and enable the service {#start-and-enable-the-service}

The vsftpd service will not be started by default. Start it using this command:

```sh
sudo systemctl start vsftpd
```

Confirm that the service is up and running

```sh
$ sudo systemctl status vsftpd
● vsftpd.service - Vsftpd ftp daemon
     Loaded: loaded (/usr/lib/systemd/system/vsftpd.service; disabled; vendor preset: disabled)
     Active: active (running) since Mon 2022-10-10 19:33:34 UTC; 13s ago
    Process: 234950 ExecStart=/usr/sbin/vsftpd /etc/vsftpd/vsftpd.conf (code=exited, status=0/SUCCESS)
   Main PID: 234951 (vsftpd)
      Tasks: 1 (limit: 21385)
     Memory: 704.0K
        CPU: 4ms
     CGroup: /system.slice/vsftpd.service
             └─234951 /usr/sbin/vsftpd /etc/vsftpd/vsftpd.conf

Oct 10 19:33:34 unstable-rockysrv systemd[1]: Starting Vsftpd ftp daemon...
Oct 10 19:33:34 unstable-rockysrv systemd[1]: Started Vsftpd ftp daemon.
```

Finally, enable the service to start on boot:

```sh
sudo systemctl enable vsftpd
```

### Enable the service in firewall {#enable-the-service-in-firewall}

If you have firewalld installed and enabled, use these commands to allow the ftp service:

```sh
sudo firewall-cmd --zone=public --permanent --add-port=21/tcp
sudo firewall-cmd --zone=public --permanent --add-service=ftp
sudo firewall-cmd –-reload
```

### Configuring VSFTPD {#configuring-vsftpd}

The default vsftpd configuration file is located in the ` /etc/vsftpd/vsftpd.conf` path. Before editing the file, let us backup the file so we can revert to the original if something doesn’t go as expected.

```sh
sudo cp /etc/vsftpd/vsftpd.conf /etc/vsftpd/vsftpd.conf.bk
```

Next, open the file with your favourite text editor. I am using vim:

```sh
sudo vim /etc/vsftpd/vsftpd.conf
```

First, let us set our FTP server to disable anonymous users and allow local users.

Find the following entries in the configuration file, and edit them to match the following:

```text
anonymous_enable=NO
local_enable=YES
```

Anonymous access is a risky – you should avoid it unless you understand the risks.

Next, allow a logged-in user to upload files to your FTP server. Let us enable write access with this lin:

```text
write_enable=YES
```

Limit FTP users to their own home directory. This is often called&nbsp;_**jail**&nbsp;_or [**chroot jail**](https://phoenixnap.com/kb/chroot-jail). Find and adjust the entry to match the following:

```text
chroot_local_user=YES
allow_writeable_chroot=YES
```

The&nbsp;**vsftpd**&nbsp;utility provides a way to create an approved user list. To manage users this way, find the&nbsp;**`userlist_enable`**&nbsp;entry, then edit the file to look as follows:

```text
userlist_enable=YES
userlist_file=/etc/vsftpd/user_list
userlist_deny=NO
```

You can now edit the&nbsp;**/etc/vsftpd/user_list**&nbsp;file, and add your list of users. (List one per line.) The&nbsp;**`userlist_deny`**&nbsp;option lets you specify users to be included; setting it to&nbsp;**`yes`**&nbsp;would change the list to users that are blocked.

Once you’re finished editing the configuration file, save your changes. Restart the&nbsp;**vsftpd**&nbsp;service to apply changes:

```sh
sudo systemctl restart vsftpd
```

### Create a New FTP User {#ftoc-heading-4}

To create a new FTP user enter the following:

```sh
sudo adduser ftpuser0
sudo passwd ftpuser0
```

The system should prompt you to enter and confirm a password for the new user.

Add the new user to the&nbsp;**userlist**:

```sh
echo "ftpuser0" | sudo tee –a /etc/vsftpd/user_list
```

Create a directory for the new user, and adjust permissions:

```sh
sudo mkdir -p /home/ftpuser0/ftp/upload
sudo chmod 550 /home/ftpuser0/ftp
sudo chmod 750 /home/ftpuser0/ftp/upload
sudo chown -R ftpuser0: /home/ftpuser0/ftp
```

This creates a&nbsp;**/_home/ftpuser0_**&nbsp;directory for the new user, with a special directory for uploads. It sets permissions for uploads only to the /uploads directory.

Now, you can log in to your FTP server with the user you created:

```sh
ftp 10.2.11.7
```

Replace this IP address with the one from your system. You can find your IP address in Linux with the &nbsp;**`ip addr`**&nbsp; command.

The system should prompt you for a username – enter whatever username you created earlier. Type the password, and the system should log you in.

### Testing FTP Connection {#testing-ftp-connection}

To test the FTP server locally, use the command:

```sh
$ ftp localhost
Trying ::1...
Connected to localhost (::1).
220 (vsFTPd 3.0.3)
Name (localhost:rocky): rocky
331 Please specify the password.
Password:
230 Login successful.
Remote system type is UNIX.
Using binary mode to transfer files.
ftp>
```

### Conclusion {#conclusion}

We have managed to set up our own ftp server. You should be able to login to your server via FTP and start transferring files. You can use an FTP client like Filezilla to finally access your FTP server with the different accounts created and start transferring files.
