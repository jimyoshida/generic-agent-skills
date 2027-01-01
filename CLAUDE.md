# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A **source/distribution** repository for reusable AI-assistant skills. The skills
authored here are meant to be *installed* into user-level scopes — they do **not**
run from this repo.

- Skill sources live under `plugins/<plugin>/skills/<name>/`, one plugin per category.
  They are not project skills: to use one in Claude Code or Google Antigravity,
  install its plugin.

## Plugins (Claude Code & Google Antigravity)

Each category (`english`, `finance`, `job`, `research`, `tech`) is a plugin folder under `plugins/<plugin>/`:

- **Google Antigravity**: each folder contains a root `plugin.json` manifest (using the `https://antigravity.google/schemas/v1/plugin.json` schema) so `plugins/<plugin>/` can be installed with `agy plugin install ./plugins/<plugin>` or discovered via `plugins.json`. Validate with `agy plugin validate --strict plugins/<plugin>`.
- **Claude Code**: `.claude-plugin/marketplace.json` publishes the same `plugins/<plugin>/` folders as a Claude Code marketplace. The plugin folders have no `.claude-plugin/plugin.json`, so `marketplace.json` holds Claude Code's metadata. Validate with `claude plugin validate .`.

Skills are discovered automatically from each folder's `skills/`, so nothing lists them
(keep skill names unique across plugins).
A new or removed skill goes in (or is removed from) its plugin's `skills/` folder. A new
category needs a plugin folder with `plugin.json` and a matching entry in
`.claude-plugin/marketplace.json` (keep `name`, `description`, and `version` in sync).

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
locations, so a hardcoded scope path breaks in plugin caches across Claude Code and Antigravity.
Existing helper scripts are Python using only the standard library, or JavaScript run in
the browser page (`md-research`, `x-research`). `yt-research` also needs the external
`yt-dlp` command.

Commit history uses one commit per new skill, titled `Add <name> skill`.

## Testing a skill

There is no build/lint/test framework. To test, install or reinstall the plugin and
invoke it in an assistant session, or run its helper script directly, e.g.:

```bash
python plugins/tech/skills/wikitext-fetcher/scripts/get_wikitext.py "<url>"
```
