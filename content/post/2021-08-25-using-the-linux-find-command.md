---
title: Using the Linux find command – Usage with examples
description: "Linux find command tutorial: locate and manage files by name, extension, size, or permissions, and run actions like grep and delete on the matches found."
author: Eutychus Towett
type: post
date: 2021-08-25T10:00:19+00:00
url: /using-the-linux-find-command/
categories:
  - Linux
tags:
  - linux
---

The Linux find command is a built in powerful tool that can be used to locate and manage files and directories based on a wide range of search criteria.For example, we can find files by their name, extension, size, permissions, etc.

## Common Find commands

Searching for a file by name

```sh
find . -name data.txt
```

Find files larger than 100mb in the current dir:

```sh
find . -xdev -type f -size +100M
```

Searching for a specific file in a directory

```sh
find ./data -name tests*
```

Find files by extension:

```sh
find . -name *.jpg
```

Find files or directories with certain names:

```sh
# find only files, we need to use the -f option:
find ./ -type f -name "results*"

# To find only directories, we need to use the -d option:
find ./ -type d -name "results*"
```

Find files in multiple directories

```sh
find ./src ./res -name app*.* -type f
```

Find files containing a certain text

```sh
find ./src -type f -exec grep -l -i "getall" {} ;
```

Find files by size
We can even find files by different sizes. Size options are:

- `c` - bytes
- `k` - kilobytes
- `M` - Megabytes
- `G` - Gigabytes

Example

```sh
find / -size 10M
```

Find and delete specific files

```sh
find . -type f -name "temp*" -exec rm {} ;
```
