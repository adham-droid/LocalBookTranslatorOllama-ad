"""Mocked supply-chain checks; GPL-3.0."""
import unittest
from scripts.audit_supply_chain import audit,upstream_status,osv_ids,candidate_sbom

class SupplyChainTests(unittest.TestCase):
    def item(self):
        return {"name":"demo","version":"1.0","filename":"demo.whl","path":"wheels/demo.whl","sha256":"a"*64}

    def test_hash_match_and_mismatch(self):
        item=self.item()
        release={"urls":[{"filename":"demo.whl","digests":{"sha256":"a"*64}}]}
        self.assertEqual(upstream_status(item,release),"matched")
        release["urls"][0]["yanked"]=True
        self.assertEqual(upstream_status(item,release),"yanked")
        release["urls"][0]["digests"]["sha256"]="b"*64
        self.assertEqual(upstream_status(item,release),"hash_mismatch")

    def test_advisory_pagination(self):
        calls=[]
        def request(url,payload):
            calls.append(payload)
            return {"vulns":[{"id":"OSV-1"}],"next_page_token":"next"} if len(calls)==1 else {"vulns":[{"id":"OSV-2"},{"id":"OLD","withdrawn":"date"}]}
        self.assertEqual(osv_ids("demo","1.0",request),["OSV-1","OSV-2"])

    def test_lookup_failure_not_clear(self):
        def request(*args): raise OSError("network")
        item=audit([self.item()],request)[0]
        self.assertEqual(item["provenance"],"lookup_failed")
        self.assertEqual(item["advisories"]["status"],"lookup_failed")
        bom=candidate_sbom([item],"2026-12-08T00:00:00+00:00")
        self.assertEqual(bom["components"][0]["hashes"][0]["content"],"a"*64)
