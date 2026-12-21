#!/usr/bin/env bash
# PreToolUse(Bash) guard: no AI attribution in commit messages or PR bodies.
#
# Enforces AGENTS.md -> "Git & PR workflow": commits and pull requests carry no
# co-author trailer, no session link, and no "Generated with ..." footer. The
# author of this blog is a person; the git history should say so.
#
# The real switch is `attribution: {commit: "", pr: ""}` in .claude/settings.json,
# which stops Claude Code appending the footer in the first place. This hook is the
# backstop for when a model writes the trailer into a message by hand anyway (habit,
# a copied template, an older client that ignores the setting).
#
# Precision -- the reason this is not a one-line grep. The banned strings are also
# just *words*, and they legitimately appear in commands that are not authoring
# anything: grepping AGENTS.md for the rule, editing this hook, or piping a commit
# into `grep` to verify it came out clean. Two separate mistakes are possible:
#
#   * scan too little -- miss a trailer inside a quoted message, and it lands;
#   * scan too much   -- block a command that merely MENTIONS a trailer elsewhere
#                        on the line, and legitimate work grinds to a halt.
#
# So the command is split into segments on unquoted &&/||/;/|/& , and each segment
# is judged on its own:
#
#   1. "Is THIS segment really a git commit / gh pr?" -> answered from a SKELETON of
#      the segment with heredoc bodies and quoted spans removed, inspecting only its
#      first token. Text inside quotes cannot masquerade as a command.
#   2. "Does THAT segment carry a trailer?"           -> answered from the segment's
#      RAW text, because that is exactly where a message lives: inside the quotes.
#
# A trailer in some *other* segment (a grep pattern, an echo) is therefore ignored,
# and a trailer in the commit's own message is caught. The skeleton trick is ported
# from txlens's .claude/hooks/guard-main.sh, which uses it for the same reason.
#
# Exit 2 blocks the tool call and feeds this message back to the agent, which then
# retries without the trailer. Best-effort guardrail, not a security control --
# .githooks/commit-msg is the tool-agnostic net underneath it.
set -uo pipefail
set -f   # no glob: the `set -- $skel` word-splits below must not expand filenames

[ -t 0 ] && exit 0
input=$(cat)

if command -v jq >/dev/null 2>&1; then
  cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null)
else
  cmd=$(printf '%s' "$input" | sed -n 's/.*"command"[[:space:]]*:[[:space:]]*"\(.*\)".*/\1/p' | head -1)
fi
[ -z "${cmd:-}" ] && exit 0

# The markers. A pattern rather than a literal list, so this file can describe what
# it blocks without tripping over itself.
markers='[Cc]o-[Aa]uthored-[Bb]y:.*([Cc]laude|[Aa]nthropic|[Cc]odex|ChatGPT|Copilot)|Claude-Session:|[Gg]enerated with .*([Cc]laude|[Cc]odex|ChatGPT|Copilot)|🤖|claude\.ai/code'

# Split the RAW command into segments on separators that are OUTSIDE quotes, so a
# `;` or `|` inside a commit message never splits it. Segments are emitted \x01-
# terminated, quotes intact. (A heredoc body containing an unquoted separator can
# still split wrongly -- that fails OPEN, and .githooks/commit-msg catches it.)
raw_segments=$(printf '%s' "$cmd" | awk '
  BEGIN { sq=sprintf("%c",39); dq=sprintf("%c",34); sep=sprintf("%c",1) }
  { buf = buf $0 "\n" }
  END {
    n=length(buf); s=0; d=0; seg=""
    for (i=1;i<=n;i++) {
      c=substr(buf,i,1)
      if (c=="\\" && !s) { seg=seg c substr(buf,i+1,1); i++; continue }
      if (s) { seg=seg c; if (c==sq) s=0; continue }
      if (d) { seg=seg c; if (c==dq) d=0; continue }
      if (c==sq) { s=1; seg=seg c; continue }
      if (c==dq) { d=1; seg=seg c; continue }
      if (c==";" || c=="|" || c=="&") { printf "%s%s", seg, sep; seg=""; continue }
      seg = seg c
    }
    printf "%s%s", seg, sep
  }
')

while IFS= read -r -d $'\x01' seg; do
  [ -z "${seg//[[:space:]]/}" ] && continue

  # --- View 1: the skeleton of THIS segment. Drop heredoc bodies, then quotes. ---
  skel=$(printf '%s' "$seg" | awk '
    # Pass 1 (line-oriented): drop heredoc bodies.
    BEGIN { sq=sprintf("%c",39); dq=sprintf("%c",34); delim=""; strip=0 }
    {
      if (delim != "") {
        t=$0
        if (strip) sub(/^\t+/, "", t)       # `<<-` strips leading tabs
        if (t == delim) { delim=""; next }  # closing delimiter - drop it
        next                                 # body line - drop it
      }
      line=$0
      if (match(line, /<<-?[ \t]*/)) {       # a heredoc operator?
        op=substr(line, RSTART, RLENGTH)
        rest=substr(line, RSTART+RLENGTH)
        strip=(op ~ /-/) ? 1 : 0
        first=substr(rest,1,1)
        if (first==sq || first==dq) rest=substr(rest,2)
        if (match(rest, /^[A-Za-z_][A-Za-z0-9_]*/))
          delim=substr(rest, RSTART, RLENGTH)
        else
          delim=""                           # `<<<herestring`, `a<<b` shift, etc.
      }
      print line
    }
  ' | awk '
    # Pass 2 (whole input): drop single- and double-quoted spans (multiline).
    BEGIN { sq=sprintf("%c",39); dq=sprintf("%c",34) }
    { buf = buf $0 "\n" }
    END {
      n=length(buf); s=0; d=0; out=""
      for (i=1;i<=n;i++) {
        c=substr(buf,i,1)
        if (s) { if (c==sq) s=0; continue }
        if (d) { if (c==dq) d=0; continue }
        if (c==sq) { s=1; continue }
        if (c==dq) { d=1; continue }
        if (c=="\\") { i++; out=out substr(buf,i,1); continue }
        out=out c
      }
      printf "%s", out
    }
  ')

  # shellcheck disable=SC2086  # deliberate word-split; `set -f` disables globbing
  set -- $skel
  [ $# -eq 0 ] && continue

  # Skip leading `VAR=value` environment assignments (`GIT_EDITOR=true git …`).
  while [ $# -gt 0 ]; do
    case "$1" in
      [A-Za-z_]*=*) shift ;;
      *) break ;;
    esac
  done
  [ $# -eq 0 ] && continue

  tool="$1"; shift
  [ "$tool" = "git" ] || [ "$tool" = "gh" ] || continue

  # Consume global options to reach the subcommand (`git -C dir commit`).
  while [ $# -gt 0 ]; do
    case "$1" in
      -C|-c|--git-dir|--work-tree|--namespace|--exec-path|-R|--repo)
                shift; [ $# -gt 0 ] && shift ;;
      --*=*)    shift ;;
      -*)       shift ;;
      *)        break ;;
    esac
  done

  case "$tool ${1:-} ${2:-}" in
    "git commit "*)              ;;
    "gh pr create"|"gh pr edit") ;;
    *) continue ;;
  esac

  # --- View 2: THIS segment's raw text, plus any message/body passed by file. ---
  haystack="$seg"
  while [ $# -gt 0 ]; do
    case "$1" in
      -F|--file|--body-file)
        shift
        if [ $# -gt 0 ] && [ -r "$1" ]; then
          haystack="$haystack
$(cat "$1")"
        fi
        ;;
    esac
    shift
  done

  if printf '%s' "$haystack" | grep -Eq "$markers"; then
    {
      echo "⛔ Blocked: this commit message / PR body carries an AI attribution trailer."
      echo "   AGENTS.md -> Git & PR workflow: citizix commits and PRs carry NO co-author"
      echo "   trailer, NO Claude-Session link, and NO 'Generated with ...' footer."
      echo "   Rewrite the message without it and re-run. The message should explain WHY"
      echo "   the change was made -- the diff already shows what changed."
    } >&2
    exit 2
  fi
done <<< "$raw_segments"

exit 0
