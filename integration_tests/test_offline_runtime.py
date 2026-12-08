"""Application network-policy regression tests; GPL-3.0."""
import unittest
from unittest.mock import patch
import main
import config

class RuntimeOfflineTests(unittest.TestCase):
    def test_cloud_disabled_does_not_send_request(self):
        with patch.object(config, "CLOUD_ENABLED", False), patch.object(main.requests, "post") as post:
            self.assertEqual(main.call_deepseek_api("synthetic"), "")
            self.assertFalse(main.translate_page_result("synthetic", use_api=True).ok)
            post.assert_not_called()

    def test_ollama_session_ignores_environment_proxy(self):
        self.assertFalse(main.session.trust_env)
