---
trigger: always_on
description: Core engineering constraints for the desi-uncle repository
---

# Project Architecture Rules

1. **Zero Runtime Dependencies:** `scripts/llm_critic.py` must use ONLY the Python 3.10+ standard library (`urllib.request`, `json`, `subprocess`, `argparse`, `os`, `re`). Never add `requests`, `openai`, `google-genai`, or `pydantic` as runtime imports.
2. **Dual Invocation Contract:** Any change to CLI flags or `stdin` JSON parsing in `scripts/llm_critic.py` must preserve compatibility with both:
   - Antigravity CLI mode (`python3 scripts/llm_critic.py --prompt ... --summary ...`)
   - Claude Code `Stop` hook `stdin` JSON payloads (`transcript_path`, `cwd`, `stop_hook_active`)
3. **Fail-Open Safety:** Network timeouts, missing API keys, or non-git directories must exit `0` gracefully rather than crashing the host agent's workflow.
4. **Test Coverage:** Every new provider adapter, persona preset, or gating rule must include offline unit tests in `tests/test_llm_critic.py` using `unittest.mock`.
