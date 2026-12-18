---
title: "Install MariaDB 10 on Rocky/AlmaLinux 8 Using Ansible"
description: "MariaDB 10 install guide on Rocky or AlmaLinux 8 with Ansible: write a playbook to install, start and secure the MariaDB server, then initialize the database."
keywords: ["mysql", "ansible", "rocky-linux", "alma-linux"]
author: Eutychus Towett
type: post
date: 2022-04-23T13:30:48+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-install-and-initialize-mysql-8-on-rocky-linux-8-using-ansible/
categories:
  - Database
tags:
  - ansible
  - mariadb
---
Ansible is an open-source software provisioning, configuration management, and application-deployment tool enabling infrastructure as code.

MySQL is an open-source relational database management system. It's one of the MariaDB is a community-developed, commercially supported fork of the MySQL relational database management system, intended to remain free and open-source software under the GNU General Public License.

Mariadb is commonly installed as part of the popular LAMP or LEMP (Linux, Apache/Nginx, MySQL/MariaDB, PHP/Python/Perl) stack.

In this guide we are going to use install and set up Mariadb 10 in Rocky Linux 8. This guide also works on other RHEL 8 derivatives like Rocky Linux 8 and Alma Linux 8

Also check:

- [Using Ansible to Install and Initialize Mysql 8 on Rocky Linux/Centos](/using-ansible-to-install-and-initialize-mysql-8-on-centos-8/ "Using Ansible to Install and Initialize Mysql 8 on Rocky Linux/Centos") 8
- [How to Install and Set Up mysql 8 on Ubuntu 22.04](/how-to-install-and-set-up-mysql-8-on-ubuntu-22-04/)
- [How to install and configure Mysql 8 on Rocky Linux/Alma Linux 9](/how-to-install-and-configure-mysql-8-on-rocky-linux-alma-linux-9/)
- [How to install and Configure Mysql Server 8 on Fedora 34/35](/how-to-install-and-configure-mysql-server-8-on-fedora-34-35/)
- [Mysql Permissions – Create, Update, Delete Database Users](/mysql-permissions-create-update-delete-database-users/)
- [Install and Setup Nginx, WordPress and Mysql 8 in Centos 8](/install-and-set-up-nginx-wordpress-and-mysql-8-in-centos-8/)
- [Create an RDS instance in terraform with a Mariadb Example](/create-an-rds-instance-in-terraform-with-a-mariadb-example/)

## Creating the Ansible playbook

Before we define our tasks, we have to tell ansible a couple of things:

```yml
---
- name: Install and configure mariadb server on rocky Linux
  hosts: db-srv
  gather_facts: false
  become: true
  vars:
    mariadb_root_password: 'sa1uhAQ2XtDAP8HXUKelp4IWrQ41'
    ansible_python_interpreter: /usr/bin/python3
```

Explaination:

- `name` defines the playbook a descriptive name of what it does, it is not compulsory to have this.
- `hosts` defines the hosts to target as defined in the `hosts` or `hosts.yaml` file defined above.
- `gather_facts` defines whether we want ansible to gather os facts before processing the tasks. in our case we do not want
- `become` defines that we want to execute our tasks as root
- `vars` defines the variables that we want to reuse in our tasks. We defined `mysql_root_password` and `ansible_python_interpreter` in our case

## The ansible tasks

After the section above, we now need to define our tasks. These tasks can either be added in a role or specified as tasks. In our case we will use them as tasks (check the end of this gude for the complete playbook).

### Ensure required sofware is installed

Before proceeding, we want to install all the software that we would need. These includes mariadb specific software `mariadb-server` and `mariadb-devel` and supporting software like python related software that will be used by ansible to connect to and set up the mysql server instance. We use the ansible `dnf` module to do this.

```yml
- name: Upgrade packages
  dnf:
    name: "*"
    state: latest

- name: Ensure required packages are installed
  dnf:
    name:
      - mariadb-server
      - mariadb-devel
      - python39
      - python39-devel
      - python39-pip
      - gcc
    state: latest
```

### Install the required pip modules

Ansible uses the `PyMySQL` module in python3 to connect and set up mysql server. Install it using ansible `pip` module

```yml
- name: Install Required pip modules
  pip:
    name:
      - PyMySQL
    state: present
    executable: pip3
```

#### Start and enable mysql service

Because we want to connect and perform operations in the server, lets start it with this task. Since Rocky Linux uses `systemd` to manage long running processes, lets start and enable mysqld using the ansible `systemd` module:

```yml
- name: Ensure mysql service is running
  systemd:
    name: mariadb
    state: started
    enabled: yes
```

### Ensure the root user can login from the local server

The mysql `root` user is the default admin user who has permissions to all resources in the server. A best practice would be to only enable access through this user`root` in the local system when we are doing admin tasks otherwise create a dedicated user for each connection, i.e. for each app, have a user that has access to that db alone.

```yml
- name: Ensure root user can only login from localhost
  mysql_user:
    login_password: "{{ mariadb_root_password }}"
    check_implicit_admin: yes
    name: root
    host: "{{ item }}"
    password: "{{ mariadb_root_password }}"
    state: present
  with_items:
    - localhost
    - 127.0.0.1
    - ::1
```

In the above task definition:

- the `mysql_root_password` variable will be picked from the `vars` defined earlier
- The `item` is a loop of the values defined in the `with_items` section.
- The `check_implicit_admin` tells ansible to try logging in without password which should work since this is a new install. As part of this, the `password` provided will be set for the root user

### Add `my.cnf` to the home dir

Now that we have set the password in the above task, we would want to supply the password when doing more tasks as the root user. We can provide this in the `~/.my.cnf`, a file that is checked for credentials everytime we run mysql commands.
Create a file `my.cnf.j2` in the current directory:

```yml
[client]
user=root
password={{ mysql_root_password }}
```

Then this is the task to copy to `/root/.my.cnf` since we are running the tasks as the root user.

```yml
- name: Add .my.cnf to user home
  template:
    src: my.cnf.j2
    dest: /root/.my.cnf
```

### Reload privileges

Run the following task to reload privileges for the changes we have made so far to apply:

```yml
- name: Reload privilege tables
  command: |
    mysql -p{{ mariadb_root_password }} -ne "{{ item }}"
  with_items:
    - FLUSH PRIVILEGES
  changed_when: False
```

### Remove anonymous users

Its a good practice to remove anonymous users. Lets do it using this task:

```yml
- name: Remove anonymous users
  command: |
    mysql -p{{ mariadb_root_password }} -ne "{{ item }}"
  with_items:
    - DELETE FROM mysql.user WHERE User=''
  changed_when: False
```

### Dissalow root from loging in remotely

Run the following to remove entries in the `mysql.user` table. This ensure that the root user can only log in locally:

```yml
- name: Disallow root login remotely
  command: |
    mysql -p{{ mariadb_root_password }} -ne "{{ item }}"
  with_items:
    - DELETE FROM mysql.user WHERE User='root' AND Host NOT IN ('localhost', '127.0.0.1', '::1')
  changed_when: False
```

### Remove test database and access to it

Since we do not need the test database, we can remove it with this task:

```yml
- name: Remove test database and access to it
  command: |
    mysql -p{{ mariadb_root_password }} -ne "{{ item }}"
  with_items:
    - DROP DATABASE IF EXISTS test
    - DELETE FROM mysql.db WHERE Db='test' OR Db='test\\_%'
  changed_when: False
```

### Reload privileges to apply changes

To apply the changes we have made above, reload privileges with this task:

```yml
- name: Reload privilege tables
  command: |
    mysql -p{{ mysql_root_password }} -ne "{{ item }}"
  with_items:
    - FLUSH PRIVILEGES
  changed_when: False
```

### Delete the `.my.cnf` that we copied

For security, lets remove the `/root/.my.cnf` file since it contains root access:

```yml
- name: Delete .my.conf
  file:
    path: /root/.my.cnf
    state: absent
```

## Whole playbook

This is the whole playbook with all the tasks:

```yml
---
- name: Install and configure mariadb server on rocky Linux
  hosts: db-srv
  gather_facts: false
  become: true
  vars:
    mariadb_root_password: 'XPBPYyEQ2nofg2TyTjsNTVefMwjNv6BUWtsRNc'
    ansible_python_interpreter: /usr/bin/python3
  tasks:
    - name: Upgrade packages
      dnf:
        name: "*"
        state: latest

    - name: Ensure required packages are installed
      dnf:
        name:
          - mariadb-server
          - mariadb-devel
          - python39
          - python39-devel
          - python39-pip
          - gcc
        state: latest

    - name: Install Required pip modules
      pip:
        name:
          - PyMySQL
        state: present
        executable: pip3

    - name: Ensure mysql service is running
      systemd:
        name: mariadb
        state: started
        enabled: yes

    - name: Ensure root user can only login from localhost
      mysql_user:
        login_password: "{{ mariadb_root_password }}"
        check_implicit_admin: yes
        name: root
        host: "{{ item }}"
        password: "{{ mariadb_root_password }}"
        state: present
      with_items:
        - localhost
        - 127.0.0.1
        - ::1

    - name: Add .my.cnf to user home
      template:
        src: templates/my.cnf.j2
        dest: /root/.my.cnf

    - name: Reload privilege tables
      command: |
        mysql -p{{ mariadb_root_password }} -ne "{{ item }}"
      with_items:
        - FLUSH PRIVILEGES
      changed_when: False

    - name: Remove anonymous users
      command: |
        mysql -p{{ mariadb_root_password }} -ne "{{ item }}"
      with_items:
        - DELETE FROM mysql.user WHERE User=''
      changed_when: False

    - name: Disallow root login remotely
      command: |
        mysql -p{{ mariadb_root_password }} -ne "{{ item }}"
      with_items:
        - DELETE FROM mysql.user WHERE User='root' AND Host NOT IN ('localhost', '127.0.0.1', '::1')
      changed_when: False

    - name: Remove test database and access to it
      command: |
        mysql -p{{ mariadb_root_password }} -ne "{{ item }}"
      with_items:
        - DROP DATABASE IF EXISTS test
        - DELETE FROM mysql.db WHERE Db='test' OR Db='test\\_%'
      changed_when: False

    - name: Reload privilege tables
      command: |
        mysql -p{{ mariadb_root_password }} -ne "{{ item }}"
      with_items:
        - FLUSH PRIVILEGES
      changed_when: False

    - name: Delete .my.conf
      file:
        path: /root/.my.cnf
        state: absent
```

To run the playbook, you need to create the file `setup-mariadb.yaml` with the above content and `hosts.yaml` with the hosts file content then use the following command to execute:

```sh
ansible-playbook -i hosts.yaml setup-mariadb.yaml -vv
```

## Conclusion

In this guide, we were able to use ansible to install Mariadb 10 on a Rocky Linux 8 host using ansible.

Ansible gives us a way to automate the process. This can be used to set up multiple instances in a predictable way using a single command.
