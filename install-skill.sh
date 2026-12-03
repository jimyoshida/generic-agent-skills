#!/usr/bin/env bash
#
# Installs this repository's skills into user-level AI coding assistant scopes.
#
# Copies every skill directory found under <repo>/.claude/skills into the
# user-level skills directories for Claude Code, GitHub Copilot, Codex CLI,
# and/or Google Antigravity.
# Each skill is a folder that contains a SKILL.md file.
#
# Target locations:
#   - Claude Code:    ~/.claude/skills
#   - GitHub Copilot: ~/.copilot/skills and ~/.agents/skills
#   - Codex CLI:      ~/.agents/skills
#   - Antigravity:    ~/.gemini/config/skills (App, IDE, and CLI)
# A destination shared by several targets is copied to only once.
#
# Usage:
#   ./install-skill.sh [-t|--target ClaudeCode|GitHubCopilot|Codex|Antigravity|All] [-s|--skip-existing] [-n|--dry-run] [-h|--help]
#
# Examples:
#   ./install-skill.sh
#   ./install-skill.sh --target ClaudeCode --skip-existing
#   ./install-skill.sh --target GitHubCopilot
#   ./install-skill.sh --target ClaudeCode,Codex

set -euo pipefail

TARGET='All'
SKIP_EXISTING=0
DRY_RUN=0

usage() {
    cat <<'EOF'
Usage: install-skill.sh [-t|--target ClaudeCode|GitHubCopilot|Codex|Antigravity|All] [-s|--skip-existing] [-n|--dry-run] [-h|--help]

Options:
  -t, --target <name>   Which AI coding assistant(s) to install skills for.
                         Valid values: ClaudeCode, GitHubCopilot, Codex, Antigravity,
                         All (default).
                         Comma-separate to pick several, e.g. ClaudeCode,Codex.
  -s, --skip-existing    Skip skills that already exist in the destination
                         (default: overwrite them).
  -f, --force            Deprecated no-op; overwriting is now the default.
  -n, --dry-run          Show what would be copied without making any changes.
  -h, --help             Show this help message.
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        -t|--target)
            TARGET="${2:-}"
            shift 2
            ;;
        -s|--skip-existing)
            SKIP_EXISTING=1
            shift
            ;;
        -f|--force)
            # Deprecated no-op: overwriting is now the default.
            shift
            ;;
        -n|--dry-run|--WhatIf)
            DRY_RUN=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Unknown argument: $1" >&2
            usage >&2
            exit 1
            ;;
    esac
done

want_claude=0; want_copilot=0; want_codex=0; want_antigravity=0
IFS=',' read -r -a target_list <<< "$TARGET"
for t in "${target_list[@]}"; do
    case "$t" in
        ClaudeCode)    want_claude=1 ;;
        GitHubCopilot) want_copilot=1 ;;
        Codex)         want_codex=1 ;;
        Antigravity)   want_antigravity=1 ;;
        All)           want_claude=1; want_copilot=1; want_codex=1; want_antigravity=1 ;;
        *)
            echo "Invalid -t/--target value: $t (expected ClaudeCode, GitHubCopilot, Codex, Antigravity, or All)" >&2
            exit 1
            ;;
    esac
done

# Colors (disabled if not a terminal)
if [[ -t 1 ]]; then
    C_MAGENTA=$'\033[35m'
    C_CYAN=$'\033[36m'
    C_YELLOW=$'\033[33m'
    C_GREEN=$'\033[32m'
    C_RESET=$'\033[0m'
else
    C_MAGENTA=''; C_CYAN=''; C_YELLOW=''; C_GREEN=''; C_RESET=''
fi

# Source: .claude/skills relative to this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_DIR="$SCRIPT_DIR/.claude/skills"

if [[ ! -d "$SOURCE_DIR" ]]; then
    echo "Source skills directory not found: $SOURCE_DIR" >&2
    exit 1
fi

# Destination directories based on target.
# add_dest merges targets that share a path (~/.agents/skills) so it is copied once.
dest_names=()
dest_paths=()
add_dest() {
    local name="$1" path="$2" i
    for i in "${!dest_paths[@]}"; do
        if [[ "${dest_paths[$i]}" == "$path" ]]; then
            dest_names[$i]="${dest_names[$i]} + $name"
            return
        fi
    done
    dest_names+=("$name")
    dest_paths+=("$path")
}
if [[ $want_claude -eq 1 ]]; then
    add_dest 'Claude Code' "$HOME/.claude/skills"
fi
if [[ $want_copilot -eq 1 ]]; then
    add_dest 'GitHub Copilot (primary)' "$HOME/.copilot/skills"
    add_dest 'GitHub Copilot (shared)' "$HOME/.agents/skills"
fi
if [[ $want_codex -eq 1 ]]; then
    add_dest 'Codex CLI' "$HOME/.agents/skills"
fi
if [[ $want_antigravity -eq 1 ]]; then
    # Global scope shared by the Antigravity App, IDE, and CLI.
    add_dest 'Antigravity' "$HOME/.gemini/config/skills"
fi

# A skill is any immediate subdirectory of the source that contains a SKILL.md.
skills=()
for dir in "$SOURCE_DIR"/*/; do
    [[ -d "$dir" ]] || continue
    if [[ -f "${dir}SKILL.md" ]]; then
        skills+=("$(basename "$dir")")
    fi
done

if [[ ${#skills[@]} -eq 0 ]]; then
    echo "Warning: No skills (directories containing SKILL.md) found in $SOURCE_DIR" >&2
    exit 0
fi

total_installed=0
total_skipped=0

for i in "${!dest_paths[@]}"; do
    dest_dir="${dest_paths[$i]}"
    dest_name="${dest_names[$i]}"

    if [[ ! -d "$dest_dir" ]]; then
        if [[ "$DRY_RUN" -eq 1 ]]; then
            echo "What if: Performing the operation \"Create directory\" on target \"$dest_dir\"."
        else
            mkdir -p "$dest_dir"
        fi
    fi

    echo ""
    echo "${C_MAGENTA}Target: $dest_name${C_RESET}"
    echo "${C_CYAN}Installing ${#skills[@]} skill(s) to $dest_dir${C_RESET}"

    installed=0
    skipped=0

    for skill in "${skills[@]}"; do
        src_path="$SOURCE_DIR/$skill"
        target_path="$dest_dir/$skill"

        if [[ -e "$target_path" && "$SKIP_EXISTING" -eq 1 ]]; then
            echo "${C_YELLOW}  [skip] $skill (already exists; omit --skip-existing to overwrite)${C_RESET}"
            skipped=$((skipped + 1))
            continue
        fi

        if [[ "$DRY_RUN" -eq 1 ]]; then
            echo "What if: Performing the operation \"Copy skill '$skill' to $dest_name\" on target \"$target_path\"."
            installed=$((installed + 1))
            continue
        fi

        if [[ -e "$target_path" ]]; then
            rm -rf "$target_path"
        fi
        cp -R "$src_path" "$target_path"
        echo "${C_GREEN}  [ok]   $skill${C_RESET}"
        installed=$((installed + 1))
    done

    total_installed=$((total_installed + installed))
    total_skipped=$((total_skipped + skipped))
done

echo ""
echo "${C_CYAN}Done. Total installed: $total_installed, Total skipped: $total_skipped${C_RESET}"
