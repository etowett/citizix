---
title: How to Set Up NFS Server and Client on Ubuntu 22.04/24.04
description: "Set up an NFS server and client on Ubuntu 22.04/24.04: install nfs-kernel-server, define exports, open the firewall, mount shares and persist them in fstab."
author: Eutychus Towett
type: post
date: 2022-01-21T14:09:54+00:00
lastmod: 2026-11-01T05:38:03+00:00
url: /how-to-set-up-nfs-server-and-client-on-ubuntu-20-04/
categories:
  - Linux
tags:
  - nfs
  - ubuntu
---

NFS (Network File System) is a distributed file system protocol that allows a user on a client computer to access files over a computer network much like local storage is accessed. It is a popular, cross-platform and distributed file system protocol used to export local file systems over the network so that clients can share directories and files with others over a network and interact with them as though they are mounted locally. This distributed file system protocol allows a user on a client computer to access files over a network in the same way they would access a local storage file. Because it is an open standard, anyone can implement the protocol.

Ubuntu supports NFS version 3 (NFSv3) and 4 (NFSv4). The default NFS version is 4.2 which features support for Access Control Lists (ACLs), server-side copy, sparse files, space reservation, labeled NFS, layout enhancements, and much more.

In this guide, we will learn how to install and configure the NFS Server and NFS client on Ubuntu 22.04 and 24.04 LTS.

> This guide was first written for Ubuntu 20.04, which reached the end of standard support in May 2025. The same steps work on 20.04, 22.04 and 24.04; the one difference, where the NFS configuration file lives, is called out in step 5.

Related posts:

- [How to Set Up NFS Server and Client on Rocky/Alma Linux 8](/how-to-set-up-nfs-server-and-client-on-rocky-alma-linux-8/ "How to Set Up NFS Server and Client on Rocky/Alma Linux 8")
- [How to Set Up NFS Server and Client on Debian 12](/how-to-set-up-nfs-server-and-client-on-debian-12/ "How to Set Up NFS Server and Client on Debian 12")
- [How to Configure NFS as Kubernetes Persistent Volume Storage](/how-to-configure-nfs-as-kubernetes-persistent-volume-storage/ "How to Configure NFS as Kubernetes Persistent Volume Storage")
- [How to Install and Configure Samba File Sharing on Ubuntu 20.04](/how-to-install-and-configure-samba-file-sharing-on-ubuntu-20-04/ "How to Install and Configure Samba File Sharing on Ubuntu 20.04")

## Prerequisites

- Updated Ubuntu 22.04 or 24.04 server to be used as the server and another one for the client
- Connectivity from the servers
- Sudo access from the servers

## Table of contents

1. Ensure the server is updated
2. Install the NFS packages
3. Starting and enabling the NFS server
4. Enabling the NFS service on Firewall
5. Configuring exports on NFS server
6. Setting up NFS client systems

## 1. Ensuring that the server is up to date

Before proceeding, let us ensure that the server is up to date. Use this command to achieve this:

```sh
sudo apt update
sudo apt upgrade -y
```

## 2. Install the NFS packages

The package `nfs-kernel-server` provides NFS services for Ubuntu. The NFS server package provides user-space support needed to run the NFS kernel server. To install the package, run:

```sh
sudo apt install -y nfs-kernel-server
```

On Ubuntu, NFS version 2 is disabled by default. Versions 3 and 4 are enabled. Verify the installed version using this command:

```sh
$ sudo cat /proc/fs/nfsd/versions
-2 +3 +4 +4.1 +4.2
```

## 3. Starting and enabling the NFS server

Once the NFS packages are installed successfully, the NFS server will be started. Confirm the status of the service with this command:

```sh
$ sudo systemctl status nfs-server
● nfs-server.service - NFS server and services
     Loaded: loaded (/lib/systemd/system/nfs-server.service; enabled; vendor preset: enabled)
     Active: active (exited) since Mon 2022-01-17 19:24:54 UTC; 1min 40s ago
   Main PID: 20614 (code=exited, status=0/SUCCESS)
      Tasks: 0 (limit: 4624)
     Memory: 0B
     CGroup: /system.slice/nfs-server.service

Jan 17 19:24:52 dev-ubuntusrv.inv.re systemd[1]: Starting NFS server and services...
Jan 17 19:24:54 dev-ubuntusrv.inv.re systemd[1]: Finished NFS server and services.
```

The above output shows that the service was started successfully. To enable the service to start at system boot, use this command:

```sh
sudo systemctl enable nfs-server
```

Please note that the other services that are required for running an NFS server or mounting NFS shares such as `nfsd`, `nfs-idmapd`, `rpcbind`, `rpc.mountd`, `lockd`, `rpc.statd`, `rpc.rquotad` and `rpc.idmapd` will be started automatically.

## 4. Enabling the NFS Service in Firewall

If you are installing NFS Server on a remote Ubuntu server that is protected by a firewall, you’ll need to enable traffic on the NFS port (TCP 2049):

```sh
sudo ufw allow nfs
```

That opens the port to every host. To allow only your client network, scope the rule instead:

```sh
sudo ufw allow from 10.70.5.0/24 to any port nfs
```

Port 2049 is all an NFSv4 mount needs. The `showmount` command used in step 6 talks to `rpcbind` (port 111) and `mountd` instead, so it times out if the firewall only allows 2049, even though the mount itself works.

Verify the change:

```sh
sudo ufw status
```

## 5. Configuring exports on NFS server

On Ubuntu 20.04, NFS server configuration is defined in the `/etc/default/nfs-kernel-server` and `/etc/default/nfs-common` files. From Ubuntu 22.04 onwards, all NFS services read a single file, `/etc/nfs.conf`, and you put overrides in `*.conf` snippets under `/etc/nfs.conf.d/`. Run `nfsconf --dump` to see the effective settings. The default settings are sufficient for most situations.

Let us create file systems to export or share on the NFS server. We will create two file systems to share, `/mnt/nfs_shares/files` for shared files and `/mnt/nfs_shares/backup` for backups.

Let us create the directories on the server:

```sh
sudo mkdir -p /mnt/nfs_shares/files
sudo mkdir -p /mnt/nfs_shares/backup
```

Confirm

```sh
$ sudo ls /mnt/nfs_shares
backup	files
```

Then add the above filesystems in the exports file `/etc/exports` in the NFS server to determine the local file systems that are exported to the NFS clients.

Open the exports file with your text editor

```sh
sudo vim /etc/exports
```

Then add this content:

```text
/mnt/nfs_shares/files   10.70.5.170(rw,sync)
/mnt/nfs_shares/backup  10.70.5.0/24(rw,sync,no_all_squash,root_squash)
```

These are the export options that can be used:

- **rw**&nbsp;– allows both read and write access on the file system.
- **sync**&nbsp;– tells the NFS server to write operations (writing information to the disk) when requested (applies by default).
- **all_squash**&nbsp;– maps all UIDs and GIDs from client requests to the anonymous user.
- **no_all_squash**&nbsp;– used to map all UIDs and GIDs from client requests to identical UIDs and GIDs on the NFS server.
- **root_squash**&nbsp;– maps requests from root user or UID/GID 0 from the client to the anonymous UID/GID.

Once the file systems are defined in the exports file, we need to run the `exportfs` command for them to be exported. The exportfs can be run with the `-a` flag meaning export or unexport all directories, `-r` meaning reexport all directories, synchronizing&nbsp;**/var/lib/nfs/etab**&nbsp;with&nbsp;**/etc/exports**&nbsp;and files under&nbsp;**/etc/exports.d**, and&nbsp;**-v**&nbsp;enables verbose output.

```sh
sudo exportfs -arv
```

This is the output on my server

```sh
$ sudo exportfs -arv
exporting 10.70.5.170:/mnt/nfs_shares/files
exporting 10.70.5.0/24:/mnt/nfs_shares/backup
```

To display the current export list, run the following command. Please note that the exportfs table also applies some default options that are not explicitly defined:

```sh
$ sudo exportfs  -s
/mnt/nfs_shares/files  10.70.5.170(sync,wdelay,hide,no_subtree_check,sec=sys,rw,secure,root_squash,no_all_squash)
/mnt/nfs_shares/backup  10.70.5.0/24(sync,wdelay,hide,no_subtree_check,sec=sys,rw,secure,root_squash,no_all_squash)
```

## 6. Setting up NFS Client systems

Now that we have configured the exports on the server, we can access them from the client system. Login to the client system and install the necessary packages to allow NFS shares to be accessed.

On RHEL based systems:

```sh
sudo dnf install -y nfs-utils nfs4-acl-tools
```

On Debian/Ubuntu based distros:

```sh
sudo apt install nfs-common nfs4-acl-tools
```

We can then run the showmount command to show mount information for the NFS Server. The command outputs exported filesystems on the server

```sh
showmount -e 10.70.5.221
```

Output

```sh
$ showmount -e 10.70.5.221
Export list for 10.70.5.221:
/mnt/nfs_shares/backup 10.70.5.0/24
/mnt/nfs_shares/files  10.70.5.170
```

Create a local file system directory for mounting the remote NFS file systems and mount it as an nfs file system

```sh
mkdir -p ~/backups
mkdir -p ~/nfs_files
sudo mount -t nfs  10.70.5.221:/mnt/nfs_shares/backup ~/backups
sudo mount -t nfs  10.70.5.221:/mnt/nfs_shares/files ~/nfs_files
```

We can then confirm that the remote file system has been mounted by running the&nbsp;**mount**&nbsp;command and filter&nbsp;**nfs**&nbsp;mounts.

```sh
sudo mount | grep nfs
```

Output on my machine

```sh
$ sudo mount | grep nfs
rpc_pipefs on /var/lib/nfs/rpc_pipefs type rpc_pipefs (rw,relatime)
10.70.5.221:/mnt/nfs_shares/backup on /home/ubuntu/backups type nfs4 (rw,relatime,vers=4.2,rsize=524288,wsize=524288,namlen=255,hard,proto=tcp,timeo=600,retrans=2,sec=sys,clientaddr=10.70.5.170,local_lock=none,addr=10.70.5.221)
10.70.5.221:/mnt/nfs_shares/files on /home/ubuntu/nfs_files type nfs4 (rw,relatime,vers=4.2,rsize=524288,wsize=524288,namlen=255,hard,proto=tcp,timeo=600,retrans=2,sec=sys,clientaddr=10.70.5.170,local_lock=none,addr=10.70.5.221)
```

To make the mounts persist after a system reboot, add the entries to the `/etc/fstab` file:

```sh
echo "10.70.5.221:/mnt/nfs_shares/backup     /home/ubuntu/backups  nfs     defaults 0 0" | sudo tee -a /etc/fstab
echo "10.70.5.221:/mnt/nfs_shares/files     /home/ubuntu/nfs_files  nfs     defaults 0 0" | sudo tee -a /etc/fstab
```

Check the entries before you reboot. `mount -a` mounts everything in `/etc/fstab` that is not already mounted and prints an error for any line that is wrong:

```sh
sudo mount -a
```

Lastly, test if&nbsp;**NFS**&nbsp;setup is working fine by creating a file on the server and check if the file can be seen in the client.

On the server:

```sh
sudo touch /mnt/nfs_shares/files/file_on_server.txt
```

Then on the client machine confirm

```sh
$ ls ~/nfs_files/
file_on_server.txt
```

You can also do the reverse. On the client:

```sh
touch ~/nfs_files/file_on_client.txt
```

Then on the server confirm:

```sh
$ ls /mnt/nfs_shares/files/
file_on_client.txt  file_on_server.txt
```

To unmount the remote file systems on the client side, unmount the local mount points:

```sh
sudo umount ~/nfs_files
sudo umount ~/backups
```

Please note that you cannot unmount the remote file system while a shell or process is using it (`umount` reports `target is busy`).

## Conclusion

In this guide we managed to install and configure an NFS server and client on Ubuntu 22.04/24.04.
