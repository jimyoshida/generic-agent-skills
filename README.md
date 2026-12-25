# generic-agent-skills

A collection of reusable skills for AI coding assistants (Claude Code, GitHub Copilot, Codex CLI, Google Antigravity).

Skills are modular capabilities that extend AI coding assistants with specialized knowledge and workflows. This repository provides a curated set of skills that can be installed into your user-level configuration.

## Installation

Use the [Install-Skill.ps1](Install-Skill.ps1) script to copy skills from this repository into your AI coding assistant's configuration:

```powershell
# Install to Claude Code, GitHub Copilot, Codex CLI, and Antigravity (default)
./Install-Skill.ps1

# Install to Claude Code only
./Install-Skill.ps1 -Target ClaudeCode

# Install to GitHub Copilot only
./Install-Skill.ps1 -Target GitHubCopilot

# Install to Codex CLI only
./Install-Skill.ps1 -Target Codex

# Install to Google Antigravity only
./Install-Skill.ps1 -Target Antigravity

# Install to several targets
./Install-Skill.ps1 -Target ClaudeCode, Codex

# Keep already-installed skills instead of overwriting them (default overwrites)
./Install-Skill.ps1 -SkipExisting

# Preview what would be installed
./Install-Skill.ps1 -WhatIf
```

### Requirements

One of:

- PowerShell 7.0 or later, for [Install-Skill.ps1](Install-Skill.ps1) (Windows, macOS, or Linux)
- bash, for [install-skill.sh](install-skill.sh) (macOS, Linux, or Git Bash/WSL on Windows)

### Installation Locations

The script installs skills to the following user-level directories:

- **Claude Code**: `~/.claude/skills`
- **GitHub Copilot**: `~/.copilot/skills` and `~/.agents/skills`
- **Codex CLI**: `~/.agents/skills` (shared with GitHub Copilot; copied once)
- **Google Antigravity**: `~/.gemini/config/skills` (shared by the Antigravity App, IDE, and CLI)

On macOS/Linux without PowerShell, [install-skill.sh](install-skill.sh) offers the same options (`--target ClaudeCode,Codex`, `--skip-existing`, `--dry-run`).

### Claude Code plugins

For Claude Code, each category in [TOC.md](TOC.md) is also published as a plugin from this
repository's marketplace ([.claude-plugin/marketplace.json](.claude-plugin/marketplace.json)).
Install only the categories you want:

```text
/plugin install english --marketplace jimyoshida/generic-agent-skills
/plugin install finance --marketplace jimyoshida/generic-agent-skills
/plugin install job --marketplace jimyoshida/generic-agent-skills
/plugin install research --marketplace jimyoshida/generic-agent-skills
/plugin install tech --marketplace jimyoshida/generic-agent-skills
```

Use either the plugins or `Install-Skill.ps1 -Target ClaudeCode`, not both, or Claude Code
loads each skill twice.

## Available Skills

Skills are located in [.claude/skills/](.claude/skills/). Each skill is a directory containing a `SKILL.md` file with the skill definition.

## Skill Structure

Each skill follows this structure:

```text
.claude/skills/
└── skill-name/
    ├── SKILL.md          # Skill definition and instructions
    └── [other files]     # Optional: examples, templates, etc.
```

## Development

To add a new skill to this repository:

1. Create a directory under `.claude/skills/` with your skill name
2. Add a `SKILL.md` file with skill metadata and instructions
3. List it under its category in [TOC.md](TOC.md) and in that plugin's `skills` in
   [.claude-plugin/marketplace.json](.claude-plugin/marketplace.json)
4. Test the skill locally before committing
5. Use `./Install-Skill.ps1` to install it to your user configuration

## License

See individual skill directories for licensing information.
