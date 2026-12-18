---
title: How to install Fedora 35 Gnome step by step with screenshots
description: "Install Fedora 35 Workstation with GNOME 41 step by step: download the ISO, make a bootable USB, partition the disk, and run the installer with screenshots."
author: Eutychus Towett
type: post
date: 2021-11-03T19:25:48+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-fedora-35-gnome-step-by-step-with-screenshots/
categories:
  - How-To
  - Linux
tags:
  - fedora
---
Fedora 35 stable version has finally arrived! The most notable of the improvements is the inclusion of the recently-released Gnome 41. You can get Fedora Workstation 35 now from [the official website](https://getfedora.org/workstation/download/), or upgrade your existing install using GNOME Software or through the terminal with [*dnf system-upgrade*](https://docs.fedoraproject.org/en-US/quick-docs/dnf-system-upgrade/). This article describes how to install Fedora 35 Workstation step by step with screenshots.

Fedora is a free and open source Linux distribution developed by the community-supported Fedora Project which is sponsored primarily by Red Hat. Fedora comes in several Desktop and Server flavors.

Fedora works mainly as an upstream distribution for Centos 8 Steam and Red Hat Enterprise Linux. This means that with Fedora comes the latest Linux Kernel and packages with cutting edge features and applications.

The Fedora Workstation installation file can be downloaded from the Fedora workstation page [here](https://fedoraproject.org/workstation/download). The Fedora Workstation image, comes with the GNOME desktop by default. You can install it and then change your environment afterwards installing additional packages if you want omething else or you can download a spin image which will give you a different environment out of the box.

The Fedora desktop Edition comes in many other flavours, check this page on Fedora Spins [here](https://spins.fedoraproject.org/ "Fedora Spins"). Here is a list of some of them:

- KDE Plasma Desktop
- XFCE Desktop
- LXQT Desktop
- Mate - Compiz Desktop
- Cinnamon Desktop
- LXDE Desktop
- Soas Desktop
- i3 Tiling Windows Manager

#### Related Content

- [How to Install Fedora 34 Gnome Step by step with screenshots](/install-fedora-34-workstation-step-by-step-with-screenshots/ "Install Fedora 34")
- [Install Debian 11 gnome step by step with screenshots](/install-debian-11-gnome-step-by-step-with-screenshots/ "Install Debian 11 Gnome")
- [Things to do on a Fresh Fedora 34 Desktop Install](/things-to-do-on-a-fresh-fedora-34-desktop-install "Things to do on a fresh Fedora install")
- [How to Install Manjaro Gnome step by step with screenshots](/install-manjaro-21-gnome-step-by-step-with-screenshots/)

#### System Requirements

- 2GB RAM
- 20 GB of Hard disk space
- Minimum of 2 GHz processor
- Internet connection
- If you are trying the software, you need a Virtualization software, such as [VirtualBox](https://www.virtualbox.org/), [Shells](https://www.shells.com/l/en-US/), or [VMware](https://www.vmware.com/in.html)
- A bootable USB stick of Debian

### Downloading the ISO and making it bootable

To get the latest of Fedora 34 workstation, head over to the Fedora Workstation page here <https://fedoraproject.org/workstation/download> and download the ISO file for your system. I downloaded the `Fedora 34: x86_64 DVD ISO` for my system.

If you prefer to use torrents to download instead, Fedora provides a torrents page here <https://torrent.fedoraproject.org/> with all the Fedora Spins. Search for the Workstation file and begin downloading with your favourite torrent client.

After the download is complete, create a Live USB using any utility of your choice. Popular utilities include:

- [Etcher](https://www.balena.io/etcher/) - can be used in Mac, Windows and Linux to create a bootable Live USB
- [Unetbootin](https://unetbootin.github.io/) - can be used in Mac, Windows and Linux to create a bootable Live USB
- [Rufus](https://rufus.ie/en/) - another tool that can be used

Plug in the Live USB you created in your system and change BIOS settings to boot from it.

### Installig Fedora 35

- When you boot from the installation media, you will be given an option to start the Fedora Workstation Live or test the media. If you do nothing it will default to starting the Fedora Workstsation Live. Press enter to boot to the Live media

- When you click enter, the disk will be checked to ensure everything is healthy before proceeding with the installation. If everything is OK, the installation will proceed. The Live CD will boot into Fedora Desktop Environment. A dialog will pop up asking you to choose whether you want to just try the Fedora Workstation or to proceed with installation. Since we want to install Fedora in our system, click on the Install to hardrive button to begin the instalation process.

- On the next step, choose the language to use when installing. The default English is fine for me so I just click Continue to proceed with the installation.

- The next page contains an installation summary. Click on the timezone to choose your prefered timezone. Click on the Installation Destination to configure disk partitioning. By default, Automatic Partitioning will be selected.

- For the Installation Destination, you can opt to go with custom partitioning and choose your partitions if you want a custom set up. In this guide we will stick to Automatic for storage Configuration. Click Done to go back to the Summary page and then Click on **Begin Installation**.

- The Installer will start configuring and installing the system. It will install the software, Install bootloaders, Configure system and Configure Initramfs. You will see a progress bar informing you what is happening:

- Once the installation is complete, you will be asked to reboot the system and remove the installation disk. When you reboot the instance you are welcomed by this screen. This next steps will guide you through the initial set up. Click Start Setup to Proceed.

- In the next section, you will configure your privacy settings. Choose whether you want to enable Location Services and Automatic Problem Reporting

- Next, choose whether you want to connect to any online accounts, i.e. google, nextcloud, microsoft, facebook. Click Skip if you don't want to connect.

Finally Set Up an Admin user account by supplying the Full Name and Username:

Then set up a strong password for the user

Once all those steps are complete, you will get this final step informing you that the set up is all done

## Closing note

In this guide, we went though the steps of installing Fedora 35 Workstation with screenshots.
