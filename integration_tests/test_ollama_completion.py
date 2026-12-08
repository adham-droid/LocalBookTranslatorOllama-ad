"""Mocked Ollama stream completion; GPL-3.0."""
import unittest
from unittest.mock import patch, MagicMock
import main

class CompletionTests(unittest.TestCase):
    def response(self, lines):
        response=MagicMock()
        response.__enter__.return_value=response
        response.status_code=200
        response.iter_lines.return_value=lines
        return response

    def test_complete_stream(self):
        with patch.object(main.session,"post",return_value=self.response([
            b'{"response":"translated","done":false}',
            b'{"response":"","done":true,"done_reason":"stop"}'])):
            self.assertEqual(main.call_ollama("local","test"),"translated")

    def test_incomplete_stream_rejected(self):
        for lines in ([b'{"response":"partial","done":false}'],
                      [b'{"response":"partial","done":true,"done_reason":"length"}']):
            with self.subTest(lines=lines), patch.object(main,"MAX_RETRY",1), patch.object(main.session,"post",return_value=self.response(lines)):
                self.assertEqual(main.call_ollama("local","test"),"")
