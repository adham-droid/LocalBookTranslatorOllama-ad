"""Segmentation regression tests; GPL-3.0."""
import unittest
from translation_segments import split_source, bounded_context, translate_segments, SegmentTooLong
from translation_engine import TranslationResult

class SegmentTests(unittest.TestCase):
    def test_exact_reconstruction_and_limits(self):
        text = ("A complete sentence. " * 20 + "\n\n" + "متن فارسی. " * 30)
        parts = split_source(text, 128)
        self.assertEqual("".join(parts), text)
        self.assertTrue(all(len(p) <= 128 for p in parts))

    def test_keep_formula_and_code_whole(self):
        formula = "$x + y + z$"
        code = "\x60\x60\x60python\nprint('hello world')\n\x60\x60\x60"
        text = "word " * 20 + formula + "\n\n" + code + "\n\n" + "word " * 30
        parts = split_source(text, 128)
        self.assertEqual("".join(parts), text)
        self.assertTrue(any(formula in p for p in parts))
        self.assertTrue(any(code in p for p in parts))

    def test_oversized_protected_region_fails(self):
        with self.assertRaises(SegmentTooLong):
            split_source("$$" + "x " * 100 + "$$",128)

    def test_bounded_context(self):
        self.assertEqual(bounded_context("abc",0),"")
        self.assertEqual(bounded_context("abc",10),"abc")
        self.assertLessEqual(len(bounded_context("word "*100,37)),37)

    def test_all_segments_and_failure(self):
        calls=[]
        def call(part,context):
            calls.append((part,context))
            return TranslationResult("translated text","ollama","local",True)
        text="sentence. "*50
        result=translate_segments(text,"old context",limit=128,context_limit=30,engine="ollama",call=call)
        self.assertTrue(result.ok)
        self.assertEqual("".join(p for p,c in calls),text)
        self.assertTrue(all(len(c)<=30 for p,c in calls))
        self.assertIn("translated text",calls[1][1])
        self.assertFalse(translate_segments(text,"",limit=128,context_limit=30,engine="ollama",
                          call=lambda p,c:TranslationResult("","ollama","",False)).ok)

    def test_cancel_before_next_segment(self):
        calls=[]
        def call(part,context):
            calls.append(part)
            return TranslationResult("ok","ollama","local",True)
        result=translate_segments("word "*100,"",limit=128,context_limit=30,engine="ollama",
                                  call=call,cancelled=lambda:bool(calls))
        self.assertFalse(result.ok)
        self.assertEqual(len(calls),1)
