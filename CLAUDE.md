# Claude Code

The instructions for every agent live in AGENTS.md, imported here so there is one source:

@AGENTS.md

Claude Code specifics:

- Skills and rules load from `.claude/skills` and `.claude/rules`, which are symlinks to `.agents/`.
  Edit them under `.agents/`.
- Hooks are wired in `.claude/settings.json` and run the scripts in `.agents/hooks/`.
- The Linear MCP server is declared in `.mcp.json`.
