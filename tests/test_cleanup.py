import unittest
from unittest.mock import Mock, patch

from cleanup import build_messages, clean_text


class CleanupContractTests(unittest.TestCase):
    def test_messages_separate_instructions_from_input(self):
        messages = build_messages("  um hello there  ")

        self.assertEqual([message["role"] for message in messages], ["system", "user"])
        self.assertIn("Return only the cleaned text", messages[0]["content"])
        self.assertEqual(messages[1]["content"], "um hello there")

    @patch("cleanup.chat")
    def test_clean_text_uses_configured_model_and_options(self, chat):
        chat.return_value = Mock(message=Mock(content="Hello there."))
        options = {"temperature": 0.0, "num_ctx": 1024}

        result = clean_text("hello there", options, model="test-model")

        self.assertEqual(result, "Hello there.")
        chat.assert_called_once()
        request = chat.call_args.kwargs
        self.assertEqual(request["model"], "test-model")
        self.assertEqual(request["options"], options)
        self.assertFalse(request["think"])
        self.assertEqual(request["messages"][1]["content"], "hello there")

    @patch("cleanup.chat")
    def test_removes_unwanted_output_prefix(self, chat):
        chat.return_value = Mock(message=Mock(content="Output: Clean text."))

        self.assertEqual(clean_text("raw text"), "Clean text.")

    @patch("cleanup.chat")
    def test_empty_input_does_not_call_model(self, chat):
        self.assertEqual(clean_text("   "), "")
        chat.assert_not_called()

    @patch("cleanup.chat", side_effect=RuntimeError("Ollama unavailable"))
    def test_returns_original_text_when_model_fails(self, chat):
        self.assertEqual(clean_text("raw dictated text"), "raw dictated text")


if __name__ == "__main__":
    unittest.main()
