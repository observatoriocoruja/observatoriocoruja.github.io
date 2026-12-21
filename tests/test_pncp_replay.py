import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from worker.pncp_replay import SCHEMA, checked_records, load_once, replay
from worker.surface import normalize_pncp


def sample_record(serial):
    return {
        "numeroControlePNCP": f"00000000000000-1-{serial:06d}/2026",
        "dataPublicacaoPncp": "2026-12-01T12:00:00",
        "unidadeOrgao": {"ufSigla": "GO", "codigoIbge": 5208707},
        "objetoCompra": "Marcador sintético que não deve ser exportado",
    }


class PncpReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.raw = Path(tmp) / "raw.json"
        self.snapshot = Path(tmp) / "snapshot.json"
        self.rows = [sample_record(1), sample_record(2)]
        self.prepare(self.rows)

    def prepare(self, rows):
        raw_bytes = json.dumps({"data": rows}).encode()
        self.raw.write_bytes(raw_bytes)
        self.digest = hashlib.sha256(raw_bytes).hexdigest()
        projection = normalize_pncp(self.raw)
        self.snapshot.write_text(json.dumps({"procurements": projection}), encoding="utf-8")

    def test_second_import_does_not_change_index(self):
        result = replay(self.raw, self.digest, self.snapshot)
        self.assertEqual((result["first_import_changes"], result["second_import_changes"]), (2, 0))
        self.assertEqual(result["editorial_review"], "pending_human")
        self.assertNotIn("Marcador sintético", json.dumps(result))

    def test_fails_on_wrong_hash(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            replay(self.raw, "0" * 64, self.snapshot)

    def test_fails_on_duplicate_ids(self):
        self.prepare([self.rows[0], self.rows[0]])
        with self.assertRaisesRegex(ValueError, "duplicado"):
            replay(self.raw, self.digest, self.snapshot)

    def test_fails_on_divergent_snapshot(self):
        snapshot = json.loads(self.snapshot.read_text())
        snapshot["procurements"][0]["municipality_ibge"] = "5200000"
        self.snapshot.write_text(json.dumps(snapshot))
        with self.assertRaisesRegex(ValueError, "índice divergente"):
            replay(self.raw, self.digest, self.snapshot)

    def test_conflicting_payload_rolls_back_the_batch(self):
        original = checked_records(normalize_pncp(self.raw))
        changed = {key: dict(record) for key, record in original.items()}
        changed["00000000000000-1-000002/2026"]["title"] = "Título divergente"
        extra = dict(changed["00000000000000-1-000001/2026"], id="00000000000000-1-000000/2026")
        changed[extra["id"]] = extra
        with closing(sqlite3.connect(":memory:")) as con:
            con.executescript(SCHEMA.read_text(encoding="utf-8"))
            load_once(con, original)
            with self.assertRaisesRegex(ValueError, "preexistente divergente"):
                load_once(con, changed)
            result = con.execute("SELECT id FROM records ORDER BY id").fetchall()
            self.assertEqual([row[0] for row in result], sorted(original))

    def test_cli_does_not_expose_private_paths(self):
        missing = self.raw.with_name("arquivo-privado-inexistente.json")
        completed = subprocess.run(
            [sys.executable, "-m", "worker.pncp_replay", "--raw", str(missing),
             "--expected-sha256", self.digest],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("não foi possível ler", completed.stderr)
        self.assertNotIn(str(missing), completed.stderr)
        self.assertEqual(completed.stdout, "")
