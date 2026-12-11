import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts")))
import llm_critic


class TestLLMCritic(unittest.TestCase):
    def test_ignored_paths(self):
        self.assertTrue(llm_critic.is_ignored_path("README.md"))
        self.assertTrue(llm_critic.is_ignored_path("package-lock.json"))
        self.assertFalse(llm_critic.is_ignored_path("src/worker.go"))

    def test_fenced_code_line_count(self):
        sample = "Here is code:\n```python\na = 1\nb = 2\nc = 3\n```\nDone."
        self.assertEqual(llm_critic.count_fenced_code_lines(sample), 3)

    def test_persona_fallback(self):
        preset = llm_critic.PERSONA_PRESETS.get("non-existent", llm_critic.PERSONA_PRESETS["desi-uncle"])
        self.assertEqual(preset["badge"], "DESI UNCLE CRITIC")

    @patch("llm_critic.call_chat_api", return_value="PASS")
    @patch("llm_critic.collect_repo_context", return_value=("main.py", "+x = 1", "--- FILE: main.py ---\nx = 1", 15))
    def test_cli_pass_exits_zero(self, _mock_ctx, _mock_api):
        with patch.object(llm_critic, "JUDGE_API_KEY", "test-key"), \
             patch.object(sys, "argv", ["llm_critic.py", "--prompt", "Add x", "--summary", "Added x"]):
            with self.assertRaises(SystemExit) as cm:
                llm_critic.main()
            self.assertEqual(cm.exception.code, 0)

    @patch("llm_critic.call_chat_api", return_value="REVISE: Unhandled nil pointer in worker pool.")
    @patch("llm_critic.collect_repo_context", return_value=("main.go", "+go fn()", "--- FILE: main.go ---\ngo fn()", 20))
    def test_cli_revise_exits_two(self, _mock_ctx, _mock_api):
        with patch.object(llm_critic, "JUDGE_API_KEY", "test-key"), \
             patch.object(sys, "argv", ["llm_critic.py", "--prompt", "Spawn goroutine"]):
            with self.assertRaises(SystemExit) as cm:
                llm_critic.main()
            self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
