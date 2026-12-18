---
title: How to Install Kvm In Ubuntu 20.04
description: "Install KVM on Ubuntu 20.04: verify Intel VMX or AMD SVM support, install qemu-kvm and libvirt packages, add your user to the libvirt group and use virsh."
author: Eutychus Towett
type: post
date: 2021-08-30T19:00:53+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-kvm-in-ubuntu-20-04/
categories:
  - Linux
  - Virtualization
tags:
  - kvm
  - linux
  - ubuntu
  - virtualization

---
Run the following egrep command to verify that Intel VMX or AMD SVM supported on your CPU:

```bash
egrep --color 'vmx|svm' /proc/cpuinfo
```

Install kvm

```bash
sudo apt install qemu-kvm libvirt-clients libvirt-daemon-system bridge-utils libguestfs-tools genisoimage virtinst libosinfo-bin
```

Allow normal user to manage virtual machine

```bash
# Add user to libvirt and libvirt-qemu:
sudo usermod -aG libvirt ${USER}
sudo usermod -aG libvirt-qemu ${USER}

# Verify
id
```

you need to use the following command to connect to KVM server:

```bash
virsh --connect qemu:///system
virsh --connect qemu:///system command
virsh --connect qemu:///system list --all
```

To see current networking setting for KVM, run:

```bash
sudo virsh net-list --all
```
