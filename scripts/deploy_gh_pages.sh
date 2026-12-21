#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_NAME="${1:-narayans-quant-cookbook}"

echo "Building static site with basePath=/${REPO_NAME}..."
cd "$ROOT_DIR/web"
NEXT_PUBLIC_BASE_PATH="/${REPO_NAME}" npm run typecheck
NEXT_PUBLIC_BASE_PATH="/${REPO_NAME}" npm run build
touch out/.nojekyll

echo "Publishing web/out to gh-pages branch..."
cd "$ROOT_DIR"
INDEX_TMP="$(pwd)/.git/gh_pages_index"
rm -f "$INDEX_TMP"
GIT_INDEX_FILE="$INDEX_TMP" git --work-tree="$(pwd)/web/out" add -f -A
TREE=$(GIT_INDEX_FILE="$INDEX_TMP" git write-tree)
COMMIT=$(git commit-tree "$TREE" -m "Deploy ${REPO_NAME} static build")
git push -f origin "${COMMIT}:refs/heads/gh-pages"
rm -f "$INDEX_TMP"

echo "Live site published! Check https://godspeedn.github.io/${REPO_NAME}/"
