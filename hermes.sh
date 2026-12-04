#!/usr/bin/env bash
# Installs the hermes and mneme Claude Code skills into ~/.claude/skills/.
# Source: https://github.com/UVADS/ai-tools-skills-agents
#
# Usage: curl -fsSL <url>/hermes.sh | bash
#
# Re-running updates the skills. An existing Mneme library (library/ and
# INDEX.md) is preserved.

set -euo pipefail

REPO="UVADS/ai-tools-skills-agents"
BRANCH="main"
SKILLS_DIR="${HOME}/.claude/skills"

# Wrapped in a function so a truncated download cannot run a partial script.
main() {
  for cmd in curl tar; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "Error: '$cmd' is required." >&2; exit 1; }
  done

  TMP_DIR="$(mktemp -d)"
  trap 'rm -rf "$TMP_DIR"' EXIT

  echo "Downloading ${REPO}@${BRANCH}..."
  curl -fsSL "https://codeload.github.com/${REPO}/tar.gz/refs/heads/${BRANCH}" \
    | tar -xz -C "$TMP_DIR" --strip-components=1

  mkdir -p "$SKILLS_DIR"

  # Hermes: stateless, replace wholesale.
  rm -rf "${SKILLS_DIR}/hermes"
  cp -R "${TMP_DIR}/skills/hermes" "${SKILLS_DIR}/hermes"
  echo "Installed hermes -> ${SKILLS_DIR}/hermes"

  # Mneme: update skill files, keep the user's library and index.
  local mneme="${SKILLS_DIR}/mneme"
  mkdir -p "${mneme}/library"
  cp "${TMP_DIR}/skills/mneme/SKILL.md" "${mneme}/SKILL.md"
  rm -rf "${mneme}/scripts"
  cp -R "${TMP_DIR}/skills/mneme/scripts" "${mneme}/scripts"
  [ -f "${mneme}/INDEX.md" ] || cp "${TMP_DIR}/skills/mneme/INDEX.md" "${mneme}/INDEX.md"
  echo "Installed mneme  -> ${mneme}"

  if command -v python3 >/dev/null 2>&1; then
    python3 "${mneme}/scripts/reindex.py" >/dev/null && echo "Rebuilt Mneme index."
  else
    echo "Warning: python3 not found. Mneme needs it to rebuild its index." >&2
  fi

  echo "Done. Restart Claude Code to load the skills."
}

main "$@"
