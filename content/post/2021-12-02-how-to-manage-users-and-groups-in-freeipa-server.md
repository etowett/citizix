---
title: How to manage users and groups in FreeIPA Server
description: "Manage users and groups in a FreeIPA server using the ipa CLI: create POSIX and external groups, nest members, set passwords, and delegate with member managers."
author: Eutychus Towett
type: post
date: 2021-12-02T19:18:42+00:00
lastmod: 2026-03-30T09:19:22+00:00
url: /how-to-manage-users-and-groups-in-freeipa-server/
categories:
  - How-To
  - Linux
  - Security
tags:
  - freeipa
  - identity-management
  - ldap
  - kerberos
  - rhel
  - rocky-linux
  - alma-linux
---

**FreeIPA** (Identity Management) centralizes **LDAP** directory data, **Kerberos** authentication, **DNS**, and related policies. After you install a server and obtain an administrative **Kerberos** ticket (**`kinit`**), day‑to‑day work is mostly **users**, **groups**, and optional **HBAC** / **sudo** rules (those are separate topics; this article focuses on **accounts** and **group membership**).

**You will learn how to**

- Authenticate with **`kinit`** and run **`ipa`** commands.
- Create **POSIX**, **non-POSIX**, and **external** groups; assign optional fixed **GIDs**.
- **Find**, **show**, and **delete** groups; add **members** and **nested** groups.
- Create and **lock** users, set **passwords**, and inspect **raw LDAP-style** attributes.
- Use **member managers** (delegated “who can edit membership”).
- **Migrate** local `/etc/passwd` accounts with a safer batch pattern (with caveats).

## Prerequisites

- A working **FreeIPA server** and DNS/realm configuration.
- A client or server where the **`ipa`** CLI is installed (typically an enrolled **IPA client** or the server itself).
- A Kerberos **principal** allowed to run the commands below (usually **`admin`** or another account with sufficient privileges).

**Server setup**

- [How to install and configure FreeIPA on Rocky Linux / CentOS 8](/how-to-install-and-configure-freeipa-on-rocky-linux-centos-8/)
- [How to configure FreeIPA replication on Rocky Linux / Alma Linux / CentOS 8](/how-to-configure-freeipa-replication-on-rocky-linux-alma-linux-centos-8/)

**Clients**

- [How to Install and Configure a FreeIPA Client on Linux](/how-to-install-and-configure-freeipa-client-on-ubuntu-20-04/)

### Kerberos ticket

To proceed, obtain a ticket for an administrative principal (example realm **`IPA.CITIZIX.COM`**—replace with yours):

```sh
kinit admin
klist
```

Default ticket lifetime is commonly **24 hours** (policy-dependent). If `ipa` replies with **“Insufficient access”** or **session errors**, refresh with **`kinit`** again.

---

## Group concepts in FreeIPA

A **group** gathers principals so you can attach **password policies**, **sudo**, **HBAC**, **RBAC** roles, and other policy to many accounts at once. Members can be:

1. **FreeIPA users**
2. **Other FreeIPA groups** (nesting)
3. **External** identities (via **external** groups and trust/AD integration—not fully covered here)

### Group types

| Type                | _POSIX (GID)_ | Typical use                                                   |
| ------------------- | ------------- | ------------------------------------------------------------- |
| **POSIX** (default) | Yes           | Linux login, file ownership, `groups` on clients              |
| **Non-POSIX**       | No            | Policy-only bundles, some trust scenarios                     |
| **External**        | No            | Maps to AD or another source via **external member** commands |

POSIX groups carry **`gidNumber`** for the Linux NSS stack. Design **ID ranges** (especially with **trusts**) so numeric **UIDs/GIDs** never **collide**.

### Built-in groups (common)

- **`admins`** — administrative IPA users (includes **`admin`** by default)
- **`ipausers`** — default shell group for IPA users (membership semantics can vary by version; always check with **`ipa group-show`**)
- **`trust admins`** — manages **Active Directory** trust configuration (name contains a **space**; quote it in shells: **`"trust admins"`**)

When a user joins a group, **policies tied to that group** apply—**membership alone** does not grant shell `sudo` until you configure **sudo rules** and **HBAC**.

---

## Create groups

### POSIX group (default)

```sh
ipa group-add --desc='QA Engineers' qa
```

### Non-POSIX group

```sh
ipa group-add analysts --nonposix --desc='Reporting (non-POSIX)'
```

### External group

Used as part of **trust** workflows; exact nesting into POSIX groups follows IPA docs for your version:

```sh
ipa group-add ad_users_external --external --desc='External membership container'
```

### Custom GID

Pick a **GID** inside an allocated range and avoid clashes with **local** groups on clients:

```sh
ipa group-add ops --desc='Operations' --gid=100500
```

Your IPA build may expose the flag as **`--gid`** or **`--gidnumber`**. Run **`ipa help group-add`** on your server and use the option it documents to avoid ID conflicts in your **ID range**.

Example output (abbreviated):

```text
----------------
Added group "qa"
----------------
  Group name: qa
  Description: QA Engineers
  GID: 1063800004
```

---

## Find and inspect groups

```sh
ipa group-find                    # all (subject to ACLs)
ipa group-find --posix            # POSIX only
ipa group-find --nonposix         # non-POSIX only
ipa group-find --external         # external only
ipa group-find dev                # substring search
ipa group-find --user=jdoe        # groups containing user jdoe
ipa group-find --no-user=jdoe     # groups that do not contain jdoe
ipa group-show qa                 # one group; use real name
```

**Note:** Filtered `ipa group-find` output depends on your **IPA version** and **ACLS**; treat tutorial counts as illustrations.

---

## Group membership (members—not managers)

Add a **user** to a group:

```sh
ipa group-add-member qa --users=jdoe
```

Nest a **group** inside another:

```sh
ipa group-add-member engineering --groups=development
```

Remove a group (only when policy allows):

```sh
ipa group-del qa
```

---

## Member managers (delegation)

**Member managers** can **add/remove members** of a target group **without** being full IPA admins.

Add **`jdoe`** as a **member manager** of **`developers`**:

```sh
ipa group-add-member-manager developers --users=jdoe
```

Allow **`qa`** (a group principal) to **co-manage** **`developers`**:

```sh
ipa group-add-member-manager developers --groups=qa
ipa group-show developers
```

Remove managers:

```sh
ipa group-remove-member-manager developers --users=jdoe
ipa group-remove-member-manager developers --groups=qa
```

---

## Nesting groups

To add **`group_b`** as a **member** of **`group_a`**:

```sh
ipa group-add-member group_a --groups=group_b
```

---

## Remove members from a group

Confirm membership first:

```sh
ipa group-show qa
```

Remove users or nested groups:

```sh
ipa group-remove-member qa --users=jdoe
ipa group-remove-member group_name --users=user1 --users=user2 --groups=nested_group
```

---

## Managing users

### Interactive create

```sh
ipa user-add
```

Follow prompts for first name, last name, login, and so on.

### Non-interactive create (common options)

FreeIPA uses **long options** with double dashes:

| Option       | Meaning                                  |
| ------------ | ---------------------------------------- |
| `--first`    | Given name                               |
| `--last`     | Surname                                  |
| `--cn`       | Full name override                       |
| `--homedir`  | Home directory                           |
| `--shell`    | Login shell                              |
| `--email`    | Mail                                     |
| `--password` | Prompt for initial password              |
| `--random`   | Generate a random password (prints once) |
| `--mobile`   | Mobile number                            |

Example:

```sh
ipa user-add jdoe \
  --first=John \
  --last=Doe \
  --email=jdoe@ipa.example.com \
  --shell=/bin/bash
```

### Password set and change

You do **not** need to delete and recreate a user to set a password. After **`ipa user-add`**, use:

```sh
ipa passwd jdoe
```

Or modify interactively:

```sh
ipa user-mod jdoe --password
```

With **`--password`** on **`user-add`**, IPA prompts during creation:

```sh
ipa user-add jdoe --first=John --last=Doe --password
```

### Lock and unlock

```sh
ipa user-disable jdoe
ipa user-enable jdoe
```

### Search and show

```sh
ipa user-find jdoe
ipa user-show jdoe
ipa user-show --raw jdoe          # LDAP-style attribute names
```

### Modify attributes

General form:

```sh
ipa user-mod LOGIN [options]
```

Example (shell):

```sh
ipa user-mod jdoe --shell=/bin/zsh
```

### Delete user

```sh
ipa user-del jdoe
```

(List multiple logins to remove several accounts in one call.)

---

## Bulk import from local `/etc/passwd` (example)

**Warning:** test on a lab IDM first. **UID/GID collisions**, **weak passwords**, and **wrong GECOS** parsing can cause painful clean-up.

- Prefer **SSSD** + **migration mode** or a proper **IDM migration** plan for production.
- The following only illustrates iterating **local** users in a **four-digit UID** range (adjust **`awk`** bounds to match your policy).

```sh
#!/usr/bin/env bash
set -euo pipefail

while IFS=: read -r login _ uid _ _ gecos _; do
  [[ "$uid" =~ ^[0-9]+$ ]] || continue
  (( uid >= 1000 && uid < 10000 )) || continue

  first="${gecos%%,*}"
  first="${first%% *}"
  last="${gecos#* }"
  [[ -n "$first" ]] || first="$login"
  [[ -n "$last" ]] || last="$login"

  if ipa user-show "$login" &>/dev/null; then
    echo "skip existing: $login"
    continue
  fi

  ipa user-add "$login" --first="$first" --last="$last" --random
done < /etc/passwd
```

Use **`ipa passwd`** or force **change on first login** via **password policy** after import. **Never** pipe meaningless data into **`ipa user-add`**; authentication must be deliberate.

---

## Operational tips

- **Principle of least privilege:** grant **`admin`** only where needed; use **roles** and **member managers** for help-desk tasks.
- **ID ranges:** document POSIX **UID/GID** ranges for **IPA**, **trusts**, and **manual** assigns (`--gidnumber`).
- **Quotes:** group names with spaces need shell quoting (`"trust admins"`).
- **Next steps:** tie groups to **HBAC rules** (who may log in where) and **sudo** rules (what they may run).

---

## Conclusion

With **`kinit`** and the **`ipa`** CLI you can **create** POSIX and policy groups, **delegate** membership with **member managers**, **nest** groups, and **lifecycle** user accounts (password, lock, delete). Pair this workflow with **clients enrolled** via **ipa-client-install**, **SSSD**, and **central password policy** so Linux hosts honor the same identities you manage in FreeIPA.

If you want a follow-up article on **HBAC**, **sudo**, or **host enrollment** patterns on Rocky/Alma 9, say which scenario you care about first.
