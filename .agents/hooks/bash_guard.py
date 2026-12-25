#!/usr/bin/env python3
"""PreToolUse(Bash) guard: block destructive pushes to protected branches, merges into main and
containers that can take over the computer.

Claude Code blocks a tool call only on exit code 2 (stderr is shown to Claude); every other
code lets the call through. So every refusal here exits 2, and a command this guard cannot
parse while it mentions a push or a merge is refused too (fail closed).

Codex can run this same script from ``.codex/hooks.json``: its ``Bash`` PreToolUse payload carries the
command string in ``tool_input.command`` and the session ``cwd``, and it blocks on exit 2 with a
non-empty stderr, so no adapter is needed.

Pushes: only real ``git push`` invocations are inspected (argv parsed with ``shlex``, compound
commands split on shell operators, ``bash -c``/``$(...)`` bodies recursed into), never text in
a commit message. A push is destructive when it forces (``-f`` in any short-flag cluster,
``--force``, ``--force-with-lease``, ``--force-if-includes``, a ``+refspec``), deletes
(``--delete``/``-d``, ``:dst``), prunes, or mirrors. Destructive pushes to ``main``/``dev``/
``master`` are blocked; force pushes to feature branches are not.

Merges: ``gh pr merge`` passes in one form only, alone in the command, with the PR's number
and the reviewed commit, and only when ``gh pr view`` says that its base is ``dev`` (ADR-0014).
Also refused: ``gh api`` writes to a PR's ``/merge`` or ``/merge-async``
endpoint and the GraphQL merge mutations (which bypass ``gh pr merge``), and ``/merges``
(branch merge) writes into ``main``. ``gh stack merge`` (and its ``gs merge`` alias) is
always refused: it lands every layer of a stack in the stack's trunk, whatever the top PR's
base. What passes here is still an ``ask`` rule in ``.claude/settings.json``; ADR-0014 is the option to lift it for
``gh pr merge``.

Containers: one with every privilege, with the computer's devices or with a whole system inside can
take the screen of the person who works here, as happened once. It is judged on the raw text, heredocs too:
the one that did it was in a script written and started by the same command. A script from an earlier
command is not seen here; AGENTS.md rule 11 covers it.

Stdlib only; runs under any ``python3``.
"""

from __future__ import annotations

import fnmatch
import json
import re
import shlex
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Optional

PROTECTED = ("main", "dev", "master")
MERGE_PROTECTED = ("main", "master")
INTEGRATION = "dev"

_SEPARATORS = {";", ";;", "&", "&&", "|", "||", "|&", "(", ")", "\n"}
_WRAPPERS = {"command", "builtin", "exec", "nohup", "time", "sudo", "env", "xargs"}
_WRAPPERS |= {"timeout", "nice", "ionice", "stdbuf", "setsid", "taskset", "flock", "watch", "parallel"}
_WRAPPERS |= {"doas", "runuser", "nsenter", "unshare", "systemd-run"}
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
# Shell reserved words and grouping that can precede a command: `{ git push ...; }`, `! cmd`,
# `if ...; then cmd; fi`, `while ...; do cmd; done`.
_RESERVED = {"{", "}", "!", "if", "then", "else", "elif", "fi", "while", "until", "do", "done", "time"}
# Interpreters that run code from an argument (-c/-e) or from stdin.
_INTERPRETER = re.compile(r"^(python[0-9.]*|node|ruby|perl|php|deno|bun)$")
# What, inside code the guard cannot parse, could be a push or a merge.
_CODE_MENTIONS = re.compile(
    r"\bgit\b[^\n]*\bpush\b|\bgh\b[^\n]*\bmerge|mergePullRequest|enablePullRequestAutoMerge|/merge(-async)?\b"
)
# uv run options that take a separate value.
_UV_RUN_OPTS_WITH_VALUE = {"--project", "--directory", "--with", "--python", "-p", "--env-file", "--group", "--extra"}
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_SUBST = re.compile(r"\$\(([^()]*(?:\([^()]*\)[^()]*)*)\)|`([^`]*)`")

# git global options that take a separate value.
_GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env"}
# git push options that take a separate value (short form ``-o``).
_PUSH_OPTS_WITH_VALUE = {"--repo", "--push-option", "--receive-pack", "--exec", "-o"}
_PUSH_DESTRUCTIVE_LONG = {"--force", "--force-with-lease", "--force-if-includes", "--mirror", "--delete", "--prune"}

# Runtime aliases: Optional, not `X | None`, so the guard also runs on a stock python3.9.
BranchFn = Callable[[Optional[str]], Optional[str]]
BaseFn = Callable[[list[str], Optional[str]], Optional[str]]


class Refusal(Exception):
    """A command this guard refuses; the message is shown to Claude."""


# --- tokenizing --------------------------------------------------------------


_HEREDOC = re.compile(r"(?<!<)<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def _goes_on(line: str) -> bool:
    """Whether an odd backslash at its end joins the line with the next one."""
    return (len(line) - len(line.rstrip("\\"))) % 2 == 1


def _strip_heredocs(command: str) -> str:
    """Drop heredoc bodies: they are data (a commit message), never commands.

    A body that never ends is kept: more likely what opened it was not a heredoc (a text, ``1<<N``).
    """
    out: list[str] = []
    body: list[str] = []
    delimiters: list[str] = []
    goes_on = False
    for line in command.split("\n"):
        if delimiters and not goes_on:
            body.append(line)
            if line.strip().startswith(delimiters[0]):
                delimiters.pop(0)
                out.append(line.strip())  # keep the terminator so ``EOF)`` still closes
                body = body if delimiters else []
            continue
        out.append(line)
        delimiters.extend(m.group(2) for m in _HEREDOC.finditer(line))
        goes_on = _goes_on(line)
    return "\n".join([*out, *body])


_NEXT = " ; "
_WORD_ENDS = {*" \t;&|()", _NEXT}


def _one_line(command: str) -> str:
    """The command with a separator for each new line, without comments, without the backslashes that
    join lines and without the numbers of redirections (the ``2`` of ``2>&1`` is not an argument)."""
    out: list[str] = []
    quote = ""
    i = 0
    while i < len(command):
        ch = command[i]
        if ch == "\\" and quote != "'":
            pair = command[i : i + 2]
            if pair != "\\\n":
                out.append(pair)
            i += 2
            continue
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (not out or out[-1] in _WORD_ENDS):
            end = command.find("\n", i)
            i = len(command) if end < 0 else end
            continue
        elif ch in "<>":
            j = len(out)
            while j and out[j - 1].isdigit():
                j -= 1
            if not j or out[j - 1] in _WORD_ENDS:
                del out[j:]
        elif ch in "\n`":
            ch = _NEXT  # a newline or an unquoted backtick starts another command
        out.append(ch)
        i += 1
    return "".join(out)


def _tokens(command: str) -> list[str]:
    text = _one_line(_strip_heredocs(command))
    lex = shlex.shlex(text, posix=True, punctuation_chars=";&|()<>")
    lex.whitespace_split = True
    lex.commenters = ""  # already out; shlex would drop the lines after them too
    return list(lex)


def simple_commands(command: str, depth: int = 0) -> Iterator[list[str]]:
    """Yield the argv of every simple command, recursing into ``sh -c`` and ``$(...)``."""
    if depth > 4:
        raise Refusal("command nests shells too deeply to inspect")
    argv: list[str] = []
    for tok in [*_tokens(command), "\n"]:
        if tok in _SEPARATORS or set(tok) <= set(";&|()\n"):
            if argv:
                yield from _expand(argv, depth)
            argv = []
        else:
            argv.append(tok)


def _shell_c_script(core: list[str]) -> str | None:
    """The command string of ``sh -c STRING`` (``-c`` anywhere in the leading option clusters)."""
    if not core or Path(core[0]).name not in _SHELLS:
        return None
    has_c = False
    for a in core[1:]:
        if a.startswith("-") and not a.startswith("--") and len(a) > 1:
            has_c = has_c or "c" in a[1:]
        elif has_c:
            return a
        else:
            return None
    return None


def _drop_redirections(argv: list[str]) -> list[str]:
    out: list[str] = []
    skip = False
    for tok in argv:
        if skip:
            skip = False
        elif set(tok) <= set("<>&"):
            skip = True  # the operator and its target
        else:
            out.append(tok)
    return out


def _expand(argv: list[str], depth: int) -> Iterator[list[str]]:
    for tok in argv:
        for m in _SUBST.finditer(tok):
            yield from simple_commands(m.group(1) or m.group(2) or "", depth + 1)
    for core in _cores(_drop_redirections(argv)):
        script = _shell_c_script(core)
        if script is not None:
            yield from simple_commands(script, depth + 1)
        elif core and core[0] == "eval":
            yield from simple_commands(" ".join(core[1:]), depth + 1)
        else:
            yield core


def _is_judged(word: str) -> bool:
    name = Path(word).name
    return name in {"git", "gh", "gs", "eval"} | _SHELLS or bool(_INTERPRETER.match(name))


def _cores(argv: list[str]) -> list[list[str]]:
    """What can be the command that runs, without what goes in front of it.

    A wrapper can take values of its own, like the seconds of ``timeout``, and one can have the name of a program
    (``sudo -u git``): so behind a wrapper it is the command from each word that is judged.
    """
    i = 0
    wrapped = False
    while i < len(argv):
        word = argv[i]
        if word == "uv" and argv[i + 1 : i + 2] == ["run"]:
            i += 2
            while i < len(argv) and argv[i].startswith("-"):
                i += 2 if argv[i] in _UV_RUN_OPTS_WITH_VALUE else 1
            continue
        if word in _RESERVED or _ASSIGNMENT.match(word) or Path(word).name in _WRAPPERS or (i and word.startswith("-")):
            wrapped = wrapped or Path(word).name in _WRAPPERS
            i += 1
            continue
        break
    later = [argv[j:] for j in range(i + 1, len(argv)) if _is_judged(argv[j])] if wrapped else []
    return [argv[i:], *later]


def _positionals(args: list[str], with_value: set[str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(args):
        a = args[i]
        if a in with_value:
            i += 2
            continue
        if not a.startswith(("-", "+")) or a == "-":
            out.append(a)
        i += 1
    return out


def code_refusal(argv: list[str], command: str) -> str | None:
    """Refuse code the guard cannot parse that could push or merge: inline ``-c``/``-e`` code,
    and anything an interpreter reads from stdin (a heredoc, a pipe), judged on the raw text."""
    if not argv:
        return None
    name = Path(argv[0]).name
    args = argv[1:]
    if name in _SHELLS:
        # `-c` bodies are parsed (see _expand); a script file is not inspected.
        if (
            "-s" in args
            or not _positionals(args, {"-o", "+o", "-O", "+O", "--rcfile", "--init-file"})
            or (_positionals(args, set())[:1] == ["-"])
        ):
            if _CODE_MENTIONS.search(command):
                return f"{name} reads commands from stdin here and this command mentions a push or a merge"
        return None
    if not _INTERPRETER.match(name):
        return None
    for i, a in enumerate(args):
        if a in {"-c", "-e", "--eval"} and i + 1 < len(args):
            if _CODE_MENTIONS.search(args[i + 1]):
                return f"inline {name} code that runs a push or a merge cannot be inspected; run the command directly"
            return None
    if "-m" in args:
        return None
    pos = _positionals(args, {"-W", "-X", "-r", "--require"})
    if (not pos or pos[0] == "-") and _CODE_MENTIONS.search(command):
        return f"{name} reads code from stdin here and this command mentions a push or a merge"
    return None


# --- git push ------------------------------------------------------------------


def _git_subcommand(argv: list[str]) -> tuple[str | None, str | None, list[str]]:
    """(subcommand, -C dir, rest) for a git argv, else (None, None, [])."""
    if not argv or Path(argv[0]).name != "git":
        return None, None, []
    cwd: str | None = None
    i = 1
    while i < len(argv) and argv[i].startswith("-"):
        opt = argv[i]
        if opt in _GIT_OPTS_WITH_VALUE:
            if opt == "-C" and i + 1 < len(argv):
                cwd = str(Path(cwd or ".") / argv[i + 1]) if cwd else argv[i + 1]
            i += 2
        else:
            i += 1
    if i >= len(argv):
        return None, cwd, []
    return argv[i], cwd, argv[i + 1 :]


def _parse_push(args: list[str]) -> tuple[set[str], list[str]]:
    """(destructive flags, positionals) of a ``git push`` argument list."""
    flags: set[str] = set()
    positionals: list[str] = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--":
            positionals.extend(args[i + 1 :])
            break
        if arg.startswith("--"):
            name = arg.split("=", 1)[0]
            if name in _PUSH_DESTRUCTIVE_LONG:
                flags.add(name)
            elif name == "--repo":
                flags.add("--repo")
            elif name == "--all" or name == "--branches":
                flags.add("--all")
            if name in _PUSH_OPTS_WITH_VALUE and "=" not in arg:
                i += 1
        elif arg.startswith("-") and len(arg) > 1:
            cluster = arg[1:]
            for j, ch in enumerate(cluster):
                if ch == "f":
                    flags.add("--force")
                elif ch == "d":
                    flags.add("--delete")
                elif ch == "o":
                    if j == len(cluster) - 1:
                        i += 1  # value is the next word
                    break  # rest of the cluster is the value
        else:
            positionals.append(arg)
        i += 1
    return flags, positionals


def _short(ref: str) -> str:
    for prefix in ("refs/heads/", "heads/"):
        if ref.startswith(prefix):
            return ref[len(prefix) :]
    return ref


def _hits_protected(ref: str) -> str | None:
    name = _short(ref)
    for branch in PROTECTED:
        if name == branch or ("*" in name and fnmatch.fnmatchcase(branch, name)):
            return branch
    return None


def push_refusal(args: list[str], cwd: str | None, current_branch: BranchFn) -> str | None:
    """Why this ``git push`` is refused, or None."""
    flags, positionals = _parse_push(args)
    # `--repo` names the remote, so every positional is a refspec.
    refspecs = positionals if "--repo" in flags else positionals[1:]
    if "--mirror" in flags:
        return "git push --mirror rewrites every remote ref, including main and dev"
    if "--all" in flags and flags & {"--force", "--force-with-lease", "--force-if-includes", "--prune"}:
        return "a forced/pruning git push --all reaches main and dev"
    if "--prune" in flags and not refspecs:
        # The configured push refspec decides what is pruned, and a wildcard one reaches every
        # remote branch; it is not resolved here, so the push is treated as touching main/dev.
        return "git push --prune without a refspec can delete any remote branch, including main and dev"
    destructive = bool(flags & (_PUSH_DESTRUCTIVE_LONG - {"--mirror"}))
    targets: list[tuple[str, bool]] = []  # (destination, destructive)
    if not refspecs:
        targets.append(("HEAD", destructive))
    for spec in refspecs:
        forced = spec.startswith("+")
        spec = spec.lstrip("+")
        src, sep, dst = spec.partition(":")
        deletes = bool(sep) and src == ""
        dest = dst if sep else src
        targets.append((dest or src, destructive or forced or deletes))
    for dest, is_destructive in targets:
        if not is_destructive:
            continue
        if dest == "HEAD" or dest == "@":
            branch = current_branch(cwd)
            if branch is None:
                return "destructive git push with an implicit destination, and the current branch is unknown"
            dest = branch
        hit = _hits_protected(dest)
        if hit:
            return f"destructive git push (force/delete/prune) to protected branch '{hit}'"
    return None


def git_current_branch(cwd: str | None) -> str | None:
    try:
        out = subprocess.run(
            ["git", "symbolic-ref", "--short", "-q", "HEAD"],  # works on an unborn branch too
            cwd=cwd or None,
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() or None


# --- gh merges -------------------------------------------------------------------


def _gh_subcommand(argv: list[str]) -> tuple[list[str], list[str]]:
    """(global flags, rest) for a gh argv; rest starts at the subcommand."""
    if not argv or Path(argv[0]).name != "gh":
        return [], []
    flags: list[str] = []
    i = 1
    while i < len(argv) and argv[i].startswith("-"):
        flags.append(argv[i])
        if argv[i] in {"-R", "--repo"} and i + 1 < len(argv):
            flags.append(argv[i + 1])
            i += 1
        i += 1
    return flags, argv[i:]


def gh_pr_base(selector: list[str], cwd: str | None) -> str | None:
    try:
        out = subprocess.run(
            ["gh", "pr", "view", *selector, "--json", "baseRefName", "--jq", ".baseRefName"],
            cwd=cwd or None,
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() or None


def _api_is_write(args: list[str]) -> bool:
    for i, a in enumerate(args):
        if a in {"-X", "--method"} and i + 1 < len(args):
            return args[i + 1].upper() != "GET"
        if a.startswith("--method=") or (a.startswith("-X") and len(a) > 2):
            return a.split("=", 1)[-1].removeprefix("-X").upper() != "GET"
    # gh api switches to POST when any field is passed.
    return any(
        a in {"-f", "-F", "--field", "--raw-field", "--input"}
        or a.startswith(("--field=", "--raw-field=", "--input="))
        or (a[:2] in {"-f", "-F"} and len(a) > 2)  # glued short form: -fbase=main
        for a in args
    )


_MERGE_MUTATION = re.compile(r"\b(mergePullRequest|enablePullRequestAutoMerge)\b")


def _graphql_payloads(args: list[str]) -> list[str]:
    """Files a ``gh api`` call reads its body from: ``--input F`` and ``-F key=@F`` ("-" = stdin)."""
    out: list[str] = []
    for i, a in enumerate(args):
        nxt = args[i + 1] if i + 1 < len(args) else ""
        if a == "--input":
            out.append(nxt)
        elif a.startswith("--input="):
            out.append(a.split("=", 1)[1])
        elif a in {"-F", "--field"} and "=@" in nxt:
            out.append(nxt.split("=@", 1)[1])
        elif a.startswith("--field=") and "=@" in a[len("--field=") :]:
            out.append(a.split("=@", 1)[1])
    return out


def _read_payload(name: str, cwd: str | None) -> str | None:
    """The text of a ``gh api`` body file, or None when it is stdin or unreadable."""
    if name in {"", "-"}:
        return None
    path = Path(name) if Path(name).is_absolute() or not cwd else Path(cwd) / name
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _payload_refusal(args: list[str], cwd: str | None) -> str | None:
    for name in _graphql_payloads(args):
        body = _read_payload(name, cwd)
        if body is None:
            return f"GraphQL body {name or '-'!r} is stdin or unreadable, so a merge mutation cannot be ruled out"
        if _MERGE_MUTATION.search(body):
            return "GraphQL PR merge mutations bypass gh pr merge; use gh pr merge (ADR-0014 says who merges)"
    return None


_PROTECTED_BASE = re.compile(rf"(refs/heads/)?({'|'.join(MERGE_PROTECTED)})")


def _merges_bases(args: list[str], cwd: str | None) -> list[str | None]:
    """Every ``base`` a ``/merges`` call sends: field args, ``-F base=@file`` and ``--input`` JSON.

    None stands for a base the guard cannot read (stdin, an unreadable or non-JSON body).
    """
    out: list[str | None] = []
    for i, a in enumerate(args):
        nxt = args[i + 1] if i + 1 < len(args) else ""
        field = None
        if a in {"-f", "-F", "--field", "--raw-field"}:
            field, typed = nxt, a in {"-F", "--field"}
        elif a.startswith(("--field=", "--raw-field=")):
            field, typed = a.split("=", 1)[1], a.startswith("--field=")
        elif a[:2] in {"-f", "-F"} and len(a) > 2:
            field, typed = a[2:], a[:2] == "-F"
        if field is not None and field.startswith("base="):
            value = field[len("base=") :]
            if typed and value.startswith("@"):
                body = _read_payload(value[1:], cwd)
                value = body.strip() if body is not None else None
            out.append(value)
        if a == "--input" or a.startswith("--input="):
            body = _read_payload(nxt if a == "--input" else a.split("=", 1)[1], cwd)
            try:
                data = json.loads(body) if body is not None else None
            except json.JSONDecodeError:
                data = None
            out.append(str(data.get("base", "")) if isinstance(data, dict) else None)
    return out


_STACK_MERGE = "merging a stack lands every layer below the chosen PR in its trunk: a person merges it (ADR-0010)"


# Written like this and alone, nothing in the command can change which PR is merged or where.
_PR_MERGE = re.compile(r"gh pr merge (\d+) --merge --match-head-commit [0-9a-f]{40}")


def _pr_merge_refusal(command: str, pr_base: BaseFn, cwd: str | None) -> str | None:
    form = _PR_MERGE.fullmatch(command.strip())
    if form is None:
        return "write it alone and exactly as: gh pr merge NUMBER --merge --match-head-commit FULL_SHA (ADR-0014)"
    base = pr_base([form.group(1)], cwd)
    if base is None:
        return "gh pr merge: could not resolve the PR's base branch, so a merge into main cannot be ruled out"
    if base in MERGE_PROTECTED:
        return f"gh pr merge into '{base}' is a production release: the user merges it"
    if base != INTEGRATION:
        return f"gh pr merge goes only into '{INTEGRATION}', and this PR's base is '{base}': a person merges it"
    return None


def _only_searches(argv: list[str]) -> bool:
    """Whether the words can only be what to look for: these programs run none of them."""
    name = Path(argv[0]).name if argv else ""
    return name in {"grep", "egrep", "fgrep", "rg"} or _git_subcommand(argv)[0] in {"log", "grep"}


def _says_merge(argv: list[str], group: str) -> bool:
    """Whether the words are ``group merge``, also with flags between them, whatever program is in front."""
    return any(
        word == group and (argv[i + 1 : i + 2] == ["merge"] or (argv[i + 1][:1] == "-" and "merge" in argv[i + 2 :]))
        for i, word in enumerate(argv[:-1])
    )


def merge_refusal(argv: list[str], command: str, pr_base: BaseFn, cwd: str | None = None) -> str | None:
    if _only_searches(argv):
        return None
    # `gs` is the wrapper `gh stack alias` installs for `gh stack`.
    if _says_merge(argv, "stack") or _says_merge(argv, "gs"):
        return _STACK_MERGE
    if _says_merge(argv, "pr"):
        return _pr_merge_refusal(command, pr_base, cwd)
    _, rest = _gh_subcommand(argv)
    if not rest or rest[0] != "api":
        return None
    args = rest[1:]
    text = " ".join(args)
    if _MERGE_MUTATION.search(text):
        return "GraphQL PR merge mutations bypass gh pr merge; use gh pr merge (ADR-0014 says who merges)"
    if "graphql" in args:
        why = _payload_refusal(args, cwd)
        if why:
            return why
    endpoint = next((a for a in args if not a.startswith("-") and "/" in a), "")
    if re.search(r"/pulls/[^/]+/merge(-async)?/?$", endpoint) and _api_is_write(args):
        return "REST PR merge endpoints bypass gh pr merge; use gh pr merge (ADR-0014 says who merges)"
    if re.search(r"/merges/?$", endpoint) and _api_is_write(args):
        for base in _merges_bases(args, cwd):
            if base is None:
                return "the /merges body is stdin or unreadable, so a merge into main cannot be ruled out"
            if _PROTECTED_BASE.fullmatch(base):
                return "a branch merge into main via the REST API is a production release"
    return None


# --- containers ------------------------------------------------------------------

_CONTAINER_PROGRAMS = {"docker", "podman", "nerdctl", "docker-compose", "podman-compose"}
# Programs whose words are a text to write or look for, unless they are the name of a user (`sudo -u git`).
_TAKES_TEXT = {"git", "gh", "grep", "egrep", "fgrep", "rg", "echo"}
_USER_FLAGS = {"-u", "-g", "--user", "--group"}
# `-v /dev:/dev`, also behind other short flags and with the value stuck to it: `-itv/dev:/dev`.
_SHORT_VOLUME = re.compile(r"-[a-zA-Z]*?v(?:=?(/.*))?")
_COMMAND_ENDS = re.compile(r"[;&|()\n]")
_COMPOSE_PRIVILEGED = re.compile(r"^[ \t]*privileged:[ \t]*(true|yes|on)\b", re.MULTILINE | re.IGNORECASE)
_HOST_DEVICE = re.compile(r"/dev(/?|/(tty|dri|input|console|fb|kvm|mem|uinput).*)")
_SYSTEM_INIT = re.compile(r"(/usr)?(/s?bin/init|/lib/systemd/systemd)")
_ALL_CAPABILITIES = re.compile(r"(CAP_)?(ALL|SYS_ADMIN|SYS_TTY_CONFIG)", re.IGNORECASE)


def _container_args(words: list[str]) -> list[str]:
    """What follows ``docker`` or ``podman`` when it is the program that runs, not a word in a text.

    Behind a wrapper any word can come first: the values of its options are not known here.
    """
    wrapped = False
    for i, word in enumerate(words):
        name = Path(word).name
        if name in _CONTAINER_PROGRAMS:
            return words[i + 1 :]
        if wrapped and name in _TAKES_TEXT and words[i - 1] not in _USER_FLAGS:
            break
        wrapped = wrapped or name in _WRAPPERS
        prefix = wrapped or word in _RESERVED or name in _SHELLS or _ASSIGNMENT.match(word) or word.startswith("-")
        if not prefix and not word[:1].isdigit():
            break
    return []


def _takes_over(args: list[str]) -> bool:
    for i, arg in enumerate(args):
        flag, _, value = arg.partition("=")
        value = value or (args[i + 1] if i + 1 < len(args) else "")
        volume = _SHORT_VOLUME.fullmatch(arg)
        if volume:
            flag, value = "-v", volume.group(1) or value
        if flag == "--privileged" and arg not in {"--privileged=false", "--privileged=0"}:
            return True
        if flag in {"--device", "-v", "--volume"} and _HOST_DEVICE.fullmatch(value.split(":")[0]):
            return True
        if flag == "--device-cgroup-rule" or (flag == "--device" and value.startswith("/dev")):
            return True
        if flag == "--cap-add" and any(_ALL_CAPABILITIES.fullmatch(name) for name in value.split(",")):
            return True
        if flag == "--systemd" and value == "always":
            return True
        if any(_HOST_DEVICE.fullmatch(m) for m in re.findall(r"(?:source|src)=([^,]*)", arg)):
            return True
        if _SYSTEM_INIT.fullmatch(arg) or (flag == "--entrypoint" and _SYSTEM_INIT.fullmatch(value)):
            return True
    return False


def container_refusal(command: str) -> str | None:
    """Refuse a container that can take over the computer, in the spellings that people and agents use.

    It reads the command and nothing else. Out of its sight, for the review: what a script, an alias, a variable or a
    compose file runs, a command inside backticks, Docker's own API or socket, another computer, and other tools that
    start a whole system.
    """
    text = command.replace("\\\n", "").replace('"', "").replace("'", "")
    if _COMPOSE_PRIVILEGED.search(text) or any(
        _takes_over(_container_args(part.split())) for part in _COMMAND_ENDS.split(text)
    ):
        return (
            "a container with every privilege, the computer's devices or a whole system inside can take over the "
            "computer and close the person's session (AGENTS.md rule 11); use an ordinary container and "
            "fake commands, or leave it to CI"
        )
    return None


# --- entry -------------------------------------------------------------------------


def refusal(
    command: str,
    cwd: str | None = None,
    current_branch: BranchFn = git_current_branch,
    pr_base: BaseFn = gh_pr_base,
) -> str | None:
    """Why ``command`` is refused, or None to let it run."""
    why = container_refusal(command)
    if why:
        return why
    try:
        commands = list(simple_commands(command))
    except Refusal as exc:
        return str(exc)
    except ValueError as exc:
        if re.search(r"\bpush\b|\bmerge", command):
            return f"could not parse a command that mentions push/merge ({exc}); split it into simpler commands"
        return None
    for argv in commands:
        sub, git_cwd, rest = _git_subcommand(argv)
        if sub == "push":
            where = str(Path(cwd) / git_cwd) if cwd and git_cwd else (git_cwd or cwd)
            why = push_refusal(rest, where, current_branch)
            if why:
                return why
        why = merge_refusal(argv, command, pr_base, cwd) or code_refusal(argv, command.replace("\\\n", ""))
        if why:
            return why
    return None


_MENTIONS_PUSH_OR_MERGE = re.compile(r"\bpush\b|\bmerge")


def main() -> int:
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
        tool_input = data.get("tool_input") or {}
        command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
        cwd = data.get("cwd")
        why = refusal(command, cwd if isinstance(cwd, str) else None)
    except Exception as exc:
        if not _MENTIONS_PUSH_OR_MERGE.search(raw):
            return 0
        why = f"bash_guard could not judge a command mentioning push/merge ({type(exc).__name__})"
    if why:
        print(f"BLOCK: {why}.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
