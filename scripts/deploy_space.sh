#!/usr/bin/env bash
# Publish the main branch to the Hugging Face Space.
#
# The Space reads its settings from a YAML header at the top of README.md.
# GitHub would render that header as a table, so main keeps a clean README and
# the Space gets its own branch, space-deploy, whose tree is main's tree with
# deploy/space-readme-header.yml prepended to README.md.
#
# The commit is built with git plumbing: your working tree, index and current
# branch are never touched, so this is safe to run with uncommitted work.
#
# Usage (from anywhere in the repo; Git Bash on Windows):
#   scripts/deploy_space.sh            # push to the remote named "space"
#   scripts/deploy_space.sh my-remote  # or another remote
set -euo pipefail

remote="${1:-space}"
source_ref="main"
deploy_branch="space-deploy"
header_path="deploy/space-readme-header.yml"

cd "$(git rev-parse --show-toplevel)"
source_sha="$(git rev-parse --short "$source_ref")"

# README for the Space: YAML header, blank line, main's README.
readme_blob="$(
  { git show "$source_ref:$header_path"; echo; git show "$source_ref:README.md"; } |
    git hash-object -w --stdin
)"

# main's tree with that README swapped in, built in a throwaway index.
tmp_index="$(mktemp)"
rm -f "$tmp_index"  # git wants a missing index file, not an empty one
trap 'rm -f "$tmp_index"' EXIT
GIT_INDEX_FILE="$tmp_index" git read-tree "$source_ref"
GIT_INDEX_FILE="$tmp_index" git update-index --cacheinfo "100644,$readme_blob,README.md"
tree="$(GIT_INDEX_FILE="$tmp_index" git write-tree)"

# Parent: what the Space runs now, so a rejected push never leaves a bad
# commit for the next run to build on.
git fetch -q "$remote" main
parent="$(git rev-parse FETCH_HEAD)"

if [ "$(git rev-parse "$parent^{tree}")" = "$tree" ]; then
  echo "The Space already runs $source_ref@$source_sha; nothing to push."
  exit 0
fi

commit="$(git commit-tree "$tree" -p "$parent" -m "Deploy $source_ref@$source_sha to the Space")"
git update-ref "refs/heads/$deploy_branch" "$commit"
echo "Built $deploy_branch $(git rev-parse --short "$commit") from $source_ref@$source_sha."

# The Space refuses binary files over about 100 KB that are not in Xet storage.
git push "$remote" "$deploy_branch:main"
