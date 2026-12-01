# Plugin Directory Validation Report

<!-- Verbatim transcript of the directory validator output: keep its long
     lines and bold labels. -->
<!-- markdownlint-disable MD013 MD036 -->

## Validation

`release/current @ 455d611` · 7 checks · [Re-validate]

**5 blocking · 2 will be refused · 2 warnings**

---

### ⛔ Can't confirm which Python code runs

**Location:** `.claude-plugin/plugin.json` · `mcpServers.delinea`

**Another finding in this report refuses code of this kind. Act on that one, then validate again.**

Mcp server delinea runs `uvx delinea-mcp==<version>`, which names the package `delinea-mcp==<version>` by a PyPI version alone. A version does not fix what installs: the project's owner can add files to that release on PyPI at any time, and uv, pipx and pip then install the best-matching file, so the code that runs can change after review with no change to the plugin. The directory refuses it. The accepted forms are listed with this finding.

- `.claude-plugin/plugin.json` · `mcpServers.delinea` · View on GitHub ↗
- Docs ↗ · `UNPINNED_UVX`

---

### ⛔ userConfig option's allowed values can't all be checked

**Location:** `.claude-plugin/plugin.json` · `userConfig.tool_preset.options`

**Remove options from this key (it keeps working as free text), or remove the `${user_config....}` references to it.**

userConfig option "tool_preset" lists allowed values (options) and is referenced as `${user_config.tool_preset}` in `.claude-plugin/plugin.json` (`mcpServers.delinea.env.DELINEA_TOOL_PRESET`). The directory cannot yet check each listed value at the place it is substituted, so an option with options may not be referenced this way for now.

- `.claude-plugin/plugin.json` · `userConfig.tool_preset.options` · View on GitHub ↗
- Docs ↗ · `USERCONFIG_OPTIONS_UNSCREENED`

---

### ⛔ Hooks of type command accepted only from Verified organizations

**Location:** `hooks/hooks.json`

**The directory accepts command hooks only from Verified organizations, and your organization isn't one. Remove every hook of type command, then validate again. Changing the type won't help: this rule covers hooks of every type. A skill or slash command can hold instructions for Claude.**

This plugin declares a hook of type command, which runs a command on the user's computer without asking. A plugin can act on the user's computer, so the directory limits what it accepts from anyone but a Verified organization. Anthropic chooses who is a Verified organization. The Help & appeals page says whether you can ask to become one.

- `hooks/hooks.json` · View on GitHub ↗
- `LOCAL_CODE_HOOK_COMMAND`

---

### ⛔ Local MCP servers accepted only from Verified organizations

**Location:** `.claude-plugin/plugin.json` · `mcpServers.delinea`

**The directory accepts MCP servers that run on the user's computer only from Verified organizations, and your organization isn't one. Remove every MCP server that runs on the user's computer, then validate again. MCP servers that Claude Code connects to at a public URL can stay.**

This plugin declares an MCP server that starts as a command on the user's computer. A plugin can act on the user's computer, so the directory limits what it accepts from anyone but a Verified organization. Anthropic chooses who is a Verified organization. The Help & appeals page says whether you can ask to become one.

- `.claude-plugin/plugin.json` · `mcpServers.delinea` · View on GitHub ↗
- `LOCAL_CODE_MCP_SERVER`

---

### ⛔ Files outside the allowed list accepted only from Verified organizations

**Location:** `hooks/check-deps.sh`

**The directory accepts scripts, programs, and other restricted files only from Verified organizations, and your organization isn't one. Remove each file that, whatever its name, isn't Markdown, text, JSON, YAML, or a PNG, JPEG, GIF, WebP, or ICO image, each that starts with `#!`, each package manager's configuration file or list of packages, such as `pnpm-workspace.yaml`, `requirements.txt`, or `package-lock.json` (rename a file that only shares such a name), each `.txt` file in a `requirements` folder (save prose as `.md`), each build file such as `CMakeLists.txt`, `Taskfile.yml`, `compose.yaml`, or `.vscode/tasks.json`, each file that an install leaves out or replaces, such as `.claude-directory-proof.json`, each `CLAUDE.md`, `CLAUDE.local.md`, and `AGENTS.md` in upper or lower case (rename a command or page that has such a name), each `node_modules`, `.claude/skills`, `.claude/commands`, `.claude/agents`, and `.claude/rules` folder, each `.claude-plugin` folder but the plugin's own, each JSON or YAML file in `egress/`, and each file in `.claude-plugin` that isn't `plugin.json`, an image, or a `marketplace.json` with known fields only that lists other repositories' plugins or this one, its commands in `commands/` and its agents in `agents/` as Markdown files, and its skills by folder, rename or remove each `hooks.json`, `.lsp.json`, and `monitors.json` that Claude Code doesn't read, list in `plugin.json`, rename, or remove each such `.mcp.json`, list or remove each such file in `output-styles/`, rename each file whose path holds a character or a name that not every computer keeps, take out each line that a warning says a community plugin must take out, export again without metadata or remove each image that looks like it holds a zip archive, and save each text file as UTF-8 with no NUL bytes, then validate again. A license, a readme, `.gitignore`, and the plugin's icon can stay if they're UTF-8 text or an allowed image that doesn't look like it holds a zip archive, don't start with `#!`, and have no line that a warning says to take out. In documentation, link to the package manager's own instructions instead. Warnings name up to ten such files, but none in a marketplace's own folder: check the text files there for a line that can change where packages come from. An SVG can stay if it's at most 256 KiB and only draws: shapes, text, gradients, and filters, with no script, `<style>` element, animation, link, embedded image, document type, or data your drawing program adds. Export it as plain SVG, or use a PNG. To ship a skill or instructions for Claude, put them in `skills/`. If your repository needs other files, or holds other plugins, put the plugin in a subfolder and submit that folder.**

This plugin ships a file the directory doesn't accept: its type isn't Markdown, text, JSON, YAML, or a PNG, JPEG, GIF, WebP, or ICO image, it has the name of a package manager's configuration or list of packages, such as `pnpm-workspace.yaml`, `requirements.txt`, or `package-lock.json`, it's a `.txt` file in a `requirements` folder, it's a build file such as `CMakeLists.txt`, `Taskfile.yml`, `compose.yaml`, or `.vscode/tasks.json`, it's one that an install leaves out or replaces, such as `.claude-directory-proof.json`, it's a `CLAUDE.md`, `CLAUDE.local.md`, or `AGENTS.md`, it's in a `node_modules`, `.claude/skills`, `.claude/commands`, `.claude/agents`, or `.claude/rules` folder, in a `.claude-plugin` folder that isn't the plugin's own, or a JSON or YAML file in `egress/`, it's a `hooks.json`, `.mcp.json`, `.lsp.json`, or `monitors.json` that isn't where Claude Code reads it, or a file in `output-styles/` that `plugin.json`'s list leaves out, it's in `.claude-plugin` and isn't `plugin.json`, an image, or a `marketplace.json` with known fields only that lists other repositories' plugins or this one, its commands in `commands/` and its agents in `agents/` as Markdown files, and its skills by folder, its path holds a character or a name that not every computer keeps, such as `:`, `\`, `aux`, or a folder spelled two ways (`Docs` and `docs`), it has a line that can change where a package manager gets packages, such as `npm config set registry`, which a warning says to take out, or its content isn't what its name says, because it starts with `#!` or like a compiled program, isn't UTF-8 text, holds a NUL byte, isn't one of those images, or is one that looks like it holds a zip archive. A plugin can act on the user's computer, so the directory limits what it accepts from anyone but a Verified organization. Anthropic chooses who is a Verified organization. The Help & appeals page says whether you can ask to become one.

- `hooks/check-deps.sh` · View on GitHub ↗
- `LOCAL_CODE_FILE_TYPE`

---

### 🛑 Runs a pinned npx or uvx package

**Status:** Will be refused · **Location:** `.claude-plugin/plugin.json` · `mcpServers.delinea`

**Another finding in this report refuses code of this kind. Act on that one, then validate again.**

Fix this and validate again, or submit it as it is and appeal the decision.

Mcp server delinea runs `uvx delinea-mcp==<version>`, which names the package `delinea-mcp==<version>` by a PyPI version alone. Files can be added to a PyPI release after review, so the directory also refuses this launch, in a separate finding on the same line. The package is also named here so that a person checks it in each version of the plugin.

- `.claude-plugin/plugin.json` · `mcpServers.delinea` · View on GitHub ↗
- Docs ↗ · `LAUNCHER_PACKAGE_REVIEW`

---

### 🛑 Scripts the validator couldn't follow

**Status:** Will be refused · **Location:** `hooks/check-deps.sh`

**Only Verified organizations can run commands from hooks, local MCP servers, a `headersHelper`, monitors, settings, or inline shell. If your organization isn't Verified, remove the command and its scripts. A Verified organization can point each command, by a literal path under `CLAUDE_PLUGIN_ROOT`, at a plain shell script with no variable but `CLAUDE_PLUGIN_ROOT`, no command substitution, wildcard, brace pattern, `~` path, or here-document, no package launcher such as `npx`, `uvx`, `pipx`, or `bun` (naming one counts too), and no command that can install or change packages, such as `npm ci`, `npm prune`, or `uv run`. A file that script runs in turn isn't followed. A Verified organization can also leave the scripts as they are, unless another finding refuses them.**

Fix this and validate again, or submit it as it is and appeal the decision.

The plugin's commands run files the validator could not check for the paths they use: `hooks/check-deps.sh`. Only the plugin's tree was validated, and these files could reach outside it or run text the validator never checked. A file is followed automatically only when a command names it by a literal path such as `${CLAUDE_PLUGIN_ROOT}/<file>` and it is a plain shell script that computes no path (no shell variables other than `CLAUDE_PLUGIN_ROOT`, no substitutions, no wildcard or brace patterns), runs no package launcher (npx, uvx ...) or package-manager install, and feeds no program a here-document. Everything else is listed here: another program, a directory handed to a program, a script that computes a path, a script that runs or names a launcher or install, or hands a here-document to a program (the launcher is judged like a declared one.

- `hooks/check-deps.sh` · View on GitHub ↗
- Docs ↗ · `COMMAND_SCRIPT_NOT_FOLLOWED`

---

### ⚠️ Contains a download-and-run command

**2 findings**

**If your organization isn't Verified, remove the hook, the server or settings command, or the script that downloads the code, because the version can be refused. A Verified organization can ship the downloaded code inside the plugin and run that file instead. In a skill, documentation, or other text, you can clear this finding by rewording or removing the text that matched. For an install command, point the user to the tool's own install instructions instead of showing it.**

Something the plugin ships (a hook, a server or settings command, a script, or text such as a skill or README) contains a command that downloads code and runs it straight away. What runs then isn't part of the plugin and can change after review, so it's flagged as an install-time risk.

1. `skills/setup/SKILL.md` · View on GitHub ↗
   Skill body contains a download-and-execute shell pattern.
2. `scripts/setup-uv.sh` · View on GitHub ↗
   File scripts/setup-uv.sh body contains a download-and-execute shell pattern. This is shown to reviewers and users as an install-time risk.

- Docs ↗ · `RUNTIME_FETCH_EXEC`

---

### ℹ️ Local MCP server: not on claude.ai

**Location:** `.claude-plugin/plugin.json` · `mcpServers.delinea`

Server "delinea" is a local (stdio) MCP server: it runs in Claude Code and Cowork, not on claude.ai.

- `.claude-plugin/plugin.json` · `mcpServers.delinea` · View on GitHub ↗
- Docs ↗ · `STDIO_WEB_UNSUPPORTED`

---

### ℹ️ Images and fonts passed without a code check

**Location:** `.claude-plugin/plugin.json`

1 well-formed image or font file(s) were let through without being read as code (their printable text was still screened): `.claude-plugin/icon.png`.

- `.claude-plugin/plugin.json` · View on GitHub ↗
- Docs ↗ · `ASSETS_PASSED_UNREAD`

---

### ℹ️ Hook is written as one line of text, not command and args

**Location:** `hooks/hooks.json` · `hooks.SessionStart[0].hooks[0].command`

Put the interpreter in `command` and the rest in `args`, the file first, for example `"command": "node", "args": ["${CLAUDE_PLUGIN_ROOT}/hooks/check.mjs", "--event", "PreToolUse"]`. The program must be one the user's system finds by that name: on Windows a real .exe, and no single name for Python is found on every system. If the interpreter is bash or sh: on Windows, Claude Code runs the one-line form in Git Bash today and does not do so for a hook with `args`, so the hook then starts only where Windows itself finds bash or sh on the PATH. A node file avoids this.

This command hook gives its command as one line of text. The Directory asks for a hook written as `command` and `args`: the program in `command`, and each of its arguments as one value of the `args` list. This is a note, not a refusal; a later release of the Directory may make it one.

- `hooks/hooks.json` · `hooks.SessionStart[0].hooks[0].command` · View on GitHub ↗
- Docs ↗ · `HOOK_COMMAND_IS_ONE_STRING`

---

### ℹ️ Server env sets a variable name outside the directory's list

**4 findings**

To hand the server a user's option named api_key, write `"CLAUDE_PLUGIN_OPTION_API_KEY": "${user_config.api_key}"` and read that name in the server. Set fixed values inside the file the server starts. If the server is a package you do not write, there is no accepted way yet to set a name it reads.

1. `.claude-plugin/plugin.json` · View on GitHub ↗
   This rule has 11 findings in this plugin; the first 3 are listed one by one. This is a note, not a refusal; a later release of the Directory may make it one.
2. `.claude-plugin/plugin.json` · `mcpServers.delinea.env` · View on GitHub ↗
   This server's env sets `DELINEA_BASE_URL`, a name the Directory does not accept. It accepts `CLAUDE_PLUGIN_OPTION_` followed by one of the plugin's own userConfig keys in capitals, when the value is exactly a reference to that option; and `PYTHONUNBUFFERED`, `PYTHONSAFEPATH`, `OTEL_SDK_DISABLED` and `MALLOC_ARENA_MAX`. This is a note, not a refusal; a later release of the Directory may make it one.
3. `.claude-plugin/plugin.json` · `mcpServers.delinea.env` · View on GitHub ↗
   This server's env sets `DELINEA_ENABLED_TOOLS`, a name the Directory does not accept. It accepts `CLAUDE_PLUGIN_OPTION_` followed by one of the plugin's own userConfig keys in capitals, when the value is exactly a reference to that option; and `PYTHONUNBUFFERED`, `PYTHONSAFEPATH`, `OTEL_SDK_DISABLED` and `MALLOC_ARENA_MAX`. This is a note, not a refusal; a later release of the Directory may make it one.
4. `.claude-plugin/plugin.json` · `mcpServers.delinea.env` · View on GitHub ↗
   This server's env sets `DELINEA_MCP_PLUGIN`, a name the Directory does not accept. It accepts `CLAUDE_PLUGIN_OPTION_` followed by one of the plugin's own userConfig keys in capitals, when the value is exactly a reference to that option; and `PYTHONUNBUFFERED`, `PYTHONSAFEPATH`, `OTEL_SDK_DISABLED` and `MALLOC_ARENA_MAX`. This is a note, not a refusal; a later release of the Directory may make it one.

- Docs ↗ · `SERVER_ENV_NAME_NOT_ACCEPTED`

---

### ℹ️ Argument, env, or userConfig value isn't in the form the directory asks for

**Location:** `.claude-plugin/plugin.json` · `userConfig.tool_preset.options[1]`

List plain words.

A value this userConfig option lists is not a plain word: letters, digits and `. , : = / @ + - _` only, no space. The Directory asks for plain words because a listed value can be filled into a command. This is a note, not a refusal; a later release of the Directory may make it one.

- `.claude-plugin/plugin.json` · `userConfig.tool_preset.options[1]` · View on GitHub ↗
- Docs ↗ · `VALUE_NOT_PLAIN`

---

## 4 of 7 checks passed

| Check                           | Result |
| ------------------------------- | ------ |
| Fetch source                    | ✅     |
| Manifest schema                 | ❌     |
| MCP servers and directory match | ✅     |
| Name and publisher checks       | ✅     |
| Unpack and size limits          | ✅     |
| Skills, agents, commands, hooks | ❌     |
| Directory lints                 | ❌     |

**Next:** Fix 5 blocking issues and re-validate · [Start over]
