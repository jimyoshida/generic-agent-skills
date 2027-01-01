# generic-agent-skills

A collection of reusable skills for AI coding assistants (Claude Code, Google Antigravity).

Skills are modular capabilities that extend AI coding assistants with specialized knowledge and workflows. This repository provides a curated set of skills that can be installed into your user-level configuration.

## Installation

### Claude Code (plugins)

Each category under [plugins/](plugins/) is published as a plugin from this repository's marketplace
([.claude-plugin/marketplace.json](.claude-plugin/marketplace.json)). Install only the
categories you want:

```text
/plugin install english --marketplace jimyoshida/generic-agent-skills
/plugin install finance --marketplace jimyoshida/generic-agent-skills
/plugin install job --marketplace jimyoshida/generic-agent-skills
/plugin install research --marketplace jimyoshida/generic-agent-skills
/plugin install tech --marketplace jimyoshida/generic-agent-skills
```

If you previously installed these skills into `~/.claude/skills`,
delete those copies, or Claude Code loads each skill twice.

### Google Antigravity (plugins)

Each category folder under [plugins/](plugins/) is an Antigravity plugin with a `plugin.json` manifest. Clone this repository and install only the categories you want:

```powershell
agy plugin install ./plugins/english
agy plugin install ./plugins/finance
agy plugin install ./plugins/job
agy plugin install ./plugins/research
agy plugin install ./plugins/tech
```

Alternatively, register the `plugins/` directory directly in `~/.gemini/config/plugins.json` (with optional `include_only` / `exclude` filters) so Antigravity loads plugins straight from your local clone:

```json
{
  "entries": [
    { "path": "/path/to/generic-agent-skills/plugins" }
  ]
}
```

If you previously copied these skills into `~/.gemini/config/skills`,
delete those copies so Antigravity does not load each skill twice.

## Available Skills

Skills are grouped by category under [plugins/](plugins/), one plugin per category. Each skill is a directory containing a `SKILL.md` file with the skill definition.

## Skill Structure

Each plugin and skill follows this structure (Antigravity plugin metadata lives in each plugin's `plugin.json`, and Claude Code marketplace metadata lives in [.claude-plugin/marketplace.json](.claude-plugin/marketplace.json)):

```text
plugins/
└── plugin-name/
    ├── plugin.json           # Antigravity plugin manifest
    └── skills/
        └── skill-name/
            ├── SKILL.md      # Skill definition and instructions
            └── [other files] # Optional: scripts, examples, templates, etc.
```

## Development

To add a new skill to this repository:

1. Create a directory under `plugins/<plugin>/skills/` with your skill name
2. Add a `SKILL.md` file with skill metadata and instructions
3. Validate with `agy plugin validate --strict ./plugins/<plugin>` and `claude plugin validate .`
4. Test the skill locally before committing
5. Reinstall the plugin in Claude Code / Antigravity

## License

See individual skill directories for licensing information.
