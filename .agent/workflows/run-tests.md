---
description: Run the offline unit test suite for scripts/llm_critic.py
---

1. Execute the Python unit test suite:
   ```bash
   python3 -m unittest discover -s tests -v
   ```
2. If any test fails, inspect the traceback, fix the regression in `scripts/llm_critic.py` or `tests/test_llm_critic.py`, and re-run until all tests pass.
