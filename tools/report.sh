#!/usr/bin/env bash
# Run in a clean checkout of the organization repository with the project in ./project.
set -euo pipefail
mkdir -p report
cd project
git rev-parse HEAD > ../report/revision.txt
test -s LICENSE
grep -qi 'permission is hereby granted, free of charge' LICENSE
cp LICENSE ../report/
outdated() {
  local status=0
  "$@" > ../report/updates.json || status=$?
  # Both npm and pnpm return 1 when updates exist. Reject errors and invalid JSON.
  if (( status > 1 )); then return "$status"; fi
  jq -e 'type == "object" and (has("error") | not) and (has("code") | not)' ../report/updates.json >/dev/null
  if (( status == 1 )); then jq -e 'length > 0' ../report/updates.json >/dev/null; fi
  jq -r '"Dependency updates reported for \(length) entries."' ../report/updates.json
}
if [[ -f pnpm-lock.yaml ]]; then
  manager=$(node -p 'require("./package.json").packageManager')
  [[ "$manager" =~ ^pnpm@[0-9]+\.[0-9]+\.[0-9]+$ ]]
  export PATH="$RUNNER_TEMP/pnpm-bin/bin:$PATH"
  npm install --prefix "$RUNNER_TEMP/pnpm-bin" --global --ignore-scripts --no-audit --no-fund "$manager"
  pnpm install --frozen-lockfile --ignore-scripts
  outdated pnpm -r outdated --format json
elif [[ -f package-lock.json ]]; then
  npm ci --ignore-scripts --no-audit --no-fund
  outdated npm outdated --workspaces --include-workspace-root --json
fi
if [[ -f go.mod ]]; then
  go mod download
  go mod verify
  go list -m -u all > ../report/go-modules.txt
  python3 scripts/licenses.py --check
  cp THIRD_PARTY_NOTICES.txt ../report/
fi
for manifest in Cargo.toml packages/extract-wasm/Cargo.toml; do
  if [[ -f "$manifest" ]]; then
    cargo metadata --manifest-path "$manifest" --format-version 1 --locked > ../report/cargo.json
    cargo update --manifest-path "$manifest" --dry-run > ../report/cargo-updates.txt 2>&1
  fi
done
python3 ../tools/inventory.py
