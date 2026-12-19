# shell-ai-helper: AI shell command generator for bash, zsh, fish and PowerShell

```
sai "list the five biggest files in this folder"        # shows the command, then [E]xecute, [D]escribe, [A]bort
sai --print "compress all png files here"                # prints only; never runs
sai --explain "tar -xzf a.tgz -C /tmp --strip-components=1"
cat error.log | sai "show me the lines about timeouts"   # stdin is added as context
sai --install-integration fish                           # Ctrl+X Ctrl+A turns the line you typed into a command
```

`~/.config/shell-ai-helper/config.toml`:

```toml
profile = "local"
temperature = 0.1
[profiles.local]
api = "openai"                       # Ollama, LM Studio, vLLM, OpenRouter, Groq, OpenAI
base_url = "http://localhost:11434/v1"
model = "<ollama-model>"
[profiles.claude]
api = "anthropic"
model = "<model-id>"
api_key_command = ["pass", "show", "anthropic"]   # or api_key_env = "ANTHROPIC_API_KEY"
```

- **Any model**, over the standard library only: OpenAI-compatible servers and Anthropic Messages. No SDKs, no litellm.
- **Four shells.** The key binding puts the suggestion in your input line: bash (`READLINE_LINE`), zsh (ZLE), fish (`commandline -r`), PowerShell (PSReadLine). The installer writes one marked block and is safe to run twice; `--uninstall-integration` removes it.
- **A rail before anything runs.** Deterministic rules mark `rm -rf /`, `dd of=/dev/...`, `mkfs`, `curl ... | sh`, `chmod -R 777`, `git push --force`, writes under `/etc` and similar as HIGH (you must type `yes`); `sudo`, `rm -r`, `git reset --hard` and the like are MEDIUM. A dry-run variant (`rsync -n`, `git clean -n`, `-WhatIf`) is offered when one exists. There are no LLM-driven command chains, and without a terminal nothing is ever executed.
- **Small-model friendly.** One-command output contract, fences and prefixes stripped, one retry on prose; OS, shell and folder are included.
- **No plaintext secrets.** The key comes from an environment variable or your `api_key_command` and is never written. History is `$XDG_STATE_HOME/shell-ai-helper/history.jsonl` with mode 0600.

Exit codes: 0 ok, 1 aborted, 2 usage or config, 3 model server error, 4 no single command in the reply; a command that was run returns its own exit code.

## Limits

- Not run against a live model, nor with a real fish, zsh or PowerShell, in this build environment; the integration scripts are untested there.
- The risk rules are pattern based: they catch the common footguns, not every dangerous command.
- No chat sessions, caching, MCP or code-writing mode.

MIT licensed. A Homebrew formula template is in `packaging/homebrew/`.
