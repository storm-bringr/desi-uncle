---
trigger: always_on
description: Core engineering constraints for the desi-uncle repository
---

# Project Architecture Rules

1. **Zero Runtime Dependencies:** `scripts/llm_critic.py` must use ONLY the Python 3.10+ standard library (`urllib.request`, `urllib.parse`, `urllib.error`, `json`, `subprocess`, `argparse`, `os`, `re`, `sys`, `time`). Never add `requests`, `openai`, `anthropic`, `google-genai`, or `pydantic` as runtime imports.
2. **Universal Invocation Contract:** Any change to CLI flags or `stdin` JSON parsing in `scripts/llm_critic.py` must preserve compatibility across all supported coding agents:
   - Universal CLI mode (`python3 scripts/llm_critic.py --prompt ... --summary ... --cwd ... --provider ... --model ...`)
   - Agent hook `stdin` JSON payloads (Claude Code `Stop`, Cursor `stop`, Gemini CLI `AfterAgent`, Windsurf `post_cascade_response`, and generic JSON)
3. **Fail-Open Safety:** Network timeouts, HTTP errors, malformed JSON, missing API keys, or non-git directories must exit `0` gracefully rather than crashing the host agent's workflow.
4. **Test Coverage:** Every new provider adapter, agent hook parser, persona preset, or gating rule must include offline unit tests in `tests/test_llm_critic.py` using `unittest.mock`.
