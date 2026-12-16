#!/usr/bin/env bash
# Apply the "protect-main" ruleset to this repo on GitHub: require the check and test CI jobs,
# block force-push and branch deletion, and let repository admins bypass (so automation keeps working).
# Rulesets do not copy over when a repo is created from a template, so run this once per new repo.
# Needs: gh, logged in with admin rights on the repo. Safe to re-run (updates the ruleset in place).
set -euo pipefail
cd "$(dirname "$0")/.."
repo="$(gh repo view --json nameWithOwner -q .nameWithOwner)"
name="protect-main"
body='{
  "name": "protect-main",
  "target": "branch",
  "enforcement": "active",
  "bypass_actors": [{ "actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always" }],
  "conditions": { "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] } },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    { "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": false,
        "required_status_checks": [{ "context": "check" }, { "context": "test" }]
      } }
  ]
}'
id="$(gh api "repos/$repo/rulesets" --jq ".[] | select(.name==\"$name\") | .id" | head -n1)"
if [ -n "$id" ]; then
  printf '%s' "$body" | gh api -X PUT "repos/$repo/rulesets/$id" --input - --jq '"updated ruleset \(.id) on '"$repo"'"'
else
  printf '%s' "$body" | gh api -X POST "repos/$repo/rulesets" --input - --jq '"created ruleset \(.id) on '"$repo"'"'
fi
