#!/usr/bin/env bash
# Interactive installer for the skills and agents in this repository.
# Source: https://github.com/UVADS/ai-tools-skills-agents
#
# Usage:
#   curl -fsSL <url>/install.sh | bash               # pick from a menu
#   curl -fsSL <url>/install.sh | bash -s -- hermes  # install by name
#   curl -fsSL <url>/install.sh | bash -s -- all     # install everything
#
# Skills go to ~/.claude/skills/<name>/, agents to ~/.claude/agents/<name>.md.
# Re-running updates what you select. User data listed in KEEP is preserved.

set -euo pipefail

REPO="UVADS/ai-tools-skills-agents"
BRANCH="main"
CLAUDE_DIR="${HOME}/.claude"

# ---------------------------------------------------------------------------
# Registry. One line per item, fields separated by "|":
#   name | kind (skill|agent) | path in repo | description | requires | keep
# requires: space-separated names installed along with this item.
# keep:     space-separated paths inside an installed skill that hold user data
#           and survive updates (the repo copy is used only on first install).
# ---------------------------------------------------------------------------
REGISTRY="
hermes|skill|skills/hermes|Read-only, execution-order code walkthrough|mneme|
mneme|skill|skills/mneme|Personal library of reusable code snippets|hermes|library INDEX.md
python-vscode-setup|skill|skills/python-vscode-setup|Scaffold a Python project for VS Code||
juniper|agent|agents/senior-code-reviewer/JUNIPER.md|Code review for clarity, errors, logging, comments||
"

# Commands run after an item is installed. Add a case for new items as needed.
post_install() {
  case "$1" in
    mneme)
      if command -v python3 >/dev/null 2>&1; then
        python3 "${CLAUDE_DIR}/skills/mneme/scripts/reindex.py" >/dev/null && echo "  Rebuilt Mneme index."
      else
        echo "  Warning: python3 not found. Mneme needs it to rebuild its index." >&2
      fi
      ;;
  esac
}

# ---------------------------------------------------------------------------

NAMES=()
while IFS='|' read -r name _; do
  [ -n "$name" ] && NAMES+=("$name")
done <<< "$REGISTRY"

field() {  # field <name> <index 2-6>
  printf '%s\n' "$REGISTRY" | awk -F'|' -v n="$1" -v i="$2" '$1 == n { print $i }'
}

is_known() { printf '%s\n' "${NAMES[@]}" | grep -qx "$1"; }

# Install a skill directory, carrying over the "keep" paths from the old copy.
install_skill() {
  local name="$1" src="$2" keep="$3"
  local dest="${CLAUDE_DIR}/skills/${name}"
  local stage="${TMP_DIR}/stage-${name}"

  cp -R "$src" "$stage"
  for k in $keep; do
    if [ -e "${dest}/${k}" ]; then
      rm -rf "${stage:?}/${k}"
      mv "${dest}/${k}" "${stage}/${k}"
    fi
  done
  rm -rf "$dest"
  mv "$stage" "$dest"
  echo "Installed skill ${name} -> ${dest}"
}

install_agent() {
  local name="$1" src="$2"
  local dest="${CLAUDE_DIR}/agents/${name}.md"
  cp "$src" "$dest"
  echo "Installed agent ${name} -> ${dest}"
}

# Wrapped in a function so a truncated download cannot run a partial script.
main() {
  for cmd in curl tar awk; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "Error: '$cmd' is required." >&2; exit 1; }
  done

  local picked=()

  if [ "$#" -gt 0 ]; then
    if [ "$1" = "all" ]; then
      picked=("${NAMES[@]}")
    else
      for arg in "$@"; do
        is_known "$arg" || { echo "Error: unknown item '$arg'." >&2; exit 1; }
        picked+=("$arg")
      done
    fi
  else
    # Menu. Read from the terminal, since stdin is the script under curl | bash.
    [ -r /dev/tty ] || { echo "Error: no terminal. Pass item names as arguments." >&2; exit 1; }

    echo "Available items:"
    local i=1 req
    for name in "${NAMES[@]}"; do
      req="$(field "$name" 5)"
      printf '  %2d) %-22s %-6s %s%s\n' "$i" "$name" "$(field "$name" 2)" \
        "$(field "$name" 4)" "${req:+ (installs with: ${req})}"
      i=$((i + 1))
    done
    echo
    printf 'Enter numbers separated by spaces, "a" for all, or "q" to quit: '
    local reply
    read -r reply < /dev/tty

    case "$reply" in
      q|Q|"") echo "Nothing installed."; exit 0 ;;
      a|A|all) picked=("${NAMES[@]}") ;;
      *)
        for n in $reply; do
          case "$n" in
            *[!0-9]*) echo "Error: '$n' is not a number." >&2; exit 1 ;;
          esac
          if [ "$n" -lt 1 ] || [ "$n" -gt "${#NAMES[@]}" ]; then
            echo "Error: $n is out of range." >&2; exit 1
          fi
          picked+=("${NAMES[$((n - 1))]}")
        done
        ;;
    esac
  fi

  [ "${#picked[@]}" -gt 0 ] || { echo "Nothing installed."; exit 0; }

  # Add required companions until nothing new is added, then de-duplicate.
  local selected=" " changed=1 name dep
  for name in "${picked[@]}"; do
    case "$selected" in *" $name "*) ;; *) selected="${selected}${name} " ;; esac
  done
  while [ "$changed" -eq 1 ]; do
    changed=0
    for name in $selected; do
      for dep in $(field "$name" 5); do
        case "$selected" in
          *" $dep "*) ;;
          *) selected="${selected}${dep} "; changed=1; echo "Adding ${dep} (required by ${name})." ;;
        esac
      done
    done
  done

  TMP_DIR="$(mktemp -d)"
  trap 'rm -rf "$TMP_DIR"' EXIT

  echo "Downloading ${REPO}@${BRANCH}..."
  curl -fsSL "https://codeload.github.com/${REPO}/tar.gz/refs/heads/${BRANCH}" \
    | tar -xz -C "$TMP_DIR" --strip-components=1

  mkdir -p "${CLAUDE_DIR}/skills" "${CLAUDE_DIR}/agents"

  local kind src
  for name in $selected; do
    kind="$(field "$name" 2)"
    src="${TMP_DIR}/$(field "$name" 3)"
    [ -e "$src" ] || { echo "Error: ${src#"$TMP_DIR"/} not found in download." >&2; exit 1; }
    case "$kind" in
      skill) install_skill "$name" "$src" "$(field "$name" 6)" ;;
      agent) install_agent "$name" "$src" ;;
      *) echo "Error: unknown kind '$kind' for ${name}." >&2; exit 1 ;;
    esac
    post_install "$name"
  done

  echo "Done. Restart Claude Code to load the new items."
}

main "$@"
