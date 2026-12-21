"""Offline reproducibility gate for an archived public PNCP batch."""

import argparse
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from .surface import ROOT, SNAPSHOT, norm, normalize_pncp


SCHEMA = ROOT / "deploy/cloudflare/schema.sql"
COMPARABLE = ("scope", "municipality_ibge", "publication_date", "raw_sha256")
SEARCH_FIELDS = ("id", "title", "scope", "topic", "state", "access", "limits")
INSERT = """
    INSERT INTO records(resource,id,scope,topic,state,source,search,payload)
    VALUES (?,?,?,?,?,?,?,?)
    ON CONFLICT(resource,id) DO NOTHING
"""


def checked_records(items):
    """Index one batch by unique ID and require its public provenance fields."""
    if not isinstance(items, list) or not items:
        raise ValueError("lote sem registros comparáveis")
    indexed = {}
    for item in items:
        if not isinstance(item, dict) or not all(item.get(key) for key in ("id", *COMPARABLE)):
            raise ValueError("registro sem identidade ou proveniência completa")
        if not re.fullmatch(r"[A-Z]{2}", item["scope"]):
            raise ValueError("UF do lote não determinada")
        if item["id"] in indexed:
            raise ValueError("identificador duplicado dentro do lote")
        indexed[item["id"]] = item
    return indexed


def catalog_projection(indexed):
    return {
        ident: {key: indexed[ident][key] for key in COMPARABLE}
        for ident in sorted(indexed)
    }


def load_once(connection, indexed):
    """Insert a batch atomically. Same ID with different payload needs review."""
    before = connection.total_changes
    with connection:
        for ident, record in sorted(indexed.items()):
            payload = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            existent = connection.execute(
                "SELECT payload FROM records WHERE resource=? AND id=?", ("procurements", ident)
            ).fetchone()
            if existent is not None and existent[0] != payload:
                raise ValueError("registro preexistente divergente; revisão necessária")
            searchable = norm(" ".join(str(record.get(key, "")) for key in SEARCH_FIELDS))
            connection.execute(INSERT, (
                "procurements", ident, record["scope"], record["topic"], record["state"],
                "pncp", searchable, payload,
            ))
    return connection.total_changes - before


def replay(raw_path, expected_sha256, snapshot_path=SNAPSHOT):
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("SHA-256 esperado deve ter 64 caracteres hexadecimais minúsculos")
    if raw_path.resolve().is_relative_to(ROOT):
        raise ValueError("arquivo bruto deve ficar fora da árvore pública")
    records = checked_records(normalize_pncp(raw_path))
    if any(record["raw_sha256"] != expected_sha256 for record in records.values()):
        raise ValueError("SHA-256 do bruto divergente do checkpoint")
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    if not isinstance(snapshot, dict):
        raise ValueError("snapshot sem estrutura de catálogo")
    expected = checked_records(snapshot.get("procurements"))
    projection = catalog_projection(records)
    if projection != catalog_projection(expected):
        raise ValueError("índice divergente em IDs, UF, município, data ou SHA-256")

    with closing(sqlite3.connect(":memory:")) as connection:
        connection.executescript(SCHEMA.read_text(encoding="utf-8"))
        first = load_once(connection, records)
        original = connection.execute(
            "SELECT id, payload FROM records WHERE resource='procurements' ORDER BY id"
        ).fetchall()
        second = load_once(connection, records)
        repeated = connection.execute(
            "SELECT id, payload FROM records WHERE resource='procurements' ORDER BY id"
        ).fetchall()
    if first != len(records) or second != 0 or original != repeated:
        raise ValueError("reimportação alterou o índice")

    return {
        "schema": "surface.pncp_replay.v1",
        "raw_sha256": expected_sha256,
        "unique_records": len(records),
        "fields_checked": ["id", *COMPARABLE],
        "first_import_changes": first,
        "second_import_changes": second,
        "checks": {
            "archived_hash_matches": True,
            "projection_matches_snapshot": True,
            "second_import_unchanged": True,
        },
        "editorial_review": "pending_human",
        "records": [{"id": ident, **fields} for ident, fields in projection.items()],
    }


def main():
    parser = argparse.ArgumentParser(description="Reproduz um lote PNCP em SQLite local efêmero")
    parser.add_argument("--raw", type=Path, required=True, help="Arquivo bruto fora do repositório")
    parser.add_argument("--expected-sha256", required=True, help="SHA-256 registrado no checkpoint")
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT, help="Snapshot de referência")
    args = parser.parse_args()
    try:
        report = replay(args.raw, args.expected_sha256, args.snapshot)
    except OSError:
        parser.exit(1, "Check PNCP falhou: não foi possível ler a entrada ou referência.\n")
    except sqlite3.Error:
        parser.exit(1, "Check PNCP falhou: operação SQLite não concluída.\n")
    except (json.JSONDecodeError, UnicodeError):
        parser.exit(1, "Check PNCP falhou: entrada ou referência não está em JSON UTF-8 válido.\n")
    except ValueError as exc:
        parser.exit(1, f"Check PNCP falhou: {exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
