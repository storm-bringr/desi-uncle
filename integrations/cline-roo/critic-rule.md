# Pre-Completion LLM-as-a-Critic Gate (Cline / Roo Code)

Copy this file into `.clinerules/desi-uncle.md` (Cline) or `.roo/rules/desi-uncle.md` (Roo Code).

Before calling `attempt_completion` after editing 10 or more lines of source code:

1. Run:
   ```bash
   python3 /path/to/desi-uncle/scripts/llm_critic.py --prompt "<concise user goal>" --summary "<what you changed>"
   ```
2. On exit code `2` (`REVISE:`), resolve every cited bug, race condition, edge case, or security issue and re-run once to confirm `PASS` (`exit 0`).
