"""Mocked local inventory network boundary; GPL-3.0."""
import unittest
from unittest.mock import patch,MagicMock
from local_diagnostics import query_inventory

class InventoryTests(unittest.TestCase):
    def test_only_loopback_no_proxy_or_redirect(self):
        with patch("requests.Session") as factory:
            session=factory.return_value.__enter__.return_value
            response=session.get.return_value.__enter__.return_value
            response.status_code=200
            response.json.return_value={"models":[{"name":"local:latest"}]}
            self.assertTrue(query_inventory()["reachable"])
            self.assertFalse(session.trust_env)
            session.get.assert_called_once_with("http://127.0.0.1:11434/api/tags",timeout=3,allow_redirects=False)
            response.status_code=302
            self.assertFalse(query_inventory()["reachable"])
