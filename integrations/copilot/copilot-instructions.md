# Pre-Completion LLM-as-a-Critic Gate (GitHub Copilot)

Copy this section into `.github/copilot-instructions.md` in any repository.

Before finishing any coding task that modifies 10 or more lines of source code:

1. Run Desi Uncle in the workspace terminal:
   ```bash
   python3 /path/to/desi-uncle/scripts/llm_critic.py --prompt "<concise user goal>" --summary "<summary of your changes>"
   ```
2. If the command exits `2`, inspect the `REVISE:` findings on stderr, fix every cited bug, edge case, or security flaw, and re-run once before concluding.
3. If the command exits `0` (`PASS`), present your final summary.
