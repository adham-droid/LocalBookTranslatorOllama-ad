"""Model-test operation regression; GPL-3.0."""
import unittest
from unittest.mock import patch
from fastapi import HTTPException
from web import app as web

class ModelTestApi(unittest.IsolatedAsyncioTestCase):
    async def test_empty_model_reply_is_error(self):
        with patch.object(web,"manager",web.JobManager()), patch.object(web.core,"build_translation_prompt",return_value="test"), patch.object(web.core,"call_ollama",return_value=""):
            with self.assertRaises(HTTPException) as error:
                await web.api_test_model({})
            self.assertEqual(error.exception.status_code,502)
            self.assertFalse(web.manager.is_running)

    async def test_success_and_busy(self):
        with patch.object(web,"manager",web.JobManager()), patch.object(web.core,"build_translation_prompt",return_value="test"), patch.object(web.core,"call_ollama",return_value="translated"):
            result=await web.api_test_model({})
            self.assertEqual(result["result"],"translated")
            self.assertFalse(web.manager.is_running)
            web.manager.is_running=True
            with self.assertRaises(HTTPException) as error:
                await web.api_test_model({})
            self.assertEqual(error.exception.status_code,409)
