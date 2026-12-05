#!/usr/bin/env bash
# Fail when skill or command text contains a `$` directly before a digit.
#
# When a skill or command is invoked with arguments, Claude Code substitutes
# `$0`, `$1`, ... in its text with those arguments, so a price like `$0.25`
# loads as `<first word>.25` (issue #15). Write prices as `0.25 USD` instead.
#
# Only SKILL.md and commands/*.md go through argument substitution. Files a
# skill tells Claude to Read (references/, assets/) are loaded verbatim, so
# they are not checked.
#
# Usage: scripts/check-skill-text.sh [root]   (root defaults to plugins)
set -euo pipefail

root="${1:-plugins}"
status=0

while IFS= read -r -d '' file; do
  if grep -nE '\$[0-9]' "$file" | sed "s|^|$file:|"; then
    status=1
  fi
done < <(find "$root" -type f \( -name SKILL.md -o -path '*/commands/*.md' \) -print0)

if [ "$status" -ne 0 ]; then
  echo "error: \`\$\` before a digit is replaced by a skill argument on load; write prices as '0.25 USD' (see CLAUDE.md, 'Skill text')." >&2
fi
exit "$status"
