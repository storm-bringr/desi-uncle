# Desi Uncle

An always-on, codebase-grounded **LLM-as-a-Critic** pre-completion gate for **Google Antigravity** and **Claude Code**.

Unlike **LLM-as-a-Judge** (which scores outputs offline), **LLM-as-a-Critic** intervenes *inside* the active agent loop—inspecting `git diff` and modified files, optionally benchmarking against a competing frontier model, and blocking task completion (`exit 2`) until objective bugs, race conditions, or edge cases are fixed.

## Features

- **Zero Runtime Dependencies:** Uses only the Python 3.10+ standard library.
- **Codebase-Grounded:** Collects `git ls-files`, `git diff HEAD`, and modified file contents within configurable token budgets.
- **Two Cost/Rigor Modes (`CRITIC_MODE`):**
  - `direct` (default, 1 API call): Audits the agent's diff directly.
  - `rival` (2 API calls): Queries a competing model (`RIVAL_MODEL`) first, then compares both implementations.
- **Pluggable Personas (`CRITIC_PERSONA`):**
  - `desi-uncle` (default): Adversarial, high-expectation comparison against "Sharma ji's beta".
  - `staff-engineer`: Terse pre-merge production-readiness review.
  - `security-auditor`: OWASP, injection, auth, and race-condition audit.
- **Smart Diff Gating:** Skips documentation/lockfiles and changes below `MIN_CHANGED_LINES` (default `10`).

## Quick Start

### 1. Configure Environment Variables

```bash
export JUDGE_BASE_URL="https://api.openai.com/v1" # or Gemini / DeepSeek / local llama.cpp
export JUDGE_API_KEY="your-api-key"
export JUDGE_MODEL="gpt-5"
export CRITIC_PERSONA="desi-uncle" # desi-uncle | staff-engineer | security-auditor
```

### 2. Google Antigravity

Open this folder in Antigravity:
- `.agent/rules/llm-critic.md` automatically enforces the pre-completion critic gate on edits >= 10 lines.
- `.agent/rules/architecture.md` enforces zero-dependency and dual-mode invariants while developing this repo.
- Run `/critic-review` in agent chat anytime to trigger a forced `rival`-mode audit.
- Run `/run-tests` to execute the offline test suite.

### 3. Claude Code

```bash
claude --plugin-dir ./desi-uncle
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
