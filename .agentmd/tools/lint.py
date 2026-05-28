#!/usr/bin/env python3
"""Lint markdown docs against agentmd (AM.*) rules.

Project-agnostic. Drop this script into any project that adopts agentmd
and point it at the directory you want linted. The AM.S exemption set is
hardcoded per the rule (sources/, examples.md, _INDEX.md, skill files,
node_modules, vendor docs). Domain-specific rules belong elsewhere.

Checks (every check is independent; one failure does not skip the others):

  AM.F   frontmatter has the required `summary:` field
  AM.H   no forbidden generic H2 headings (Overview, Notes, Misc, etc.)
  AM.L   every H2 starts with a 1-line italic TLDR
  AM.L.S no standalone doc exceeds 1000 lines
  AM.M   no raw HTML embeds (<details>, <iframe>, <div>, <script>, <style>)
  AM.N   _INDEX.md files have no frontmatter

Usage:
    python3 lint-claude-md.py                          # lint cwd
    python3 lint-claude-md.py ideas/ docs/             # lint specific paths
    python3 lint-claude-md.py --strict                 # exit 1 on any failure
    python3 lint-claude-md.py --silent                 # only print on failure
    python3 lint-claude-md.py --check AM.L             # one check only
    python3 lint-claude-md.py --list                   # list available checks
    python3 lint-claude-md.py --exempt-from <FILE>     # paths to skip

Exempt file format: one path per line, # comments allowed. Paths are
absolute or relative to cwd. Files matching any listed path are skipped.
"""
from __future__ import annotations
import argparse
import glob as gmod
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Callable, Iterable


FORBIDDEN_GENERIC_H2 = {
    "Overview", "Introduction", "Background", "Notes",
    "Misc", "Other", "Information", "Details",
}

# Built-in AM.S exemptions. Files matching any of these substrings are skipped.
BUILTIN_EXEMPT_SUBSTRINGS = (
    "/node_modules/",
    "/example-projects/",
    "/sources/",
    "/.template/",
    "/.claude/skills/",
)
# Basenames that are always exempt (supplementary files + nav indexes).
BUILTIN_EXEMPT_BASENAMES = {"examples.md"}

# Files matching this suffix are fragments meant for insertion into a
# primary doc (per AM.S "supplementary files paired with a primary doc").
SNIPPET_SUFFIX = "-snippet.md"


def is_exempt(path: str, extra_exempt_abs: set[str]) -> bool:
    norm = "/" + os.path.normpath(path)
    if any(s in norm for s in BUILTIN_EXEMPT_SUBSTRINGS):
        return True
    base = os.path.basename(path)
    if base in BUILTIN_EXEMPT_BASENAMES:
        return True
    if base.endswith(SNIPPET_SUFFIX):
        return True
    # `_INDEX.md` is exempt from most agentmd checks (AM.N applies *to* it)
    if base == "_INDEX.md":
        return True
    return os.path.abspath(path) in extra_exempt_abs


def walk_markdown(roots: list[str]) -> list[str]:
    """Every .md file under the given roots."""
    found: list[str] = []
    for root in roots:
        if os.path.isfile(root):
            if root.endswith(".md"):
                found.append(os.path.abspath(root))
            continue
        for dirpath, _, files in os.walk(root):
            for fn in files:
                if fn.endswith(".md"):
                    found.append(os.path.abspath(os.path.join(dirpath, fn)))
    return sorted(set(found))


def load_exempt_file(path: str | None) -> set[str]:
    """Load a list of paths to exempt from linting.

    One entry per line, # comments allowed. Each entry is either an exact path
    (absolute or relative to the exempt-file's directory) OR a glob pattern.
    Globs use Python's glob.glob semantics with recursive=True, so `**` matches
    across directory boundaries (e.g., `docs/legacy/**/*.md`). Patterns that
    match no current files are kept verbatim — they may apply to future files.
    """
    if not path or not os.path.isfile(path):
        return set()
    out: set[str] = set()
    base = os.path.dirname(os.path.abspath(path)) or "."
    with open(path) as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            target = s if os.path.isabs(s) else os.path.join(base, s)
            matched = gmod.glob(target, recursive=True)
            if matched:
                out.update(os.path.abspath(p) for p in matched)
            else:
                # Pattern matched nothing now; keep as a literal path so
                # future files at that path are still exempted.
                out.add(os.path.abspath(target))
    return out


def load_exempt_files(paths: list[str] | None) -> set[str]:
    """Union of exempt sets from multiple files. Missing files are ignored."""
    out: set[str] = set()
    for p in paths or []:
        out.update(load_exempt_file(p))
    return out


def split_frontmatter(text: str) -> tuple[str, str]:
    parts = text.split("---", 2)
    if len(parts) >= 3 and parts[0].strip() == "":
        return parts[1], parts[2]
    return "", text


def strip_code_fences(body: str) -> str:
    """Replace lines inside ``` code fences with blank lines so that example
    markdown in code blocks doesn't trigger AM.H / AM.L / AM.M checks."""
    out: list[str] = []
    in_fence = False
    for ln in body.split("\n"):
        if ln.lstrip().startswith("```"):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else ln)
    return "\n".join(out)


@dataclass
class Finding:
    file: str
    detail: str


@dataclass
class CheckResult:
    name: str
    description: str
    findings: list[Finding] = field(default_factory=list)
    files_checked: int = 0

    @property
    def ok(self) -> bool:
        return not self.findings


# ---------- checks ----------

def check_r2f(files: list[str]) -> CheckResult:
    """AM.F: frontmatter has required `summary:` field."""
    r = CheckResult("AM.F", check_r2f.__doc__.strip())
    for f in files:
        text = open(f).read()
        fm, _ = split_frontmatter(text)
        if not fm:
            r.findings.append(Finding(f, "no frontmatter present"))
        elif not re.search(r"(?m)^summary:\s*\S", fm):
            r.findings.append(Finding(f, "missing or empty `summary:`"))
        r.files_checked += 1
    return r


def check_r2h(files: list[str]) -> CheckResult:
    """AM.H: no forbidden generic H2 names (Overview, Notes, Misc, etc.)."""
    r = CheckResult("AM.H", check_r2h.__doc__.strip())
    for f in files:
        text = open(f).read()
        _, body = split_frontmatter(text)
        body_no_code = strip_code_fences(body)
        for h in re.findall(r"(?m)^## (.+)$", body_no_code):
            cleaned = h.strip().rstrip(":").strip()
            if cleaned in FORBIDDEN_GENERIC_H2:
                r.findings.append(Finding(f, f"generic H2 forbidden: '## {h}'"))
        r.files_checked += 1
    return r


HTML_COMMENT_RE = re.compile(r"^\s*<!--.*?-->\s*$")


def check_r2l(files: list[str]) -> CheckResult:
    """AM.L: every H2 starts with a 1-line italic TLDR (HTML comments skipped)."""
    r = CheckResult("AM.L", check_r2l.__doc__.strip())
    for f in files:
        text = open(f).read()
        _, body = split_frontmatter(text)
        body_no_code = strip_code_fences(body)
        sections = re.split(r"(?m)^## ", body_no_code)
        for sec in sections[1:]:
            lines = sec.split("\n")
            h = lines[0].strip()
            # First non-blank, non-HTML-comment line is where the TLDR should be.
            # HTML comments are metadata (e.g., agentmd:start markers) and don't
            # render — they shouldn't satisfy or block the TLDR position.
            rest = [l for l in lines[1:]
                    if l.strip() and not HTML_COMMENT_RE.match(l)]
            if not rest:
                r.findings.append(Finding(f, f"H2 '## {h}': empty section"))
                continue
            first = rest[0]
            if not (first.startswith("*") and first.rstrip().endswith("*")):
                r.findings.append(
                    Finding(f, f"H2 '## {h}': no italic TLDR (first line: {first[:60]!r})")
                )
        r.files_checked += 1
    return r


def check_r2ls(files: list[str]) -> CheckResult:
    """AM.L: no standalone doc exceeds 1000 lines (split into folder-of-files)."""
    r = CheckResult("AM.L.S", check_r2ls.__doc__.strip())
    for f in files:
        n = sum(1 for _ in open(f))
        if n > 1000:
            r.findings.append(Finding(f, f"{n} lines (cap 1000)"))
        r.files_checked += 1
    return r


HTML_RE = re.compile(r"(?m)^<(details|iframe|div|script|style)\b", re.IGNORECASE)


def check_r2m(files: list[str]) -> CheckResult:
    """AM.M: no raw HTML embeds (<details>, <iframe>, <div>, <script>, <style>)."""
    r = CheckResult("AM.M", check_r2m.__doc__.strip())
    for f in files:
        text = open(f).read()
        _, body = split_frontmatter(text)
        body_no_code = strip_code_fences(body)
        for m in HTML_RE.finditer(body_no_code):
            r.findings.append(Finding(f, f"raw HTML tag: <{m.group(1)}>"))
        r.files_checked += 1
    return r


def check_r2n(roots: list[str], extra_exempt: set[str]) -> CheckResult:
    """AM.N: _INDEX.md files have no frontmatter."""
    r = CheckResult("AM.N", check_r2n.__doc__.strip())
    for root in roots:
        target = root if os.path.isdir(root) else os.path.dirname(root) or "."
        for dirpath, _, files in os.walk(target):
            for fn in files:
                if fn != "_INDEX.md":
                    continue
                p = os.path.abspath(os.path.join(dirpath, fn))
                if any(s in "/" + p for s in BUILTIN_EXEMPT_SUBSTRINGS):
                    continue
                if p in extra_exempt:
                    continue
                text = open(p).read()
                if text.lstrip().startswith("---"):
                    r.findings.append(Finding(p, "_INDEX.md has frontmatter (AM.N forbids)"))
                r.files_checked += 1
    return r


# ---------- driver ----------

CHECKS_PER_FILE: list[tuple[str, Callable[[list[str]], CheckResult]]] = [
    ("AM.F", check_r2f),
    ("AM.H", check_r2h),
    ("AM.L", check_r2l),
    ("AM.L.S", check_r2ls),
    ("AM.M", check_r2m),
]
# AM.N walks _INDEX.md files specifically (which are otherwise exempt), so it
# has a different signature.
INDEX_CHECKS: list[tuple[str, Callable[[list[str], set[str]], CheckResult]]] = [
    ("AM.N", check_r2n),
]


def list_checks() -> list[tuple[str, str]]:
    out = [(n, fn.__doc__.strip()) for n, fn in CHECKS_PER_FILE]
    out += [(n, fn.__doc__.strip()) for n, fn in INDEX_CHECKS]
    return out


def run(args: argparse.Namespace) -> int:
    extra_exempt = load_exempt_files(args.exempt_from)
    roots = [os.path.abspath(p) for p in (args.paths or ["."])]
    all_md = walk_markdown(roots)
    in_scope = [f for f in all_md if not is_exempt(f, extra_exempt)]

    selected_pf = CHECKS_PER_FILE
    selected_idx = INDEX_CHECKS
    if args.check:
        selected_pf = [(n, fn) for n, fn in CHECKS_PER_FILE if n == args.check]
        selected_idx = [(n, fn) for n, fn in INDEX_CHECKS if n == args.check]
        if not selected_pf and not selected_idx:
            print(f"unknown check: {args.check}", file=sys.stderr)
            print(f"available: {', '.join(n for n, _ in list_checks())}", file=sys.stderr)
            return 2

    results: list[CheckResult] = []
    for _, fn in selected_pf:
        results.append(fn(in_scope))
    for _, fn in selected_idx:
        results.append(fn(roots, extra_exempt))

    any_failed = any(not r.ok for r in results)

    if args.silent and not any_failed:
        return 0

    lines: list[str] = []
    for r in results:
        if r.ok:
            if not args.silent:
                lines.append(f"[PASS] {r.name}: {r.description} ({r.files_checked} files)")
        else:
            lines.append(f"[FAIL] {r.name}: {r.description}")
            for f in r.findings:
                rel = os.path.relpath(f.file)
                lines.append(f"  {rel}: {f.detail}")

    if not args.silent and not args.quiet:
        passed = sum(1 for r in results if r.ok)
        lines.append("")
        lines.append(f"{len(results)} checks, {passed} passed, {len(results) - passed} failed.")

    if lines:
        print("\n".join(lines))
    if args.strict and any_failed:
        return 1
    return 0


def main() -> int:
    p = argparse.ArgumentParser(
        description="Lint markdown against agentmd (AM.*) rules.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("paths", nargs="*", help="files or directories to lint (default: cwd)")
    p.add_argument("--strict", action="store_true", help="exit 1 if any check fails")
    p.add_argument("--silent", action="store_true",
                   help="no output when all checks pass; only print findings on failure")
    p.add_argument("--quiet", action="store_true",
                   help="suppress per-check PASS lines (still prints findings + summary)")
    p.add_argument("--check", metavar="NAME", help="run a single named check")
    p.add_argument("--list", action="store_true", help="list available checks and exit")
    p.add_argument("--exempt-from", metavar="FILE", action="append",
                   help="file listing paths to skip (one per line, # comments allowed, "
                        "glob patterns with ** supported). May be passed multiple times; "
                        "results are unioned.")
    args = p.parse_args()
    if args.list:
        for n, desc in list_checks():
            print(f"  {n:8s} {desc.splitlines()[0]}")
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())