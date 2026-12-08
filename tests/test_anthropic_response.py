"""AnthropicClient.parse_response: what a Messages API reply turns into."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import llm_processor  # noqa: E402  pylint: disable=wrong-import-position

THINKING = {"type": "thinking", "thinking": "", "signature": "sig"}


class AnthropicParseResponseTest(unittest.TestCase):

    def setUp(self):
        self.client = llm_processor.APIClientFactory.create_client(
            "anthropic", "test-key", "http://127.0.0.1:9/v1/messages")

    def test_text_after_thinking_is_kept(self):
        reply = {"content": [THINKING, {"type": "text", "text": "article"}],
                 "stop_reason": "end_turn"}
        self.assertEqual(self.client.parse_response(reply), "article")

    def test_only_thinking_at_max_tokens_is_none(self):
        reply = {"content": [THINKING], "stop_reason": "max_tokens"}
        with self.assertLogs(llm_processor.logger, level="ERROR"):
            self.assertIsNone(self.client.parse_response(reply))

    def test_text_cut_at_max_tokens_is_none(self):
        reply = {"content": [THINKING, {"type": "text", "text": "half an arti"}],
                 "stop_reason": "max_tokens"}
        with self.assertLogs(llm_processor.logger, level="ERROR"):
            self.assertIsNone(self.client.parse_response(reply))


if __name__ == "__main__":
    unittest.main()
