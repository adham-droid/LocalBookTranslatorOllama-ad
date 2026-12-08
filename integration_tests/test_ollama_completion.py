"""Mocked Ollama stream completion; GPL-3.0."""
import unittest
import io
import json
from contextlib import redirect_stdout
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

    def test_persian_stream_and_failure_on_strict_cp1252(self):
        lines = [json.dumps({"response":"ترجمه فارسی","done":False}, ensure_ascii=False).encode("utf-8"),
                 b'{"response":"","done":true,"done_reason":"stop"}']
        with io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict") as stream:
            with redirect_stdout(stream), patch.object(main.session,"post",return_value=self.response(lines)):
                self.assertEqual(main.call_ollama("local","test"),"ترجمه فارسی")
            with redirect_stdout(stream), patch.object(main,"MAX_RETRY",1), patch.object(main.session,"post",return_value=self.response(lines[:1])):
                self.assertEqual(main.call_ollama("local","test"),"")
