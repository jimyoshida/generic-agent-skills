# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A **source/distribution** repository for reusable AI-assistant skills. The skills
authored here are meant to be *installed* into user-level scopes — they do **not**
run from this repo.

- Skill sources live under `plugins/<plugin>/skills/<name>/`, one plugin per category in
  `TOC.md`. They are not project skills: to use one in Claude Code, install its plugin.

## Install pipeline

Claude Code installs the skills as plugins (see below). `Install-Skill.ps1` (PowerShell 7+)
copies every skill directory from `plugins/*/skills/` into the user-level scopes of the other
assistants, flattened into one folder. A "skill" is any directory
`plugins/<plugin>/skills/<name>/` that contains a `SKILL.md`; skill names must be unique
across plugins. Targets:

- Codex CLI → `~/.agents/skills`
- Google Antigravity → `~/.gemini/config/skills` (global scope shared by the
  Antigravity App, IDE, and CLI)

Claude Code and GitHub Copilot are not installer targets. GitHub Copilot is unsupported for now.

`install-skill.sh` is the bash equivalent (`--target`, `--skip-existing`, `--dry-run`).

```powershell
./Install-Skill.ps1                       # install to all targets (default)
./Install-Skill.ps1 -Target Codex         # Codex CLI only
./Install-Skill.ps1 -Target Antigravity   # Google Antigravity only
./Install-Skill.ps1 -SkipExisting         # keep existing (default is overwrite)
./Install-Skill.ps1 -WhatIf               # dry run, no changes
```

By default existing skills are **overwritten**, so re-running syncs edits to
already-installed copies — use `-SkipExisting` (`--skip-existing`) to keep them.
`-Force`/`--force` is still accepted as a no-op for backward compatibility.

The two installers are kept at feature parity, and the target list is repeated in
several places: each script's header comment, its target-selection logic, and
`README.md`'s "Installation Locations". A change to targets or options touches all of them.

## Claude Code plugins

`.claude-plugin/marketplace.json` publishes each category in `TOC.md` as a Claude Code
plugin (`english`, `finance`, `job`, `research`, `tech`). Each entry holds the plugin's
name, description and version, and its `source` is its `plugins/<plugin>/` folder. The
plugin folders have no `plugin.json`, so `marketplace.json` is the only place for that
metadata; skills are found from each folder's `skills/`, so nothing lists them.
A new or removed skill goes in its plugin's `skills/` folder and in `TOC.md`. A new
category needs a plugin folder and a marketplace entry. Check with
`claude plugin validate .`.

## Authoring a skill

Each skill is a directory with a `SKILL.md` whose YAML frontmatter drives
discovery. Convention observed across existing skills:

- `name` (required, kebab-case) and `description` (required) — the `description`
  is trigger-heavy: it lists the exact user phrases/keywords that should activate
  the skill, since that string is what the assistant matches on.
- Many skills produce Japanese output; their descriptions mix Japanese and English
  trigger phrases (and often an input marker such as `【テーマ】` the user can pass).
- Optional: `version`, `allowed-tools` (tools Claude Code may use without asking while the
  skill is active; it does not block others), `argument-hint` (e.g. `<theme>`, for skills
  that take an argument), `disable-model-invocation: true` (Claude Code runs the skill only
  when the user types its command; used by the stock and research skills).

Bundled helper scripts go in the skill's own `scripts/` directory. Reference them
**relative to the skill directory** (e.g. `<this-skill-dir>/scripts/foo.py`), not
via a hardcoded `~/.claude/...` path — the same source installs to several different
locations, so a hardcoded scope path breaks in the plugin cache and under the Codex/Antigravity targets.
Existing helper scripts are Python using only the standard library, or JavaScript run in
the browser page (`md-research`, `x-research`). `yt-research` also needs the external
`yt-dlp` command.

Commit history uses one commit per new skill, titled `Add <name> skill`.

## Testing a skill

There is no build/lint/test framework. To test, install the skill (reinstall its plugin, or re-run the installer) and
invoke it in an assistant session, or run its helper script directly, e.g.:

```bash
python plugins/tech/skills/wikitext-fetcher/scripts/get_wikitext.py "<url>"
```
