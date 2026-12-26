# generic-agent-skills

A collection of reusable skills for AI coding assistants (Claude Code, Codex CLI, Google Antigravity).

Skills are modular capabilities that extend AI coding assistants with specialized knowledge and workflows. This repository provides a curated set of skills that can be installed into your user-level configuration.

## Installation

### Claude Code (plugins)

Each category in [TOC.md](TOC.md) is published as a plugin from this repository's marketplace
([.claude-plugin/marketplace.json](.claude-plugin/marketplace.json)). Install only the
categories you want:

```text
/plugin install english --marketplace jimyoshida/generic-agent-skills
/plugin install finance --marketplace jimyoshida/generic-agent-skills
/plugin install job --marketplace jimyoshida/generic-agent-skills
/plugin install research --marketplace jimyoshida/generic-agent-skills
/plugin install tech --marketplace jimyoshida/generic-agent-skills
```

If you installed these skills into `~/.claude/skills` with an older version of the installer,
delete those copies, or Claude Code loads each skill twice.

### Codex CLI and Google Antigravity (installer)

Use the [Install-Skill.ps1](Install-Skill.ps1) script to copy skills from this repository into Codex CLI's or Antigravity's configuration:

```powershell
# Install to Codex CLI and Antigravity (default)
./Install-Skill.ps1

# Install to Codex CLI only
./Install-Skill.ps1 -Target Codex

# Install to Google Antigravity only
./Install-Skill.ps1 -Target Antigravity

# Keep already-installed skills instead of overwriting them (default overwrites)
./Install-Skill.ps1 -SkipExisting

# Preview what would be installed
./Install-Skill.ps1 -WhatIf
```

On macOS/Linux without PowerShell, [install-skill.sh](install-skill.sh) offers the same options (`--target Codex,Antigravity`, `--skip-existing`, `--dry-run`).

#### Requirements

One of:

- PowerShell 7.0 or later, for [Install-Skill.ps1](Install-Skill.ps1) (Windows, macOS, or Linux)
- bash, for [install-skill.sh](install-skill.sh) (macOS, Linux, or Git Bash/WSL on Windows)

#### Installation Locations

The script installs skills to the following user-level directories:

- **Codex CLI**: `~/.agents/skills`
- **Google Antigravity**: `~/.gemini/config/skills` (shared by the Antigravity App, IDE, and CLI)

GitHub Copilot is not supported for now.

## Available Skills

Skills are grouped by category under [plugins/](plugins/), one plugin per category. See [TOC.md](TOC.md) for the list. Each skill is a directory containing a `SKILL.md` file with the skill definition.

## Skill Structure

Each plugin and skill follows this structure (plugin names, descriptions and versions are in [.claude-plugin/marketplace.json](.claude-plugin/marketplace.json)):

```text
plugins/
└── plugin-name/
    └── skills/
        └── skill-name/
            ├── SKILL.md      # Skill definition and instructions
            └── [other files] # Optional: scripts, examples, templates, etc.
```

## Development

To add a new skill to this repository:

1. Create a directory under `plugins/<plugin>/skills/` with your skill name
2. Add a `SKILL.md` file with skill metadata and instructions
3. List it under its category in [TOC.md](TOC.md)
4. Test the skill locally before committing
5. Reinstall the plugin (Claude Code) or re-run `./Install-Skill.ps1` (Codex CLI, Antigravity)

## License

See individual skill directories for licensing information.
