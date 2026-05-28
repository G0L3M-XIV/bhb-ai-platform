#!/usr/bin/env python3
"""rewrite-spec-links.py — convert relative cross-repo doc links to version-pinned VCS URLs.

Applied at the moment a consumer repo's spec set is moved out of the co-located
single-tree baseline into its own repo. The script finds every link (body and
frontmatter `related:`) targeting `…/2026-05-27-ai-base-design/<file>.md[#anchor]`
in the target spec directory, and rewrites it to the version-pinned URL the
adopter pins (per docs/conventions/cross-repo-spec-references.md).

VCS-agnostic via the --vcs-base-template parameter. Templates carry a {tag}
placeholder that is filled in from --pinned-tag.

Bitbucket (v1):
    https://bitbucket.org/<workspace>/bhb-ai-base/src/{tag}/docs/specs/2026-05-27-ai-base-design/<file>.md
GitLab (later):
    https://<host>/bhb-ai/bhb-ai-base/-/blob/{tag}/docs/specs/2026-05-27-ai-base-design/<file>.md

Usage:
    python3 rewrite-spec-links.py \\
        --spec-dir /Users/almi/BHB/bhb-ai/<consumer>/docs/specs \\
        --pinned-tag v0.1.0 \\
        --vcs-base-template 'https://bitbucket.org/<workspace>/bhb-ai-base/src/{tag}'

Idempotent: re-running with the same args produces no further changes.
"""
from __future__ import annotations
import argparse
import re
import sys
from pathlib import Path

AI_BASE_SPEC_DIR = "2026-05-27-ai-base-design"
# Match either body `[txt](relative)` or frontmatter `- relative` entries.
# Relative target shape: any number of ../ then 2026-05-27-ai-base-design/<file>.md[#anchor]
LINK_RE = re.compile(
    r"((?:\.\./)+)" + re.escape(AI_BASE_SPEC_DIR) + r"/([^)\s]+\.md)(#[^)\s]+)?"
)


def rewrite_text(text: str, url_prefix: str) -> tuple[str, int]:
    """Replace every relative ai-base ref with a version-pinned URL.
    Returns the rewritten text and the count of substitutions."""
    count = 0

    def _sub(match: re.Match[str]) -> str:
        nonlocal count
        count += 1
        file_part = match.group(2)
        anchor = match.group(3) or ""
        return f"{url_prefix}/docs/specs/{AI_BASE_SPEC_DIR}/{file_part}{anchor}"

    return LINK_RE.sub(_sub, text), count


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--spec-dir", required=True, type=Path,
                        help="Directory to walk for .md files (recursive).")
    parser.add_argument("--pinned-tag", required=True,
                        help="The ai-base tag the consumer pins, e.g. v0.1.0.")
    parser.add_argument("--vcs-base-template", required=True,
                        help="URL template with {tag} placeholder, ending before /docs/.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print what would change without writing.")
    args = parser.parse_args(argv)

    if "{tag}" not in args.vcs_base_template:
        print("error: --vcs-base-template must contain {tag}", file=sys.stderr)
        return 1

    url_prefix = args.vcs_base_template.format(tag=args.pinned_tag)

    spec_dir: Path = args.spec_dir
    if not spec_dir.is_dir():
        print(f"error: not a directory: {spec_dir}", file=sys.stderr)
        return 1

    files_changed = 0
    total_subs = 0
    for path in sorted(spec_dir.rglob("*.md")):
        text = path.read_text()
        new_text, count = rewrite_text(text, url_prefix)
        if count == 0:
            continue
        total_subs += count
        files_changed += 1
        if args.dry_run:
            print(f"[dry-run] {path}: {count} link(s) would be rewritten")
        else:
            path.write_text(new_text)
            print(f"[done]    {path}: {count} link(s) rewritten")

    print(f"\nSummary: {files_changed} file(s), {total_subs} link(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))