#!/usr/bin/env bash
set -euo pipefail

RULES_DIR="$HOME/.codex/rules"
RULES_FILE="$RULES_DIR/default.rules"

mkdir -p "$RULES_DIR"

cat <<'RULES' > "$RULES_FILE"
# Codex rules: allow GitHub CLI commands to run outside the sandbox.
# Docs: https://developers.openai.com/codex/rules

prefix_rule(
    # Allow all `gh ...` commands without prompting.
    pattern = ["gh"],
    decision = "allow",
    justification = "Allow GitHub CLI commands without approval",
    match = [
        "gh auth status",
        "gh repo list",
        "gh pr view 123",
        "gh issue list",
    ],
)
RULES

echo "Wrote rules to $RULES_FILE"
echo "Restart Codex for changes to take effect."
