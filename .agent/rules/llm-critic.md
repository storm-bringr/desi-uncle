---
trigger: always_on
description: Mandatory LLM-as-a-Critic pre-completion verification gate
---

# Mandatory Pre-Completion Critic Gate

Before concluding any task that modifies 10 or more lines of source code:

1. Run the external critic script via the terminal tool, passing the user's request and a concise summary of your changes:
   ```bash
   python3 scripts/llm_critic.py --prompt "<concise user goal>" --summary "<what you changed>"
   ```
2. Check the exit status and output:
   - **Exit code `0` (`PASS`):** You may present your final walkthrough to the user.
   - **Exit code `2` (`REVISE:`):** Treat the critic's output as blocking review feedback. Fix every cited bug, edge case, or security issue in the workspace, then re-run `scripts/llm_critic.py` once to verify before concluding.
3. Do not bypass this gate unless no provider API key (or local model endpoint) is configured or the changes are documentation-only.
