#!/usr/bin/env bash
# Interactive installer for the skills and agents in this repository.
# Source: https://github.com/UVADS/skills-agents
#
# Usage:
#   curl -fsSL <url>/install.sh | bash               # pick from a menu
#   curl -fsSL <url>/install.sh | bash -s -- hermes  # install by name
#   curl -fsSL <url>/install.sh | bash -s -- all     # install everything
#
# Menu keys: up/down or j/k move, space toggles, a all, n none,
#            enter installs, q quits.
#
# Skills go to ~/.claude/skills/<name>/, agents to ~/.claude/agents/<name>.md.
# Re-running updates what you select. User data listed in KEEP is preserved.

set -euo pipefail

REPO="UVADS/skills-agents"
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
citation-checker|skill|skills/citation-checker|Verify references exist and support claims||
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
    citation-checker)
      if ! command -v python3 >/dev/null 2>&1; then
        echo "  Warning: python3 not found. Citation checker needs it, plus requests (pip install requests)." >&2
      elif ! python3 -c "import requests" >/dev/null 2>&1; then
        echo "  Warning: requests not found. Citation checker needs it: pip install requests" >&2
      fi
      ;;
  esac
}

# ---------------------------------------------------------------------------

# Parallel arrays, one entry per registry line. SEL holds 1 for selected.
NAMES=(); KINDS=(); PATHS=(); DESCS=(); REQS=(); KEEPS=(); SEL=()
while IFS='|' read -r name kind path desc req keep; do
  [ -n "$name" ] || continue
  NAMES+=("$name"); KINDS+=("$kind"); PATHS+=("$path")
  DESCS+=("$desc"); REQS+=("$req"); KEEPS+=("$keep"); SEL+=(0)
done <<< "$REGISTRY"
COUNT=${#NAMES[@]}

index_of() {  # prints the index of a name, or fails
  local i
  for ((i = 0; i < COUNT; i++)); do
    [ "${NAMES[$i]}" = "$1" ] && { echo "$i"; return 0; }
  done
  return 1
}

# Selecting an item also selects what it requires.
select_item() {
  local dep j
  SEL[$1]=1
  for dep in ${REQS[$1]}; do
    j="$(index_of "$dep")" || continue
    [ "${SEL[$j]}" -eq 1 ] || select_item "$j"
  done
}

# Deselecting an item also deselects anything that requires it.
deselect_item() {
  local j dep
  SEL[$1]=0
  for ((j = 0; j < COUNT; j++)); do
    [ "${SEL[$j]}" -eq 1 ] || continue
    for dep in ${REQS[$j]}; do
      [ "$dep" = "${NAMES[$1]}" ] && { deselect_item "$j"; break; }
    done
  done
}

# --- Interactive picker ------------------------------------------------------

B=$'\033[1m'; D=$'\033[2m'; G=$'\033[32m'; C=$'\033[36m'; R=$'\033[0m'
CL=$'\r\033[2K'   # return to column 0 and clear the line
DRAWN=0           # lines printed by the last render, for redrawing in place

render() {
  local i cols namew=0 max mark ptr name desc n=0 cur_req
  cols="$(tput cols 2>/dev/null || echo 80)"
  for ((i = 0; i < COUNT; i++)); do
    [ "${#NAMES[$i]}" -gt "$namew" ] && namew=${#NAMES[$i]}
  done
  max=$((cols - namew - 18))

  [ "$DRAWN" -gt 0 ] && printf '\033[%dA' "$DRAWN"
  printf '%s%s%sSelect skills and agents to install%s\n' "$CL" "$B" "$C" "$R"
  printf '%s%s↑/↓ move  space select  a all  n none  enter install  q quit%s\n' "$CL" "$D" "$R"
  printf '%s\n' "$CL"

  for ((i = 0; i < COUNT; i++)); do
    if [ "${SEL[$i]}" -eq 1 ]; then mark="${G}[✓]${R}"; n=$((n + 1)); else mark="${D}[ ]${R}"; fi
    printf -v name '%-*s' "$namew" "${NAMES[$i]}"
    desc="${DESCS[$i]}"
    [ "$max" -gt 0 ] && [ "${#desc}" -gt "$max" ] && desc="${desc:0:$((max - 1))}…"
    [ "$max" -gt 0 ] || desc=""
    if [ "$i" -eq "$POS" ]; then
      ptr="${C}❯${R}"; name="${B}${name}${R}"
    else
      ptr=" "
    fi
    printf '%s %s %s %s  %s%-5s  %s%s\n' "$CL" "$ptr" "$mark" "$name" "$D" "${KINDS[$i]}" "$desc" "$R"
  done

  cur_req="${REQS[$POS]}"
  printf '%s\n' "$CL"
  printf '%s %s%d selected%s%s\n' "$CL" "$B" "$n" "$R" \
    "${cur_req:+${D}  ·  ${NAMES[$POS]} installs with ${cur_req// /, }${R}}"
  DRAWN=$((COUNT + 5))
}

read_key() {  # sets KEY to: up, down, space, enter, quit, or the character
  local k rest=""
  IFS= read -rsn1 k < /dev/tty
  case "$k" in
    $'\033')
      IFS= read -rsn2 -t 1 rest < /dev/tty || true
      case "$rest" in
        '[A'|'OA') KEY=up ;;
        '[B'|'OB') KEY=down ;;
        '') KEY=quit ;;
        *) KEY="" ;;
      esac ;;
    ' ') KEY=space ;;
    '') KEY=enter ;;
    k) KEY=up ;;
    j) KEY=down ;;
    q|Q) KEY=quit ;;
    *) KEY="$k" ;;
  esac
}

picker() {
  local i
  POS=0
  printf '\033[?25l'   # hide cursor; restored in cleanup
  while true; do
    render
    read_key
    case "$KEY" in
      up)    POS=$(( (POS - 1 + COUNT) % COUNT )) ;;
      down)  POS=$(( (POS + 1) % COUNT )) ;;
      space) if [ "${SEL[$POS]}" -eq 1 ]; then deselect_item "$POS"; else select_item "$POS"; fi ;;
      a)     for ((i = 0; i < COUNT; i++)); do SEL[$i]=1; done ;;
      n)     for ((i = 0; i < COUNT; i++)); do SEL[$i]=0; done ;;
      enter) break ;;
      quit)  printf '\033[?25h\nNothing installed.\n'; exit 0 ;;
    esac
  done
  printf '\033[?25h\n'
}

# --- Installation ------------------------------------------------------------

# Install a skill directory, carrying over the "keep" paths from the old copy.
install_skill() {
  local name="$1" src="$2" keep="$3" k
  local dest="${CLAUDE_DIR}/skills/${name}"
  local stage="${TMP_DIR}/stage-${name}"

  cp -R "$src" "$stage"
  # evals/, tests/ and __pycache__/ are for developing a skill, not using it.
  rm -rf "${stage:?}/evals" "${stage:?}/tests"
  find "$stage" -type d -name __pycache__ -prune -exec rm -rf {} +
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

cleanup() {
  printf '\033[?25h'
  [ -n "${TMP_DIR:-}" ] && rm -rf "$TMP_DIR"
}

# Wrapped in a function so a truncated download cannot run a partial script.
main() {
  local cmd arg i
  for cmd in curl tar; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "Error: '$cmd' is required." >&2; exit 1; }
  done
  trap cleanup EXIT
  trap 'exit 130' INT TERM

  if [ "$#" -gt 0 ]; then
    for arg in "$@"; do
      if [ "$arg" = "all" ]; then
        for ((i = 0; i < COUNT; i++)); do SEL[$i]=1; done
      else
        i="$(index_of "$arg")" || { echo "Error: unknown item '$arg'." >&2; exit 1; }
        select_item "$i"
      fi
    done
  else
    # stdin is the script under curl | bash, so the menu uses the terminal.
    { [ -r /dev/tty ] && [ -t 1 ]; } \
      || { echo "Error: no terminal. Pass item names as arguments." >&2; exit 1; }
    picker
  fi

  local selected=()
  for ((i = 0; i < COUNT; i++)); do
    [ "${SEL[$i]}" -eq 1 ] && selected+=("$i")
  done
  [ "${#selected[@]}" -gt 0 ] || { echo "Nothing selected."; exit 0; }

  printf 'Installing:'
  for i in "${selected[@]}"; do printf ' %s' "${NAMES[$i]}"; done
  printf '\n'

  TMP_DIR="$(mktemp -d)"
  echo "Downloading ${REPO}@${BRANCH}..."
  curl -fsSL "https://codeload.github.com/${REPO}/tar.gz/refs/heads/${BRANCH}" \
    | tar -xz -C "$TMP_DIR" --strip-components=1

  mkdir -p "${CLAUDE_DIR}/skills" "${CLAUDE_DIR}/agents"

  local src
  for i in "${selected[@]}"; do
    src="${TMP_DIR}/${PATHS[$i]}"
    [ -e "$src" ] || { echo "Error: ${PATHS[$i]} not found in download." >&2; exit 1; }
    case "${KINDS[$i]}" in
      skill) install_skill "${NAMES[$i]}" "$src" "${KEEPS[$i]}" ;;
      agent) install_agent "${NAMES[$i]}" "$src" ;;
      *) echo "Error: unknown kind '${KINDS[$i]}' for ${NAMES[$i]}." >&2; exit 1 ;;
    esac
    post_install "${NAMES[$i]}"
  done

  echo "Done. Restart Claude Code to load the new items."
}

main "$@"
