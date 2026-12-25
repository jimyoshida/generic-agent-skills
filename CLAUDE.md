# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A **source/distribution** repository for reusable AI-assistant skills. The skills
authored here are meant to be *installed* into user-level scopes — they do **not**
run from this repo.

- Skill sources live under `.claude/skills/<name>/`. Note that Claude Code also
  loads these as project skills when a session is opened in this repo.

## Install pipeline

`Install-Skill.ps1` (PowerShell 7+) copies every skill directory from
`.claude/skills/` into user-level scopes. A "skill" is any immediate subdirectory
of `.claude/skills/` that contains a `SKILL.md`. Targets:

- Claude Code → `~/.claude/skills`
- GitHub Copilot → `~/.copilot/skills` **and** `~/.agents/skills`
- Codex CLI → `~/.agents/skills` (same dir as Copilot's shared target; the
  installers de-duplicate it so it is copied once)
- Google Antigravity → `~/.gemini/config/skills` (global scope shared by the
  Antigravity App, IDE, and CLI)

`install-skill.sh` is the bash equivalent (`--target`, `--skip-existing`, `--dry-run`).

```powershell
./Install-Skill.ps1                       # install to all targets (default)
./Install-Skill.ps1 -Target ClaudeCode    # Claude Code only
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
plugin (`english`, `finance`, `job`, `research`, `tech`). The entries use `source: "./"`
with `strict: false` and list their skills as paths into `.claude/skills/`, so skills are
not moved or duplicated and the installers are unaffected. A new or removed skill must be
updated in `TOC.md` and in its plugin's `skills` list. Check with `claude plugin validate .`.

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
locations, so a hardcoded scope path breaks under Copilot/Codex/Antigravity targets.
Existing helper scripts are Python using only the standard library, or JavaScript run in
the browser page (`md-research`, `x-research`). `yt-research` also needs the external
`yt-dlp` command.

Commit history uses one commit per new skill, titled `Add <name> skill`.

## Testing a skill

There is no build/lint/test framework. To test, install the skill (re-run the installer) and
invoke it in an assistant session, or run its helper script directly, e.g.:

```bash
python .claude/skills/wikitext-fetcher/scripts/get_wikitext.py "<url>"
```
