#!/usr/bin/env python3
"""
Strip WordPress migration artifacts from citizix posts, phase by phase.

Roughly 56% of content/post/ still carried markup left by the WordPress export:
raw <pre class="wp-block-code"> blocks instead of Markdown fences, HTML entities
where literal characters belong, raw <a> anchors, and dead front matter from a
retired theme. Raw <pre> bypasses Hugo's Chroma highlighter entirely, so those
blocks could never syntax-highlight; entities inside a fenced block are worse,
because Markdown does not decode them and they render literally on the page.

This script is the auditable apply step for that cleanup, and it stays in the
repo so the same drift can be re-detected later:

    uv run --project scripts scripts/decruft.py                  # audit everything
    uv run --project scripts scripts/decruft.py --phase raw-code # audit one phase
    uv run --project scripts scripts/decruft.py --apply          # write all phases
    uv run --project scripts scripts/decruft.py --phase raw-code --apply
    uv run --project scripts scripts/decruft.py --path content/post/x.md --diff

Phases run in a fixed order and are NOT commutative -- entities must be decoded
inside existing fences before raw <pre> is converted, and prose entities only
after every HTML wrapper is gone. --phase runs a single phase; the default runs
all of them in order.

Safety, mirroring seo_fix.py / seo_apply.py:
  * DRY-RUN by default. Nothing is written without --apply.
  * Every modified file is copied to --backup-dir first.
  * Idempotent: a second run over clean content is a no-op.
  * Never edits inside a fenced code block except in the two phases whose job
    that is (fence-entities, fence-junk), and never inside an inline `code` span.
"""
import argparse
import difflib
import html
import os
import re
import shutil
import sys
from collections import Counter

POSTS_GLOB = "content/post"

# --------------------------------------------------------------------------
# fence / inline-code protection
# --------------------------------------------------------------------------

FENCE_RE = re.compile(r"^([ \t]*)(`{3,}|~{3,})[ \t]*(\S*)")
PLACEHOLDER = "\x00FENCE{}\x00"


def split_front_matter(text):
    """Return (front_matter, body). Front matter keeps its --- delimiters."""
    if not text.startswith("---"):
        return "", text
    lines = text.split("\n")
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[: i + 1]), "\n".join(lines[i + 1 :])
    return "", text


def protect_fences(body):
    """Replace each fenced code block with an opaque placeholder.

    Returns (masked_text, blocks). A block is the full text of the fence,
    marker lines included, so restoring is exact.
    """
    lines = body.split("\n")
    out, blocks, buf, marker = [], [], None, None
    for ln in lines:
        m = FENCE_RE.match(ln)
        if marker is None:
            if m:
                marker, buf = m.group(2), [ln]
            else:
                out.append(ln)
        else:
            buf.append(ln)
            # A closing fence uses the same char, is at least as long, and
            # carries no info string.
            if m and m.group(2)[0] == marker[0] and len(m.group(2)) >= len(marker) and not m.group(3):
                out.append(PLACEHOLDER.format(len(blocks)))
                blocks.append("\n".join(buf))
                marker, buf = None, None
    if marker is not None:  # unterminated fence: keep it verbatim
        out.append(PLACEHOLDER.format(len(blocks)))
        blocks.append("\n".join(buf))
    return "\n".join(out), blocks


def restore_fences(masked, blocks):
    """Inverse of protect_fences."""
    for i, block in enumerate(blocks):
        masked = masked.replace(PLACEHOLDER.format(i), block)
    return masked


def normalize_blanks(body):
    """Collapse runs of blank lines and isolate fences, without touching code.

    Unwrapping HTML leaves ragged blank lines behind; a fence also has to sit on
    its own line with breathing room or Goldmark will not open it. Blank lines
    *inside* a code block are preserved because fences are masked first.
    """
    masked, blocks = protect_fences(body)
    out = []
    for ln in masked.split("\n"):
        if ln.startswith("\x00FENCE"):
            if out and out[-1].strip():
                out.append("")
            out.append(ln)
            out.append("")
            continue
        out.append(ln)
    masked = re.sub(r"\n{3,}", "\n\n", "\n".join(out))
    return restore_fences(masked.strip("\n") + "\n", blocks)


# `[^`\n]` rather than `[^`]` so a span never swallows a line break.
INLINE_CODE_RE = re.compile(r"(`+)(?:[^`\n]|[^`\n].*?[^`\n])??\1(?!`)")


def outside_inline_code(text, fn, inner_fn=None):
    """Apply fn outside inline `code` spans, and inner_fn (if given) inside them."""
    out, pos = [], 0
    for m in INLINE_CODE_RE.finditer(text):
        out.append(fn(text[pos : m.start()]))
        out.append(inner_fn(m.group(0)) if inner_fn else m.group(0))
        pos = m.end()
    out.append(fn(text[pos:]))
    return "".join(out)


# Wrappers the WordPress editor leaked *inside* inline code spans, where they
# render literally (`` `<mark>x</mark>` `` shows the tags). Deliberately narrow:
# tags like <img>/<svg>/<script> inside backticks are documented content -- see
# the Coraza WAF post -- and must survive untouched.
CODE_JUNK_WRAPPER_RE = re.compile(
    r"</?(?:mark|span|strong|em|b|i|u|small|kbd)(?:\s[^>]*)?>", re.I
)


def clean_inside_code(span, stats):
    """Undo WordPress junk trapped inside an inline code span."""
    before = span
    span = META_JUNK_RE.sub("", span)
    span = ANCHOR_RE.sub(lambda m: re.sub(r"\s+", " ", m.group(2)).strip(), span)
    span = CODE_JUNK_WRAPPER_RE.sub("", span)
    # entities render literally inside code, so decode them to real characters
    span = ENTITY_RE.sub(
        lambda m: html.unescape(m.group(0)) if html.unescape(m.group(0)) != m.group(0) else m.group(0),
        span,
    )
    span = span.replace("\xa0", " ")
    if span != before:
        stats["inline-code-junk"] += 1
    return span


# --------------------------------------------------------------------------
# language inference for raw <pre> blocks
# --------------------------------------------------------------------------

# Languages already used by fenced blocks in this repo; keep declared names as-is
# so the corpus stays internally consistent.
LANG_ALIASES = {"yml": "yml", "tf": "tf", "terraform": "tf"}

SHELL_HEADS = {
    "sudo", "apt", "apt-get", "dnf", "yum", "zypper", "pacman", "apk", "brew",
    "systemctl", "journalctl", "service", "systemd-analyze",
    "curl", "wget", "ssh", "scp", "rsync", "ssh-keygen", "ssh-copy-id",
    "cd", "ls", "mkdir", "rm", "cp", "mv", "cat", "tail", "head", "less", "grep",
    "sed", "awk", "chmod", "chown", "chgrp", "ln", "touch", "find", "which",
    "echo", "export", "source", "printf", "read", "test",
    "git", "docker", "docker-compose", "podman", "kubectl", "helm", "kubeadm",
    "k0s", "k3s", "minikube", "eksctl", "terraform", "ansible", "ansible-playbook",
    "vagrant", "packer", "pulumi", "aws", "gcloud", "az", "doctl",
    "vim", "vi", "nano", "tar", "unzip", "gzip", "zip", "dd", "mount", "umount",
    "useradd", "usermod", "groupadd", "passwd", "su", "id", "whoami", "hostnamectl",
    "firewall-cmd", "ufw", "iptables", "ip", "ss", "netstat", "ping", "dig", "nslookup",
    "traceroute", "nc", "telnet", "openssl", "certbot",
    "python", "python3", "pip", "pip3", "node", "npm", "npx", "yarn", "go", "cargo",
    "psql", "mysql", "mysqladmin", "mongo", "mongosh", "redis-cli", "influx",
    "nginx", "httpd", "apachectl", "php", "composer", "java", "mvn", "gradle",
    "make", "gcc", "setenforce", "getenforce", "sestatus", "swapoff", "modprobe",
    "sysctl", "lsblk", "df", "du", "free", "top", "htop", "ps", "kill", "killall",
    "crontab", "at", "rpm", "dpkg", "snap", "flatpak", "update-alternatives",
    "alternatives", "wg", "wg-quick", "rabbitmqctl", "supervisorctl", "certutil",
    "man", "info", "whereis", "whatis", "lsof", "fuser", "pgrep", "pkill",
    "nohup", "time", "watch", "xargs", "tee", "sort", "uniq", "wc", "cut", "tr",
    "basename", "dirname", "realpath", "stat", "file", "md5sum", "sha256sum",
    "base64", "envsubst", "jq", "yq", "htpasswd", "visudo", "alias", "pwd", "env",
    "unset", "trap", "exec", "eval", "sleep", "date", "uname", "lscpu", "lsmod",
    "dmesg", "blkid", "fdisk", "parted", "mkfs", "mkswap", "swapon", "losetup",
    "iptables-save", "nft", "ipset", "tcpdump", "nmap", "host", "whois", "arp",
    "route", "bridge", "ethtool", "nmcli", "resolvectl", "timedatectl", "localectl",
    "loginctl", "machinectl", "busctl", "coredumpctl", "systemd-run", "runuser",
    "getent", "ldconfig", "strace", "ltrace", "perf", "gdb", "valgrind", "nice",
    "renice", "ionice", "ulimit", "sysbench", "stress", "fio", "iostat", "vmstat",
    "mpstat", "sar", "pidstat", "nload", "iftop", "iotop", "ncdu", "tree",
    "zcat", "zgrep", "bzip2", "xz", "zstd", "7z", "rar", "cpio", "mktemp",
    "shred", "rsyslogd", "logrotate", "auditctl", "ausearch", "semanage",
    "restorecon", "chcon", "getsebool", "setsebool", "authselect", "realm",
    "sssd", "kinit", "klist", "keytool", "csplit", "split", "paste", "join",
    "diff", "patch", "cmp", "comm", "expand", "unexpand", "fold", "fmt", "nl",
    "od", "xxd", "strings", "iconv", "dos2unix", "unix2dos", "rename",
    "kubectx", "kubens", "stern", "kustomize", "argocd", "flux", "velero",
    "istioctl", "linkerd", "cilium", "calicoctl", "etcdctl", "crictl", "nerdctl",
    "buildah", "skopeo", "trivy", "cosign", "vault", "consul", "nomad", "packer",
    "tflint", "terragrunt", "atlantis", "salt", "salt-call", "puppet", "chef",
    "knife", "serverless", "sam", "cdk", "kops", "kubespray", "juju", "lxc", "lxd",
    "virsh", "qemu-img", "virt-install", "vboxmanage", "multipass", "incus",
    "supervisord", "pm2", "forever", "gunicorn", "uwsgi", "celery", "flower",
    "alembic", "django-admin", "manage.py", "rails", "rake", "bundle", "gem",
    "dotnet", "nuget", "sbt", "lein", "clj", "deno", "bun", "pnpm", "uv", "poetry",
    "pipenv", "virtualenv", "conda", "mamba", "asdf", "nvm", "rbenv", "pyenv",
}

# First-token hints for configuration files that are not shell.
CONF_FIRST = re.compile(
    r"^(?:server|http|events|stream|upstream|location|listen|worker_processes|user|"
    r"include|error_log|access_log|pid|daemon|Listen|ServerName|ServerRoot|"
    r"DocumentRoot|Directory|VirtualHost|LoadModule|AllowOverride|Options)\b"
)
# pg_hba.conf connection lines. Requires 4+ columns so it cannot be confused
# with the `host` DNS lookup command, which is also in SHELL_HEADS.
PG_HBA = re.compile(r"^(?:local|host|hostssl|hostnossl|hostgssenc)\s+\S+\s+\S+\s+\S+")

SQL_HEADS = {
    "select", "insert", "update", "delete", "create", "alter", "drop", "grant",
    "revoke", "show", "use", "flush", "describe", "desc", "truncate", "begin",
    "commit", "rollback", "with", "set",
}


def _first_code_lines(code, n=6):
    return [ln for ln in code.split("\n") if ln.strip()][:n]


def _looks_like_commands(lines):
    """True if every line reads like a terse shell invocation rather than output."""
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        if len(s.split()) > 10:
            return False
        if re.search(r"[;{}=:]", s):
            return False
        if not re.match(r"^[a-z][\w.\-/]*(?:\s|$)", s):
            return False
    return True


def infer_language(code, declared=None, preformatted=False):
    """Best-effort language for a raw <pre> block.

    Returns (language, confident). Low-confidence blocks are reported so they
    can be reviewed rather than silently mislabelled.
    """
    if declared:
        return LANG_ALIASES.get(declared.lower(), declared.lower()), True

    lines = _first_code_lines(code)
    if not lines:
        return "text", True
    joined = "\n".join(lines)
    first = lines[0].strip()

    # A leading interactive prompt is unambiguous.
    # Covers "$ ", "# ", "~> ", "user@host:~$ ", "root@host:~# ", "❯ ", "➜ ".
    if re.match(r"^[$#]\s+\S", first):
        return "sh", True
    if re.match(r"^[\w.-]+@[\w.-]+:[^\s]*\s*[$#]\s*\S", first):
        return "sh", True
    if re.match(r"^[~\w.@/-]+\s*[$#]\s+\S", first):
        return "sh", True
    if first[:1] in {"❯", "➜", "»"} or first.startswith("~>"):
        return "sh", True

    # Database REPL prompts.
    if re.match(r"^(?:postgres|[\w-]+)=[#>]\s", first) or first.startswith("mysql>"):
        return "sql", True
    if re.match(r"^MariaDB \[", first):
        return "sql", True

    head = re.split(r"[\s;|&(]", first.lstrip("!"), maxsplit=1)[0].lower()
    head = head.rsplit("/", 1)[-1]

    # pg_hba.conf is checked before the shell table: its first column ("host",
    # "local") collides with real commands of the same name.
    if PG_HBA.match(first):
        return "conf", True

    if head in SHELL_HEADS:
        return "sh", True
    # python2 / python3.11 / php7.4 / pip3 -- same tool, version-suffixed
    if re.sub(r"[\d.]+$", "", head) in SHELL_HEADS:
        return "sh", True
    if head in SQL_HEADS and re.search(r";\s*$", joined, re.M):
        return "sql", True
    # Shell variable assignment followed by more shell-looking lines.
    if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", first):
        rest = [ln.strip() for ln in lines[1:] if ln.strip()]
        if any(re.split(r"[\s;|&(]", r, maxsplit=1)[0].lower().rsplit("/", 1)[-1] in SHELL_HEADS for r in rest):
            return "sh", True
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*\$\(", first) or first.rstrip().endswith("\\"):
            return "sh", True

    if first.startswith("<?php"):
        return "php", True
    if first.startswith("---") or re.match(r"^apiVersion:\s", first):
        return "yaml", True
    if re.match(r"^(resource|variable|provider|module|output|data|terraform|locals)\s*[\"{]", first):
        return "tf", True
    if first.startswith("{") and re.search(r'"\s*:\s*', joined):
        return "json", True
    if re.match(r"^\[[\w.\-\s]+\]$", first) and re.search(r"^\s*[\w.-]+\s*=", joined, re.M):
        return "ini", True
    if re.match(r"^package\s+\w", first) or first.startswith("func "):
        return "go", True
    if re.match(r"^(FROM|RUN|CMD|ENTRYPOINT|COPY|ADD|ENV|WORKDIR|EXPOSE)\s", first):
        return "dockerfile", True
    if re.match(r"^-{2}\s", first) and re.search(r";\s*$", joined, re.M):
        return "sql", True  # leading SQL comment

    # nginx / apache style blocks, and pg_hba connection lines
    if CONF_FIRST.match(first) or PG_HBA.match(first):
        return "conf", True
    if re.search(r"^\s*\w[\w.-]*\s+[^=:]*\{\s*$", first) and re.search(r"^\s*\w+.*;\s*$", joined, re.M):
        return "conf", True
    # "key = value" (spaced) reads as conf; "key=value" alone is ambiguous
    if re.match(r"^[#;]?\s*[\w.\[\]-]+\s+=\s+\S", first):
        return "conf", True

    # key: value with no leading dash and consistent structure -> yaml
    if re.match(r"^[a-zA-Z_][\w.-]*:\s+\S", first) and not re.search(r"^\s*\w+\s*=", joined, re.M):
        colonish = sum(1 for ln in lines if re.match(r"^\s*[-\w.\"']+\s*:", ln))
        if colonish >= max(1, len(lines) // 2):
            return "yaml", True
    # bare "key:" opening a nested mapping
    if re.match(r"^[a-zA-Z_][\w.-]*:$", first) and any(re.match(r"^\s+\S", ln) for ln in lines[1:]):
        return "yaml", True
    # Ansible task lists and other sequences of mappings: "- name: ..."
    if re.match(r"^-\s+[\w.-]+:\s*\S", first):
        return "yaml", True
    # nginx/named-style directive: "word args...;"
    if re.match(r"^[a-z_][\w.-]*\s+[^;{}]*;\s*$", first):
        return "conf", True

    # Last resort for tools not in SHELL_HEADS (nodetool, esptool, ...): a short
    # run of terse lowercase invocations is a command list, not output. Output
    # tends to be long, capitalised, or full of ':'/'='.
    if len(lines) <= 4 and _looks_like_commands(lines):
        return "sh", True

    # preformatted was WordPress's block for command *output*, not input
    if preformatted:
        return "text", True
    return "text", False


# --------------------------------------------------------------------------
# phases
# --------------------------------------------------------------------------

PRE_RE = re.compile(r"<pre(?P<attrs>[^>]*)>(?P<inner>.*?)</pre>", re.S | re.I)
CODE_WRAP_RE = re.compile(r"^\s*<code(?P<cattrs>[^>]*)>(?P<body>.*?)</code>\s*$", re.S | re.I)
LANG_CLASS_RE = re.compile(r"class=\"(?:[^\"]*\s)?language-([\w+#.-]+)", re.I)


def phase_fence_entities(fm, body, stats, path):
    """Decode HTML entities *inside* fenced code blocks.

    Markdown does not decode entities in a code fence, so `&#91;` renders as the
    literal text "&#91;" instead of "[". This is the one phase that edits code.
    """
    lines = body.split("\n")
    out, marker = [], None
    for ln in lines:
        m = FENCE_RE.match(ln)
        if marker is None:
            if m:
                marker = m.group(2)
            out.append(ln)
            continue
        if m and m.group(2)[0] == marker[0] and len(m.group(2)) >= len(marker) and not m.group(3):
            marker = None
            out.append(ln)
            continue
        new = html.unescape(ln)
        if new != ln:
            stats["fence-entities"] += len(re.findall(r"&(?:[a-zA-Z][a-zA-Z0-9]{1,31}|#\d{1,7}|#[xX][0-9a-fA-F]{1,6});", ln))
            stats["_files_fence_entities"] += 0
        out.append(new)
    return fm, "\n".join(out)


def phase_fence_junk(fm, body, stats, path):
    """Delete <meta charset> tags the block editor injected *inside* code samples.

    Unlike the prose copies, these are not invisible: a fence renders its contents
    literally, so the page shows `sudo <meta charset="utf-8">dnf remove docker`.
    This is the only other phase that edits inside a fence, and it is deliberately
    limited to <meta>, which has no business in a shell or config sample.
    """
    lines = body.split("\n")
    out, marker = [], None
    for ln in lines:
        m = FENCE_RE.match(ln)
        if marker is None:
            if m:
                marker = m.group(2)
            out.append(ln)
            continue
        if m and m.group(2)[0] == marker[0] and len(m.group(2)) >= len(marker) and not m.group(3):
            marker = None
            out.append(ln)
            continue
        new, k = META_JUNK_RE.subn("", ln)
        stats["fence-meta-junk"] += k
        out.append(new)
    return fm, "\n".join(out)


def phase_raw_code(fm, body, stats, path):
    """Convert raw <pre>/<code> blocks into Markdown fences."""
    masked, blocks = protect_fences(body)

    def repl(m):
        attrs, inner = m.group("attrs"), m.group("inner")
        preformatted = "wp-block-preformatted" in (attrs or "").lower()
        declared = None
        cw = CODE_WRAP_RE.match(inner)
        if cw:
            lm = LANG_CLASS_RE.search(cw.group("cattrs") or "")
            declared = lm.group(1) if lm else None
            code = cw.group("body")
        else:
            code = inner
        code = html.unescape(code)
        code = code.replace("\r\n", "\n").strip("\n")
        lang, confident = infer_language(code, declared, preformatted)
        stats["raw-code"] += 1
        stats[f"lang:{lang}"] += 1
        if not confident:
            stats["_low_confidence"] += 1
            LOW_CONFIDENCE.append((path, lang, code.split("\n")[0][:70]))
        return f"\n```{lang}\n{code}\n```\n"

    new = PRE_RE.sub(repl, masked)
    return fm, restore_fences(new, blocks)


# A run must *start* with content at exactly one indent step, so we never begin
# mid-nesting; it may then *continue* at any deeper indent, which is what keeps
# a `provider "aws" {` / `  region = ...` / `}` stanza in one piece.
INDENT_START_RE = re.compile(r"^(?: {4}|\t)\S")
INDENT_CONT_RE = re.compile(r"^(?: {4}|\t)")
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")


def phase_indented_code(fm, body, stats, path):
    """Convert 4-space indented code blocks into fences.

    Conservative: only converts a run that is preceded by a blank line whose own
    predecessor is not a list item, so list continuation paragraphs are left
    alone.
    """
    masked, blocks = protect_fences(body)
    lines = masked.split("\n")
    out, i, n = [], 0, len(lines)
    while i < n:
        ln = lines[i]
        if not INDENT_START_RE.match(ln):
            out.append(ln)
            i += 1
            continue
        # candidate run start: require a blank line before, non-list before that
        prev_blank = i > 0 and not lines[i - 1].strip()
        j = i - 2
        while j >= 0 and not lines[j].strip():
            j -= 1
        prev_is_list = j >= 0 and bool(LIST_RE.match(lines[j]))
        prev_indented = j >= 0 and bool(INDENT_CONT_RE.match(lines[j])) and lines[j].strip()
        if not prev_blank or prev_is_list or prev_indented:
            out.append(ln)
            i += 1
            continue
        # Collect the run. Interior blank lines are kept when indented content
        # resumes after them -- WordPress left whitespace-only "blank" lines
        # inside these blocks, so a strict blank check would split one stanza
        # into several code blocks.
        run, k = [], i
        while k < n:
            if INDENT_CONT_RE.match(lines[k]) and lines[k].strip():
                run.append(lines[k])
                k += 1
            elif not lines[k].strip():
                nxt = k + 1
                while nxt < n and not lines[nxt].strip():
                    nxt += 1
                if nxt < n and INDENT_CONT_RE.match(lines[nxt]) and lines[nxt].strip():
                    run.extend([""] * (nxt - k))
                    k = nxt
                else:
                    break
            else:
                break
        if len(run) < 1:
            out.append(ln)
            i += 1
            continue
        code = "\n".join(re.sub(r"^(?: {4}|\t)", "", r) for r in run).strip("\n")
        # An indented block renders as <pre><code>, where the browser decodes
        # entities. A fence does not, so decode now or `&#x279C;` would start
        # showing up literally on the page.
        code = html.unescape(code)
        lang, confident = infer_language(code)
        stats["indented-code"] += 1
        stats[f"lang:{lang}"] += 1
        if not confident:
            stats["_low_confidence"] += 1
            LOW_CONFIDENCE.append((path, lang, code.split("\n")[0][:70]))
        out.append(f"```{lang}")
        out.extend(code.split("\n"))
        out.append("```")
        i = k
    return fm, restore_fences("\n".join(out), blocks)


HEADING_ATTR_RE = re.compile(r"^(#{1,6} .*?)[ \t]*\{([^}]*)\}[ \t]*$")


def phase_heading_attrs(fm, body, stats, path):
    """Strip the dead .wp-block-heading class from heading attribute blocks.

    Two shapes exist: a bare `{.wp-block-heading}`, and `{#some-id.wp-block-heading}`
    where WordPress also pinned an explicit anchor id. The id is kept -- it is a
    real fragment target that may be linked from elsewhere -- and only the class
    is dropped.
    """
    masked, blocks = protect_fences(body)
    out = []
    for ln in masked.split("\n"):
        m = HEADING_ATTR_RE.match(ln)
        if not m or "wp-block-heading" not in m.group(2):
            out.append(ln)
            continue
        stats["heading-attrs"] += 1
        rest = re.sub(r"\.wp-block-heading\b", "", m.group(2)).strip()
        head = m.group(1).rstrip()
        out.append(f"{head} {{{rest}}}" if rest and rest != "#" else head)
    return fm, restore_fences("\n".join(out), blocks)


NAMED_ANCHOR_RE = re.compile(r"""^\s*<a\s+(?:name|id)=["']([^"']+)["']\s*>\s*</a>\s*$""", re.I)
HEADING_LINE_RE = re.compile(r"^(#{1,6} .*?)[ \t]*(\{[^}]*\})?[ \t]*$")


def phase_named_anchors(fm, body, stats, path):
    """Move `<a name="x"></a>` fragment targets onto the heading that follows.

    These are not decoration: a hand-written table of contents links to them
    with `[Section](#x)`. Deleting the tag as ordinary raw HTML would silently
    break every one of those links, so the id is re-attached to the next heading
    as a Goldmark `{#x}` attribute, which produces the same fragment.
    """
    masked, blocks = protect_fences(body)
    lines = masked.split("\n")
    out, i = [], 0
    while i < len(lines):
        m = NAMED_ANCHOR_RE.match(lines[i])
        if m:
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            hm = HEADING_LINE_RE.match(lines[j]) if j < len(lines) else None
            if hm:
                stats["named-anchors"] += 1
                inner = (hm.group(2) or "").strip("{}").strip()
                if "#" not in inner:
                    inner = f"#{m.group(1)} {inner}".strip()
                lines[j] = f"{hm.group(1).rstrip()} {{{inner}}}"
                i += 1
                continue
        out.append(lines[i])
        i += 1
    return fm, restore_fences("\n".join(out), blocks)


# `\s+([^>]*?)` would miss the attribute-less `<a></a>` pairs WordPress left
# beside some list items and paragraphs.
ANCHOR_RE = re.compile(r"<a(?:\s+([^>]*?))?\s*>(.*?)</a>", re.S | re.I)
HREF_RE = re.compile(r"href=\"([^\"]*)\"", re.I)
TITLE_RE = re.compile(r"title=\"([^\"]*)\"", re.I)
META_JUNK_RE = re.compile(r"<meta\s[^>]*/?>", re.I)
BR_RE = re.compile(r"<br\s*/?>", re.I)
# Code-like wrappers are handled first and their contents flattened to plain
# text: `<kbd><strong>x</strong></kbd>` must become `` `x` ``, not `` `**x**` ``,
# because emphasis markers inside a code span render literally.
CODEISH_TAGS = ("code", "kbd", "samp", "var")
SIMPLE_TAGS = [
    ("strong", "**"), ("b", "**"), ("em", "*"), ("i", "*"),
    ("mark", ""), ("span", ""), ("u", ""), ("small", ""),
]


def _inline_html(seg, stats):
    """Convert inline WordPress HTML in one prose segment to Markdown."""
    # <meta charset> was injected mid-sentence by the editor; it is pure junk.
    seg, k = META_JUNK_RE.subn("", seg)
    stats["meta-junk"] += k

    def anchor(m):
        attrs, text = m.group(1) or "", m.group(2)
        href = HREF_RE.search(attrs)
        if not href:
            return text
        url = html.unescape(href.group(1)).strip()
        title = TITLE_RE.search(attrs)
        label = re.sub(r"\s+", " ", text).strip()
        # nested markup inside the label is unwrapped by the passes below
        stats["anchors"] += 1
        if not label:
            # An anchor with an href but no text renders nothing. WordPress left
            # these beside headings; turning one into an autolink would surface a
            # URL that was never visible on the page.
            stats["empty-anchors"] += 1
            return ""
        if title and title.group(1).strip():
            t = html.unescape(title.group(1)).replace('"', "'").strip()
            return f"[{label}]({url} \"{t}\")"
        return f"[{label}]({url})"

    seg = ANCHOR_RE.sub(anchor, seg)

    # Code-like wrappers first, flattened to plain text.
    for tag in CODEISH_TAGS:
        pat = re.compile(rf"<{tag}(?:\s[^>]*)?>(.*?)</{tag}>", re.S | re.I)

        def code_sub(m, tag=tag):
            inner = re.sub(r"<[^>]+>", "", m.group(1))
            inner = re.sub(r"\s+", " ", inner).strip()
            stats[f"tag:{tag}"] += 1
            if not inner:
                return ""
            return inner if inner.startswith("`") and inner.endswith("`") else f"`{inner}`"

        seg = pat.sub(code_sub, seg)

    for tag, wrap in SIMPLE_TAGS:
        pat = re.compile(rf"<{tag}(?:\s[^>]*)?>(.*?)</{tag}>", re.S | re.I)

        def sub(m, wrap=wrap, tag=tag):
            inner = m.group(1).strip()
            stats[f"tag:{tag}"] += 1
            if not inner:
                return ""
            if not wrap:
                return inner
            # Never add emphasis inside a code span -- the markers would show.
            if inner.startswith("`") and inner.endswith("`"):
                return inner
            # don't double-wrap something already wrapped
            if inner.startswith(wrap) and inner.endswith(wrap):
                return inner
            return f"{wrap}{inner}{wrap}"

        seg = pat.sub(sub, seg)

    seg, k = BR_RE.subn("  \n", seg)
    stats["tag:br"] += k
    return seg


def phase_inline_html(fm, body, stats, path):
    """Convert anchors, emphasis, kbd/mark/code and <meta> junk in prose.

    Runs over the whole body rather than line by line so the handful of anchors
    whose text wraps across a newline are still matched.
    """
    masked, blocks = protect_fences(body)
    cleaned = outside_inline_code(
        masked,
        lambda s: _inline_html(s, stats),
        lambda s: clean_inside_code(s, stats),
    )
    return fm, restore_fences(cleaned, blocks)


FIGURE_RE = re.compile(r"<figure[^>]*>(.*?)</figure>", re.S | re.I)
IMG_RE = re.compile(r"<img\s+([^>]*?)/?>", re.I)
FIGCAPTION_RE = re.compile(r"<figcaption[^>]*>(.*?)</figcaption>", re.S | re.I)
SRC_RE = re.compile(r"\bsrc=\"([^\"]*)\"", re.I)
ALT_RE = re.compile(r"\balt=\"([^\"]*)\"", re.I)
TABLE_RE = re.compile(r"<table[^>]*>(.*?)</table>", re.S | re.I)
TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
CELL_RE = re.compile(r"<t([hd])[^>]*>(.*?)</t\1>", re.S | re.I)
BLOCKQUOTE_RE = re.compile(r"<blockquote[^>]*>(.*?)</blockquote>", re.S | re.I)
P_RE = re.compile(r"<p(?:\s[^>]*)?>(.*?)</p>", re.S | re.I)
UL_RE = re.compile(r"<(ul|ol)(?:\s[^>]*)?>(.*?)</\1>", re.S | re.I)
LI_RE = re.compile(r"<li(?:\s[^>]*)?>(.*?)</li>", re.S | re.I)
STRAY_CLOSE_RE = re.compile(
    r"</(?:p|div|span|figure|figcaption|ul|ol|li|blockquote|table|tbody|thead|tr|td|th|"
    r"strong|em|b|i|u|kbd|mark|small)>",
    re.I,
)
STRAY_OPEN_RE = re.compile(
    r"<(?:div|tbody|thead|table|tr|td|th|p|span|figure|figcaption|blockquote)(?:\s[^>]*)?>", re.I
)


def phase_block_html(fm, body, stats, path):
    """Unwrap WordPress block-level HTML: figure/img, blockquote, lists, tables."""
    masked, blocks = protect_fences(body)

    def figure(m):
        inner = m.group(1)
        cap = FIGCAPTION_RE.search(inner)
        caption = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", cap.group(1))).strip() if cap else ""
        img = IMG_RE.search(inner)
        if img:
            src = SRC_RE.search(img.group(1))
            alt = ALT_RE.search(img.group(1))
            if src:
                stats["figure-image"] += 1
                url = html.unescape(src.group(1)).strip()
                label = html.unescape(alt.group(1)).strip() if alt else caption
                out = f"![{label}]({url})"
                if caption:
                    out += f"\n*{caption}*"
                return "\n" + out + "\n"
        # wp-block-table wraps an already-Markdown table; drop the wrapper and
        # move any caption below the table as italic text
        stats["figure-unwrap"] += 1
        rest = FIGCAPTION_RE.sub("", inner).strip()
        if caption:
            rest += f"\n\n*{caption}*"
        return "\n" + rest + "\n"

    def table(m):
        """Turn a raw <table> into a Markdown table.

        Must happen before the stray-tag sweep: strip <tr>/<td> first and the rows
        collapse into loose indented lines that render as neither table nor prose.
        """
        rows = []
        for row in TR_RE.findall(m.group(1)):
            cells = []
            for _, c in CELL_RE.findall(row):
                # <br> cannot survive inside a Markdown table cell.
                c = re.sub(r"<br\s*/?>", " ", c, flags=re.I)
                # Convert inline markup rather than stripping it. Dropping <code>
                # here silently changed meaning: a bare `--cacert` in a table cell
                # gets eaten by Hugo's typographer and rendered as an en dash.
                c = _inline_html(c, stats)
                c = re.sub(r"<[^>]+>", "", c)
                c = re.sub(r"\s+", " ", c).strip().replace("|", r"\|")
                cells.append(c)
            if cells:
                rows.append(cells)
        if not rows:
            return ""
        stats["table"] += 1
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        head, body_rows = rows[0], rows[1:]
        out = ["| " + " | ".join(head) + " |",
               "|" + "|".join([" --- "] * width) + "|"]
        out += ["| " + " | ".join(r) + " |" for r in body_rows]
        return "\n" + "\n".join(out) + "\n"

    masked = TABLE_RE.sub(table, masked)
    masked = FIGURE_RE.sub(figure, masked)

    def blockquote(m):
        inner = m.group(1)
        inner = P_RE.sub(lambda x: x.group(1).strip() + "\n\n", inner)
        inner = re.sub(r"<[^>]+>", "", inner)
        text = re.sub(r"\n{3,}", "\n\n", inner).strip()
        stats["blockquote"] += 1
        para = [re.sub(r"\s+", " ", p).strip() for p in text.split("\n\n") if p.strip()]
        return "\n" + "\n>\n".join("> " + p for p in para) + "\n"

    masked = BLOCKQUOTE_RE.sub(blockquote, masked)

    def ulist(m):
        kind, inner = m.group(1).lower(), m.group(2)
        items = LI_RE.findall(inner)
        if not items:
            return ""
        stats["list"] += 1
        out = []
        for idx, it in enumerate(items, 1):
            t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", it)).strip()
            if t:
                out.append(f"{idx}. {t}" if kind == "ol" else f"- {t}")
        return "\n" + "\n".join(out) + "\n"

    masked = UL_RE.sub(ulist, masked)

    # remaining bare <p>...</p> in prose becomes a plain paragraph
    def para(m):
        stats["tag:p"] += 1
        return re.sub(r"\s+", " ", m.group(1)).strip()

    masked = P_RE.sub(para, masked)

    return fm, restore_fences(masked, blocks)


def phase_stray_tags(fm, body, stats, path):
    """Drop leftover structural tags that carry no Markdown meaning.

    Runs last: removing a closing tag earlier would orphan its opener and stop
    phase_inline_html from recognising the pair.
    """
    masked, blocks = protect_fences(body)

    def strip(seg):
        seg, k1 = STRAY_CLOSE_RE.subn("", seg)
        seg, k2 = STRAY_OPEN_RE.subn("", seg)
        stats["stray-tags"] += k1 + k2
        return seg

    return fm, restore_fences(outside_inline_code(masked, strip), blocks)


ENTITY_RE = re.compile(r"&(?:[a-zA-Z][a-zA-Z0-9]{1,31}|#\d{1,7}|#[xX][0-9a-fA-F]{1,6});")
# Characters that must stay escaped so Markdown/Goldmark keeps rendering the
# same: a decoded < or & in prose would be raw HTML again.
KEEP_ESCAPED = {"&lt;": "&lt;", "&gt;": "&gt;", "&amp;": "&amp;"}


NBSP_RE = re.compile(r"^(?:&nbsp;|&#160;|&#[xX]0*a0;)$", re.I)
EMPH_CHARS = "*_"
def _nbsp_is_load_bearing(seg, start, end):
    """True if decoding this nbsp would change how CommonMark parses emphasis.

    `**bold&nbsp;**` renders bold today only because the closing `**` is not
    preceded by whitespace -- the entity is literal text at parse time. Replace it
    with a real space and the run stops closing, so the asterisks appear on the
    page.

    Any nbsp touching a `*` or `_` is left encoded. A sharper rule that decides
    whether a given delimiter opens or closes was tried and decoded 270 more
    entities, but broke emphasis on six more pages: CommonMark flanking depends on
    context this cannot see, and the underscore rules are intraword-sensitive
    (`_**jail**&nbsp;_or`). Leftover entities are cosmetic; broken bold is visible,
    so the blunt rule wins.

    The non-emptiness tests matter: "" is a substring of every string, so a bare
    `in` check would treat an nbsp at either end of a segment as adjacent.
    """
    nxt = seg[end:end + 1]
    prv = seg[start - 1: start] if start else ""
    return bool((nxt and nxt in EMPH_CHARS) or (prv and prv in EMPH_CHARS))


def phase_prose_entities(fm, body, stats, path):
    """Decode HTML entities in prose (nbsp, smart quotes, dashes, box drawing)."""
    masked, blocks = protect_fences(body)

    def fix(seg):
        def one(m):
            ent = m.group(0)
            if ent.lower() in KEEP_ESCAPED:
                return ent
            dec = html.unescape(ent)
            if dec == ent:
                return ent
            # An nbsp touching an emphasis delimiter is load-bearing: it is the
            # reason CommonMark saw that delimiter as flanking, so `**bold&nbsp;**`
            # renders bold today. Turning it into a real space stops the run from
            # closing (or opening) and the asterisks appear on the page. Whether a
            # given delimiter opens or closes cannot be decided by pattern alone --
            # a rule that guesses pairs the closer of one run with the opener of the
            # next -- so leave these few encoded rather than break the emphasis.
            # Any whitespace-producing entity, not just &nbsp; -- this corpus also
            # uses the hair space &#x200A; between bold text and its dash.
            if dec.isspace() and _nbsp_is_load_bearing(seg, m.start(), m.end()):
                stats["space-entity-kept-at-emphasis"] += 1
                return ent
            stats["prose-entities"] += 1
            if dec.isspace():
                return " "
            return dec

        return ENTITY_RE.sub(one, seg)

    out = []
    for ln in masked.split("\n"):
        new = outside_inline_code(ln, fix)
        # Collapse only the double spaces an nbsp decode can leave *mid-sentence*.
        # The lookbehind is load-bearing: leading whitespace carries list nesting
        # (this repo nests list items up to 20 spaces deep) and trailing double
        # spaces are Markdown hard line breaks (252 of them across 50 posts).
        # Table rows are skipped so column alignment is not churned.
        if not new.lstrip().startswith("|"):
            new = re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", new)
        out.append(new)
    return fm, restore_fences("\n".join(out), blocks)


OCEAN_RE = re.compile(r"^ocean_[\w]+:")


def phase_front_matter(fm, body, stats, path):
    """Drop dead ocean_* fields left by the retired WordPress theme."""
    if not fm:
        return fm, body
    lines = fm.split("\n")
    out, skipping = [], False
    for ln in lines:
        if OCEAN_RE.match(ln):
            skipping = True
            stats["ocean-fields"] += 1
            continue
        if skipping and re.match(r"^[ \t]+\S", ln):
            continue  # nested value belonging to the dropped key
        skipping = False
        out.append(ln)
    return "\n".join(out), body


def phase_headings(fm, body, stats, path):
    """Demote body H1s to H2 -- the post title is already the page's only H1.

    Only the H1 lines move. In this corpus a stray `# Foo` sits alongside the
    `## Bar` sections rather than above them (these are flat how-to posts), so
    shifting the whole hierarchy down would invent nesting that was never there.

    This must run after raw-code/indented-code, or shell comments still sitting
    in unconverted code blocks (`# vi: set ft=ruby :`) look like H1s.
    """
    masked, blocks = protect_fences(body)
    out = []
    for ln in masked.split("\n"):
        m = re.match(r"^# (.*)$", ln)
        if m:
            stats["headings-demoted"] += 1
            out.append("## " + m.group(1))
        else:
            out.append(ln)
    return fm, restore_fences("\n".join(out), blocks)


DATE_LINE_RE = re.compile(r"(?m)^date:[ \t]*(.*)$")
LASTMOD_LINE_RE = re.compile(r"(?m)^lastmod:[ \t]*(.*)$")


def stamp_lastmod(text, when):
    """Set or update `lastmod` in front matter, placed just after `date`."""
    fm, body = split_front_matter(text)
    if not fm:
        return text
    if LASTMOD_LINE_RE.search(fm):
        fm = LASTMOD_LINE_RE.sub(f"lastmod: {when}", fm, count=1)
    else:
        m = DATE_LINE_RE.search(fm)
        if not m:
            return text
        fm = fm[: m.end()] + f"\nlastmod: {when}" + fm[m.end():]
    return fm + "\n" + body


PHASES = [
    ("fence-entities", phase_fence_entities),
    ("fence-junk", phase_fence_junk),
    ("raw-code", phase_raw_code),
    ("indented-code", phase_indented_code),
    ("heading-attrs", phase_heading_attrs),
    ("named-anchors", phase_named_anchors),
    ("block-html", phase_block_html),
    ("inline-html", phase_inline_html),
    ("stray-tags", phase_stray_tags),
    ("prose-entities", phase_prose_entities),
    ("front-matter", phase_front_matter),
    ("headings", phase_headings),
]

LOW_CONFIDENCE = []


# --------------------------------------------------------------------------
# driver
# --------------------------------------------------------------------------


def process(text, path, stats, only=None):
    fm, body = split_front_matter(text)
    original_body = body
    for name, fn in PHASES:
        if only and name != only:
            continue
        fm, body = fn(fm, body, stats, path)
    # Only reflow when a phase actually rewrote something, so already-clean
    # posts are left byte-for-byte alone.
    if body != original_body:
        body = normalize_blanks(body)
    out = (fm + "\n" + body) if fm else body
    # Always settle the file ending, so running the phases one at a time gives
    # byte-identical output to running them all at once.
    return out.rstrip("\n") + "\n"


def stamp_only(args):
    """Run the --stamp-lastmod side-task and return an exit code."""
    if not args.path:
        print("error: --stamp-lastmod needs --path (one or more posts)", file=sys.stderr)
        return 1
    changed = []
    for p in args.path:
        with open(p, encoding="utf-8") as fh:
            original = fh.read()
        new = stamp_lastmod(original, args.stamp_lastmod)
        if new == original:
            continue
        changed.append(p)
        if args.apply:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(new)
    print(f"{'APPLIED' if args.apply else 'DRY RUN'} — lastmod: {args.stamp_lastmod}")
    print(f"files stamped: {len(changed)} of {len(args.path)}")
    if not args.apply and changed:
        print("re-run with --apply to write these changes")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="write changes (default is a dry run)")
    ap.add_argument("--phase", choices=[p[0] for p in PHASES], help="run a single phase")
    ap.add_argument("--path", action="append", help="limit to specific post(s)")
    ap.add_argument("--backup-dir", default=".decruft-backup", help="where originals are copied before writing")
    ap.add_argument("--diff", action="store_true", help="print a unified diff for each changed file")
    ap.add_argument("--limit", type=int, default=0, help="stop after N changed files (for spot checks)")
    ap.add_argument(
        "--stamp-lastmod",
        metavar="ISO8601",
        help="instead of running phases, set front matter lastmod on --path files "
        "to this timestamp (get one with: date -u +%%Y-%%m-%%dT%%H:%%M:%%S+00:00)",
    )
    args = ap.parse_args()

    if args.stamp_lastmod:
        return stamp_only(args)

    if args.path:
        paths = args.path
    else:
        paths = sorted(
            os.path.join(POSTS_GLOB, f) for f in os.listdir(POSTS_GLOB) if f.endswith(".md")
        )

    stats = Counter()
    changed = []
    for p in paths:
        with open(p, encoding="utf-8") as fh:
            original = fh.read()
        new = process(original, p, stats, args.phase)
        if new == original:
            continue
        changed.append(p)
        if args.diff:
            print(f"\n--- {p}")
            for line in difflib.unified_diff(
                original.split("\n"), new.split("\n"), lineterm="", n=2, fromfile="before", tofile="after"
            ):
                print(line)
        if args.apply:
            dest = os.path.join(args.backup_dir, os.path.basename(p))
            os.makedirs(args.backup_dir, exist_ok=True)
            shutil.copy2(p, dest)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(new)
        if args.limit and len(changed) >= args.limit:
            break

    print(f"\n{'APPLIED' if args.apply else 'DRY RUN'} — phase: {args.phase or 'all'}")
    print(f"files changed: {len(changed)} of {len(paths)}")
    print("\ncounts:")
    for k in sorted(stats):
        if k.startswith("_") or k.startswith("lang:") or k.startswith("tag:"):
            continue
        print(f"  {k:<22} {stats[k]}")
    langs = {k[5:]: v for k, v in stats.items() if k.startswith("lang:")}
    if langs:
        print("\ninferred languages:")
        for k, v in sorted(langs.items(), key=lambda x: -x[1]):
            print(f"  {k:<14} {v}")
    tags = {k[4:]: v for k, v in stats.items() if k.startswith("tag:")}
    if tags:
        print("\ninline tags converted:")
        for k, v in sorted(tags.items(), key=lambda x: -x[1]):
            print(f"  {k:<14} {v}")
    if stats["_low_confidence"]:
        print(f"\nlow-confidence language guesses: {stats['_low_confidence']} (defaulted to text)")
        for path, lang, head in LOW_CONFIDENCE[:25]:
            print(f"  {os.path.basename(path)[:58]:<58} {head}")
        if len(LOW_CONFIDENCE) > 25:
            print(f"  ... and {len(LOW_CONFIDENCE) - 25} more")
    if not args.apply and changed:
        print("\nre-run with --apply to write these changes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
