import unittest
from unittest.mock import Mock, patch

from cleanup import build_messages, clean_text, preprocess_text


class CleanupContractTests(unittest.TestCase):
    def test_preprocess_removes_only_obvious_fillers_and_repetitions(self):
        self.assertEqual(
            preprocess_text("Well um I think the app is is ready, uh, now."),
            "Well I think the app is ready, now.",
        )

    def test_preprocess_preserves_correction_markers_and_contextual_words(self):
        text = "The app should launch in September, uh, wait, I mean October. I actually prefer it."

        self.assertEqual(
            preprocess_text(text),
            "The app should launch in September, wait, I mean October. I actually prefer it.",
        )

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
        self.assertEqual(request["keep_alive"], "5m")
        self.assertFalse(request["think"])
        self.assertEqual(request["messages"][1]["content"], "hello there")

    @patch("cleanup.chat")
    def test_clean_text_accepts_runtime_keep_alive(self, chat):
        chat.return_value = Mock(message=Mock(content="Hello there."))

        clean_text("hello there", keep_alive="-1")

        self.assertEqual(chat.call_args.kwargs["keep_alive"], "-1")

    @patch("cleanup.chat")
    def test_clean_text_reports_ollama_timings_when_available(self, chat):
        chat.return_value = Mock(
            message=Mock(content="Hello there."),
            total_duration=1_000_000_000,
            load_duration=250_000_000,
            prompt_eval_duration=100_000_000,
            eval_duration=650_000_000,
        )
        metrics = {}

        clean_text("um hello there", metrics=metrics)

        self.assertAlmostEqual(metrics["model_total_seconds"], 1.0)
        self.assertAlmostEqual(metrics["model_load_seconds"], 0.25)
        self.assertAlmostEqual(metrics["prompt_eval_seconds"], 0.1)
        self.assertAlmostEqual(metrics["generation_seconds"], 0.65)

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
