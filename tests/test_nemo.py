import unittest
from unittest.mock import patch

from guardrail_gateway.config import Settings
from guardrail_gateway.nemo import NemoInputRail


class NemoConfigTests(unittest.IsolatedAsyncioTestCase):
    async def test_runtime_endpoint_and_secret_override_file_defaults(self) -> None:
        rail = NemoInputRail(
            Settings().nemo_config_path,
            True,
            classifier_base_url="http://classifier.internal/v1",
            classifier_api_key="classifier-secret",
            classifier_model="llama-3-8b",
            main_base_url="http://main.internal/v1",
            main_api_key="main-secret",
            main_model="llama-3-70b",
        )

        captured = {}

        def capture_rails(config):
            captured.update({model.type: model for model in config.models})
            return object()

        with patch("nemoguardrails.LLMRails", side_effect=capture_rails):
            await rail._load()

        classifier = captured["self_check_input"]
        self.assertEqual(classifier.parameters["base_url"], "http://classifier.internal/v1")
        self.assertEqual(classifier.parameters["api_key"], "classifier-secret")
        self.assertEqual(classifier.model, "llama-3-8b")
        self.assertEqual(captured["main"].parameters["api_key"], "main-secret")


if __name__ == "__main__":
    unittest.main()
