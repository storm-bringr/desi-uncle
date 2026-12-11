---
description: Run a rival-model LLM-as-a-Critic audit on current uncommitted changes
---

1. Run the critic in `rival` mode with `--force` so it benchmarks the current `git diff` against a competing frontier model regardless of line count:
   ```bash
   CRITIC_MODE=rival python3 scripts/llm_critic.py --force --prompt "Audit current uncommitted changes for bugs, concurrency issues, edge cases, and simpler abstractions."
   ```
2. Inspect the critic's feedback in the terminal output.
3. If the critic returns `REVISE:`, apply the recommended fixes to the affected files and summarize both the critique and the fixes in your final response.
