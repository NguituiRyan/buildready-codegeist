#!/usr/bin/env bash
# Runner-hours this film has used so far (limit: 10, retries included).   usage: film/tools/hours.sh
R=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
gh run list --branch film -L 100 --json databaseId --jq '.[].databaseId' | xargs -P 6 -I{} gh api "repos/$R/actions/runs/{}/jobs?filter=all&per_page=100" \
  --jq '.jobs[]|select(.completed_at!=null and .started_at!=null)|((.completed_at|fromdate)-(.started_at|fromdate))' | awk '$1>0{s+=$1;n++}END{printf "%.2f runner-hours in %d jobs\n",s/3600,n}'
