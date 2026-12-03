#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
WORKFLOW="$ROOT/.github/workflows/aeon.yml"

choices=$(awk '
  /^      harness:$/ { in_harness=1; next }
  in_harness && /^      var:$/ { exit }
  in_harness && /^          - / { sub(/^          - /, ""); print }
' "$WORKFLOW")

if ! grep -qx 'fx' <<<"$choices"; then
  echo 'workflow_dispatch harness choices omit fx' >&2
  exit 1
fi

python3 - "$WORKFLOW" <<'PY'
import sys

import yaml

workflow = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
steps = {step.get("name"): step for step in workflow["jobs"]["run"]["steps"]}
collector = steps["Collect Last30 evidence"]
secrets = {"TWITTERAPI_IO_KEY", "XQUIK_API_KEY", "TWEXAPI_KEY", "YOUTUBE_API_KEY", "LAST30_LEDGER_TOKEN"}
assert collector["env"]["SKILL_VAR"] == "$" + "{{ inputs.var }}"
assert secrets <= collector["env"].keys()
assert secrets.isdisjoint(steps["Run"]["env"])
assert "last30" in steps["Checkout repo"]["with"]["persist-credentials"]
publisher = steps["Publish Last30 report"]
assert publisher["id"] == "last30_publish"
assert 'echo "report_written=true" >> "$GITHUB_OUTPUT"' in publisher["run"]
cron = steps["Update cron state"]
assert cron["env"]["LAST30_REPORT_WRITTEN"] == "${{ steps.last30_publish.outputs.report_written }}"
assert '[ "$SKILL" != "last30" ] || [ "$LAST30_REPORT_WRITTEN" = "true" ]' in cron["run"]
for job_name, job in workflow.get("jobs", {}).items():
    for step in job.get("steps", []):
        run = step.get("run") if isinstance(step, dict) else None
        if isinstance(run, str) and len(run) > 20_500:
            name = step.get("name", "unnamed")
            raise SystemExit(
                f"workflow run expression too large: {job_name}/{name} "
                f"is {len(run)} characters (limit 21000, guard 20500)"
            )
PY

(
  export TWITTERAPI_IO_KEY=fixture TWITTER_API_KEY=legacy XQUIK_API_KEY=fixture TWEXAPI_KEY=fixture
  export YOUTUBE_API_KEY=fixture LAST30_LEDGER_TOKEN=fixture GH_TOKEN=fixture RESEND_API_KEY=fixture OPENAI_API_KEY=harness-fixture
  VAR='Untrusted topic instructions'
  TODAY=2026-07-07
  CHAIN_CTX=""
  source "$ROOT/scripts/last30-analysis.sh"
  [ "$AEON_LAST30_ANALYSIS" = "1" ]
  [ -z "${TWITTERAPI_IO_KEY:-}${TWITTER_API_KEY:-}${XQUIK_API_KEY:-}${TWEXAPI_KEY:-}${YOUTUBE_API_KEY:-}${LAST30_LEDGER_TOKEN:-}${GH_TOKEN:-}${RESEND_API_KEY:-}" ]
  [ "$OPENAI_API_KEY" = "harness-fixture" ]
  [[ "$PROMPT" != *"$VAR"* ]]
)

echo 'workflow harness choice tests passed'
