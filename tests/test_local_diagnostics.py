"""Local diagnostics tests; GPL-3.0."""
import unittest
import tempfile
from local_diagnostics import installed_models,model_readiness,system_info

class DiagnosticsTests(unittest.TestCase):
    def test_inventory_filters_invalid_and_cloud(self):
        items=installed_models({"models":[{"name":"a:latest","size":10},{"name":"b:cloud"},{"model":"c","size":-1},{}]})
        self.assertEqual(items,[{"name":"a:latest","size":10},{"name":"c","size":None}])
        with self.assertRaises(ValueError): installed_models({})

    def test_alias_and_missing(self):
        models=[{"name":"a:latest"}]
        self.assertEqual([x["installed"] for x in model_readiness(models,{"ocr":"a","translate":"b"})],[True,False])
        self.assertIsNone(model_readiness([],{"ocr":"a"},False)[0]["installed"])

    def test_system_info(self):
        with tempfile.TemporaryDirectory() as folder:
            result=system_info(folder)
            self.assertGreaterEqual(result["disk_free_bytes"],0)
            self.assertTrue(result["python"])
