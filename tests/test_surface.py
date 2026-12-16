import json, tempfile, unittest
from pathlib import Path
from worker.surface import open_bank, query, normalize_pncp
class SurfaceTests(unittest.TestCase):
    def setUp(self): self.db=open_bank()
    def tearDown(self): self.db.close()
    def test_catalog_count(self): self.assertEqual(query(self.db,{})["total"],15)
    def test_filter(self): self.assertEqual(query(self.db,{"q":"pncp"})["items"][0]["id"],"pncp")
    def test_accent(self): self.assertGreater(query(self.db,{"q":"saude"})["total"],0)
    def test_scope(self): self.assertEqual(query(self.db,{"scope":"Goiás"})["total"],3)
    def test_state(self): self.assertEqual(query(self.db,{"state":"condicionado"})["total"],2)
    def test_source(self): self.assertEqual(query(self.db,{"source":"pncp"})["total"],1)
    def test_evidence(self): self.assertEqual(query(self.db,{"resource":"evidence"})["total"],1)
    def test_sample_pncp(self): self.assertEqual(query(self.db,{"resource":"procurements"})["total"],10)
    def test_not_live(self): self.assertFalse(query(self.db,{})["external_request"])
    def test_pagination(self): self.assertEqual(len(query(self.db,{"limit":"2","offset":"1"})["items"]),2)
    def test_invalid(self):
        for p in [{"resource":"all"},{"url":"https://example.com"},{"limit":"0"},{"limit":"101"},{"offset":"10001"},{"q":"\n"},{"q":"a"*161},{"limit":"one"}]:
            with self.subTest(p=p),self.assertRaises(ValueError):query(self.db,p)
    def test_injection(self): self.assertEqual(query(self.db,{"q":"%' OR 1=1 --"})["total"],0)
    def test_structural_import(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sample.json"
            p.write_text(json.dumps({"data":[{"numeroControlePNCP":"00000000000000-1-123/2026","dataPublicacaoPncp":"2026-12-01T00:00:00","unidadeOrgao":{"ufSigla":"GO","codigoIbge":"5208707"},"objetoCompra":"SYNTHETIC DO NOT PUBLISH","supplier":"PRIVATE"}]}))
            db=open_bank(p)
            try:
                r=query(db,{"resource":"procurements"})["items"][0]
                self.assertEqual(r["state"],"importado-nao-validado")
                self.assertNotIn("supplier",r);self.assertNotIn("objetoCompra",r)
                self.assertEqual(len(r["raw_sha256"]),64);self.assertEqual(r["municipality_ibge"],"5208707")
            finally:db.close()
    def test_invalid_pncp(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sample.json"
            for obj in [{},{"data":"invalid"},{"data":[{"numeroControlePNCP":"evil"}]}]:
                p.write_text(json.dumps(obj))
                with self.assertRaises(ValueError): normalize_pncp(p)
    def test_live_metadata_only(self):
        items=query(self.db,{"resource":"procurements"})["items"]
        self.assertTrue(all(x["state"]=="importado-nao-validado" and "objetoCompra" not in x for x in items))
    def test_pncp_url(self):
        from worker.pncp import make_url
        url=make_url("2026-12-01","2026-12-01","GO","5208707","8")
        self.assertTrue(url.startswith("https://pncp.gov.br/api/consulta/"))
        self.assertIn("tamanhoPagina=10",url)
        for values in [("2026-12-01","2026-12-08","GO","5208707","8"),("2026-12-01","2026-12-01","X","5208707","8"),("2026-12-01","2026-12-01","GO","bad","8")]:
            with self.assertRaises(ValueError):make_url(*values)
if __name__=="__main__":unittest.main()
