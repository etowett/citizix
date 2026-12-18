---
title: How to Install Manjaro Gnome step by step with screenshots
author: Eutychus Towett
type: post
date: 2021-09-01T20:53:10+00:00
lastmod: 2026-07-28T09:46:24+00:00
url: /install-manjaro-21-gnome-step-by-step-with-screenshots/
description: "Install Manjaro 21 GNOME with this step-by-step screenshot guide: download the ISO, create a bootable USB, configure UEFI, run Calamares, and tweak post-setup."
image: /android-chrome-512x512.png
categories:
  - Linux
tags:
  - arch-linux
  - linux
  - manjaro
---

In this guide, we’ll walk through the process of installing Manjaro 21 GNOME, step by step, with clear instructions and tips for common pitfalls.

Manjaro is a popular, beginner‑friendly Linux distribution based on Arch Linux. It uses a rolling release model and ships with sensible defaults, making it easy to install and get productive quickly. If you want a polished GNOME desktop with access to Arch’s vast repositories, Manjaro GNOME is a great choice.

<!--more-->

## Prerequisites

- 2 GB RAM (4 GB recommended)
- 20 GB free disk space (40+ GB recommended)
- 64‑bit CPU
- Stable internet connection (for updates during/after installation)
- A USB drive (8 GB or larger) to create a bootable installer
- Optional: Virtualization software like [VirtualBox](https://www.virtualbox.org/) or [VMware](https://www.vmware.com/in.html)

Tip: On modern systems, ensure UEFI is enabled. If Secure Boot is on, consider disabling it for a smoother install.

## Download Manjaro GNOME ISO

- Official download page: <https://manjaro.org/download/>
- After downloading, verify the checksum to ensure integrity:

```bash
# From the directory containing the ISO and checksum files
sha256sum -c manjaro-gnome-*.iso.sha256
```

## Create a Bootable USB

Use any of the following tools to write the ISO to your USB drive:

- [Balena Etcher](https://www.balena.io/etcher/) (Windows/macOS/Linux) — simple and reliable
- [Rufus](https://rufus.ie/en/) (Windows)
- [Ventoy](https://www.ventoy.net/en/index.html) (multi‑ISO USB; Windows/Linux)
- Linux CLI (replace `/dev/sdX` with your USB device):

```bash
sudo dd if=manjaro-gnome-*.iso of=/dev/sdX bs=4M status=progress conv=fsync
```

Eject the USB safely when done.

## Boot From USB

1. Plug the USB into your PC.
2. Enter your firmware boot menu (often F2/F10/F12/Del at startup) and choose the USB drive.
3. At the Manjaro boot screen, select “Boot with open source drivers.” If you have an NVIDIA GPU and encounter issues, try the proprietary drivers option.

## Install Manjaro GNOME (Calamares Installer)

1. Once in the live desktop, click “Launch Installer.”
2. Select language and click Next.
3. Choose your region/time zone, then Next.
4. Pick your keyboard layout, then Next.
5. Partitioning:
   - Erase disk: simplest for single‑boot. Optionally enable “Swap (with hibernation).”
   - Manual partitioning: useful for dual‑boot. Ensure an EFI system partition (~300 MB, FAT32, mount `/boot/efi`) if using UEFI.
6. Create your user account and set a strong password. You can reuse it for admin (`sudo`).
7. Review the summary and click Install.
8. Wait for installation to complete (a few minutes).
9. Reboot when prompted, removing the USB drive.
10. Log in to your new Manjaro GNOME desktop.

## Post‑Installation Tips

- Update the system:

```bash
sudo pacman -Syu
```

- Enable AUR access via an AUR helper like `yay`:
  - See: [Install yay (AUR helper) in Manjaro/Arch Linux](/how-to-install-yayaur-helper-in-manjaro-arch-linux/)
- Install GNOME extensions and tweak settings with `gnome-tweaks`.
- Set your preferred shell, fonts, and themes.

## Troubleshooting & FAQs

- Black screen after boot:
  - Try the proprietary drivers option at the boot menu (NVIDIA systems), or add the `nomodeset` kernel parameter temporarily.
- Installer can’t see Windows or other OS:
  - Use manual partitioning. Ensure the disk uses GPT with an EFI System Partition for UEFI setups.
- “Installation failed” midway:
  - Recreate the USB with Etcher/Rufus and re‑verify the ISO checksum.
- Wi‑Fi not showing:
  - Plug in Ethernet temporarily. After install, update the system and install the appropriate drivers/firmware.
- Secure Boot issues:
  - Disable Secure Boot in BIOS/UEFI, or enroll keys if you prefer to keep it enabled.

## Related Guides

- [Install Go (Golang) on Arch Linux/Manjaro](/how-to-install-go-golang-in-arch-linux-manjaro/)
- [Install Fedora 34 GNOME with screenshots](/install-fedora-34-workstation-step-by-step-with-screenshots/)
- [Install Debian 11 GNOME with screenshots](/install-debian-11-gnome-step-by-step-with-screenshots/)
- [Install Fedora 35 GNOME with screenshots](/how-to-install-fedora-35-gnome-step-by-step-with-screenshots/)
- [Things to do after a fresh Fedora install](/things-to-do-on-a-fresh-fedora-34-desktop-install)

## Conclusion

You’ve successfully installed Manjaro 21 GNOME. With rolling updates, access to the AUR, and a polished GNOME experience, Manjaro is an excellent daily‑driver. Update your system, install your favorite tools, and enjoy your new desktop!
