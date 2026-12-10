#!/usr/bin/env bash
# Redeploy the committed main branch of the existing GitHub Pages repository.
set -euo pipefail

repo=ypf05/ccf-ddl
command -v gh >/dev/null || { echo 'Install GitHub CLI first.' >&2; exit 1; }
gh auth status --hostname github.com --active
if [ "$(gh api "repos/$repo/pages" --jq .build_type)" != workflow ]; then
  echo 'Set the Pages publishing source to GitHub Actions in the repository settings.' >&2
  exit 1
fi

gh workflow run pages.yml --repo "$repo" --ref main
echo "Track the run at https://github.com/$repo/actions/workflows/pages.yml"
