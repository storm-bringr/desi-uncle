# Desi Uncle

A universal, zero-dependency, codebase-grounded **LLM-as-a-Critic** pre-completion gate for **all major coding agents** and **all major AI providers**.

Unlike **LLM-as-a-Judge** (which scores outputs offline), **LLM-as-a-Critic** intervenes *inside* the active agent loop—inspecting `git diff` and modified files, optionally benchmarking against a competing frontier model from a pre-edit `HEAD` baseline, and blocking task completion (`exit 2`) until objective bugs, race conditions, or security flaws are fixed.

## Features

- **Zero Runtime Dependencies:** Uses only the Python 3.10+ standard library (`urllib.request`, `json`, `subprocess`, `argparse`, `os`, `re`).
- **All Major AI Providers (Native + OpenAI-Compatible):** Works out of the box with **OpenAI**, **Anthropic (Claude)**, **Google Gemini**, **OpenRouter**, **DeepSeek**, **Groq**, **xAI (Grok)**, **Mistral**, **Together AI**, **Azure OpenAI**, **Ollama**, **LM Studio**, and any OpenAI-compatible server (`llama.cpp`, `vLLM`, etc.).
- **All Major Coding Agents:** Drop-in hook and instruction adapters for **Cursor**, **Claude Code**, **OpenAI Codex CLI**, **Gemini CLI**, **GitHub Copilot**, **Windsurf**, **Cline / Roo Code**, **Aider**, **OpenCode**, **Google Antigravity**, and universal **Git pre-commit / CI** workflows.
- **Codebase-Grounded & Isolated Rival Benchmarking (`CRITIC_MODE`):**
  - `direct` (default, 1 API call): Audits the agent's diff directly.
  - `rival` (2 API calls): Queries a competing model (`RIVAL_PROVIDER` / `RIVAL_MODEL`) against pre-edit `HEAD` baseline files, then compares both implementations.
- **Pluggable Personas (`CRITIC_PERSONA`):**
  - `desi-uncle` (default): Adversarial, high-expectation comparison against "Sharma ji's beta".
  - `staff-engineer`: Terse pre-merge production-readiness review.
  - `security-auditor`: OWASP, injection, auth, and race-condition audit.
- **Smart Diff Gating & Fail-Open Safety:** Skips docs/lockfiles (including filtering them before diff truncation) and edits below `MIN_CHANGED_LINES` (default `10`), and exits `0` gracefully on network/timeout/API/config errors.

---

## Supported AI Providers

Configure **any standard provider API key** via shell environment variables **or a `.env` file** for zero-config auto-detection, or explicitly select `JUDGE_PROVIDER` / `RIVAL_PROVIDER` (or `--provider` / `--rival-provider` CLI flags).

`.env` files are loaded automatically (zero dependencies, fail-open) with precedence: **CLI flags → shell environment → `--env-file <path>` → `<cwd>/.env` → `<desi-uncle>/.env`**.

| Provider (`--provider`) | Protocol | Auto-Detected Env Key(s) | Default Model |
| :--- | :--- | :--- | :--- |
| `openai` | OpenAI `/chat/completions` (GPT-5 / `o1` / `o3` / `o4` ready) | `OPENAI_API_KEY` | `gpt-5` |
| `anthropic` | Native Anthropic `/messages` | `ANTHROPIC_API_KEY` | `claude-sonnet-4-5` |
| `gemini` | Native Google Gemini `:generateContent` | `GEMINI_API_KEY`, `GOOGLE_API_KEY` | `gemini-2.5-pro` |
| `openrouter` | OpenAI-compatible | `OPENROUTER_API_KEY` | `openai/gpt-5` |
| `deepseek` | OpenAI-compatible | `DEEPSEEK_API_KEY` | `deepseek-chat` |
| `groq` | OpenAI-compatible | `GROQ_API_KEY` | `llama-3.3-70b-versatile` |
| `xai` | OpenAI-compatible | `XAI_API_KEY` | `grok-3` |
| `mistral` | OpenAI-compatible | `MISTRAL_API_KEY` | `mistral-large-latest` |
| `together` | OpenAI-compatible | `TOGETHER_API_KEY` | `meta-llama/Llama-3.3-70B-Instruct-Turbo` |
| `azure` | Azure OpenAI (`api-key` + `api-version`) | `AZURE_OPENAI_API_KEY` + `AZURE_OPENAI_ENDPOINT` | `gpt-5` |
| `ollama` | Local (`http://localhost:11434/v1`, no key needed) | *(none)* | `qwen2.5-coder:32b` |
| `lmstudio` | Local (`http://localhost:1234/v1`, no key needed) | *(none)* | `local-model` |
| `openai-compatible` | Custom `JUDGE_BASE_URL` (`llama.cpp`, `vLLM`, etc.) | `JUDGE_API_KEY` (optional for localhost) | `gpt-5` |

### Quick Provider Examples

```bash
# Zero-config with Anthropic, Gemini, OpenAI, Groq, DeepSeek, etc.:
export ANTHROPIC_API_KEY="sk-ant-..."
python3 scripts/llm_critic.py --prompt "Refactor auth middleware" --summary "Added JWT verification"

# Cross-provider rival benchmarking (e.g., Gemini judging vs Anthropic rival):
export CRITIC_MODE="rival"
export JUDGE_PROVIDER="gemini"
export GEMINI_API_KEY="..."
export RIVAL_PROVIDER="anthropic"
export ANTHROPIC_API_KEY="..."
python3 scripts/llm_critic.py --force --prompt "Implement rate limiter"

# 100% local with Ollama (no API key required):
python3 scripts/llm_critic.py --provider ollama --model qwen2.5-coder:32b --prompt "Add unit tests"
```

---

## Coding Agent Integrations

`scripts/llm_critic.py` accepts both **CLI flags** (`--prompt`, `--summary`, `--cwd`, `--provider`, `--model`, `--base-url`, `--mode`, `--persona`, `--force`) and **hook JSON over `stdin`** (automatically handling payload formats and loop guards for Claude Code, Cursor, Gemini CLI, Windsurf, and generic JSON).

| Coding Agent | Integration Method | Config / Template |
| :--- | :--- | :--- |
| **Codex CLI / OpenCode / Any `AGENTS.md` Agent** | Universal `AGENTS.md` standard | [AGENTS.md](AGENTS.md) |
| **Cursor** | `stop` hook (`workspace_roots`, `loop_count` guard) | [integrations/cursor/hooks.json](integrations/cursor/hooks.json) |
| **Claude Code** | `Stop` hook plugin (`claude --plugin-dir ./desi-uncle`) | [hooks/hooks.json](hooks/hooks.json) |
| **Gemini CLI** | `AfterAgent` hook (`prompt`, `prompt_response`) | [integrations/gemini-cli/settings.json](integrations/gemini-cli/settings.json) |
| **Windsurf / Cascade** | `post_cascade_response` hook | [integrations/windsurf/hooks.json](integrations/windsurf/hooks.json) |
| **GitHub Copilot** | Repository instructions | [integrations/copilot/copilot-instructions.md](integrations/copilot/copilot-instructions.md) |
| **Cline / Roo Code** | Workspace rules | [integrations/cline-roo/critic-rule.md](integrations/cline-roo/critic-rule.md) |
| **Google Antigravity** | Always-on rules & workflows (`/critic-review`, `/run-tests`) | [.agent/rules/llm-critic.md](.agent/rules/llm-critic.md) |
| **Aider / Any Editor / CI** | Git `pre-commit` hook or CLI command | [integrations/git-hooks/pre-commit](integrations/git-hooks/pre-commit) |

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
