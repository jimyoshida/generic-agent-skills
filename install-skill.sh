#!/usr/bin/env bash
#
# Installs this repository's skills into user-level AI coding assistant scopes.
#
# Copies every skill directory found under <repo>/plugins/*/skills into the
# user-level skills directories for Codex CLI and/or Google Antigravity.
# Each skill is a folder that contains a SKILL.md file.
#
# Target locations:
#   - Codex CLI:      ~/.agents/skills
#   - Antigravity:    ~/.gemini/config/skills (App, IDE, and CLI)
#
# Claude Code is not a target: install the skills there as plugins from this
# repository's marketplace (.claude-plugin/marketplace.json) instead.
#
# Usage:
#   ./install-skill.sh [-t|--target Codex|Antigravity|All] [-s|--skip-existing] [-n|--dry-run] [-h|--help]
#
# Examples:
#   ./install-skill.sh
#   ./install-skill.sh --target Codex --skip-existing
#   ./install-skill.sh --target Codex,Antigravity

set -euo pipefail

TARGET='All'
SKIP_EXISTING=0
DRY_RUN=0

usage() {
    cat <<'EOF'
Usage: install-skill.sh [-t|--target Codex|Antigravity|All] [-s|--skip-existing] [-n|--dry-run] [-h|--help]

Options:
  -t, --target <name>   Which AI coding assistant(s) to install skills for.
                         Valid values: Codex, Antigravity, All (default).
                         Comma-separate to pick several, e.g. Codex,Antigravity.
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

want_codex=0; want_antigravity=0
IFS=',' read -r -a target_list <<< "$TARGET"
for t in "${target_list[@]}"; do
    case "$t" in
        Codex)         want_codex=1 ;;
        Antigravity)   want_antigravity=1 ;;
        All)           want_codex=1; want_antigravity=1 ;;
        *)
            echo "Invalid -t/--target value: $t (expected Codex, Antigravity, or All)" >&2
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

# Source: plugins/<plugin>/skills/<skill> relative to this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_DIR="$SCRIPT_DIR/plugins"

if [[ ! -d "$SOURCE_DIR" ]]; then
    echo "Source skills directory not found: $SOURCE_DIR" >&2
    exit 1
fi

# Destination directories based on target.
dest_names=()
dest_paths=()
add_dest() {
    dest_names+=("$1")
    dest_paths+=("$2")
}
if [[ $want_codex -eq 1 ]]; then
    add_dest 'Codex CLI' "$HOME/.agents/skills"
fi
if [[ $want_antigravity -eq 1 ]]; then
    # Global scope shared by the Antigravity App, IDE, and CLI.
    add_dest 'Antigravity' "$HOME/.gemini/config/skills"
fi

# A skill is any directory plugins/<plugin>/skills/<skill> that contains a SKILL.md.
skills=()
skill_paths=()
for dir in "$SOURCE_DIR"/*/skills/*/; do
    [[ -d "$dir" ]] || continue
    if [[ -f "${dir}SKILL.md" ]]; then
        name="$(basename "$dir")"
        for existing in "${skills[@]+"${skills[@]}"}"; do
            if [[ "$existing" == "$name" ]]; then
                echo "Skill names must be unique across plugins: $name" >&2
                exit 1
            fi
        done
        skills+=("$name")
        skill_paths+=("${dir%/}")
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

    for j in "${!skills[@]}"; do
        skill="${skills[$j]}"
        src_path="${skill_paths[$j]}"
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
