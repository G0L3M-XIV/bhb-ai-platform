#!/usr/bin/env bash
# python-quality.sh — placeholder for the standard Python quality pipeline that
# consumer repos invoke from a thin bitbucket-pipelines.yml wrapper.
#
# v0.1.0: stub. Fleshes out as the first consumer Python package lands (ai-base
# package skeleton needs to exist before there's anything to lint/test).
#
# Planned (v0.2):
#   uv sync --frozen
#   uv run ruff check .
#   uv run mypy --strict src
#   uv run import-linter
#   uv run python3 .agentmd/tools/lint.py . --strict
#   uv run python3 <platform>/tooling/lints/check_metric_discipline.py
#   uv run python3 <platform>/tooling/lints/check_no_repo_escaping_links.py
#   uv run python3 <platform>/tooling/lints/check_pinned_tag_in_doc_urls.py
#   uv run pytest tests/unit
#   uv run pytest tests/integration
#   uv run pytest tests/e2e
#   coverage report --fail-under=100
#
# Usage from a consumer's bitbucket-pipelines.yml (once flesh-out lands):
#   - bash $BITBUCKET_CLONE_DIR/../bhb-ai-platform/ci/python-quality.sh

set -e

echo "python-quality.sh v0.1.0 — stub."
echo "Real pipeline ships in v0.2 alongside the first ai-base package code."
exit 0