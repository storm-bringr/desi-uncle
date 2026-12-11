# Desi Uncle — Universal Agent Instructions

This repository follows the cross-agent `AGENTS.md` convention (supported by OpenAI Codex CLI, Cursor, GitHub Copilot, Windsurf, OpenCode, Cline, Roo Code, and other coding agents).

## Mandatory Pre-Completion Critic Gate

Before concluding any task that modifies 10 or more lines of source code:

1. Run the critic script against the workspace, passing the user's goal and a concise summary of your changes:
   ```bash
   python3 scripts/llm_critic.py --prompt "<concise user goal>" --summary "<what you changed>"
   ```
   (Optional flags: `--provider <openai|anthropic|gemini|openrouter|deepseek|groq|xai|mistral|together|azure|ollama|lmstudio>`, `--model <model>`, `--mode <direct|rival>`, `--persona <desi-uncle|staff-engineer|security-auditor>`, `--cwd <path>`, `--force`.)
2. Check the exit status and output:
   - **Exit code `0` (`PASS`):** Proceed to your final response.
   - **Exit code `2` (`REVISE:`):** Treat the stderr critique as blocking feedback. Fix every cited bug, edge case, or security issue, then re-run `scripts/llm_critic.py` once to verify.
3. Fail-open rule: If no provider API key is configured (and no local Ollama/LM Studio server is selected), the script exits `0` automatically.

## Repository Engineering Constraints

1. **Zero Runtime Dependencies:** `scripts/llm_critic.py` must use ONLY the Python 3.10+ standard library.
2. **Universal Invocation Contract:** Preserve compatibility across CLI flags and `stdin` JSON hook payloads (Claude Code, Cursor, Gemini CLI, Windsurf, and generic JSON).
3. **Fail-Open Safety:** Network timeouts, HTTP errors, malformed JSON, missing API keys, or non-git directories must exit `0` gracefully.
4. **Offline Test Coverage:** Every new provider adapter, hook parser, persona preset, or gating rule must include offline unit tests in `tests/test_llm_critic.py` using `unittest.mock`.
