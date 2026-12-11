import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts.sheets_registry import HEADERS, TARGET_SENDER, save_pending, load_pending, row_values
from scripts.sync_alerts_sheets import SheetsClient, sync_pending, require_production

NOW = datetime(2026, 11, 17, 15, tzinfo=timezone.utc)


def alert(identifier="1", **fields):
    return dict(identifier=identifier, senderName=TARGET_SENDER, **fields)


class MemoryClient:
    def __init__(self, rows=None, fail=None):
        self.rows = [] if rows is None else rows
        self.fail = fail
        self.calls = 0

    def read_rows(self):
        return self.rows

    def initialize_headers(self):
        self.rows = [list(HEADERS)]

    def append_rows(self, rows):
        self.calls += 1
        if self.fail != "before":
            self.rows.extend(rows)
        if self.fail:
            raise TimeoutError("response lost")


class SyncTests(unittest.TestCase):
    def run_sync(self, client, records):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "queue.json"
            save_pending(path, records)
            result = sync_pending(client, path, NOW)
            return result, load_pending(path)

    def test_append_and_repeat_with_raw_formula_content(self):
        client = MemoryClient()
        records = [alert(description="=1+1", event="CHUVAS INTENSAS"), alert()]
        result, remaining = self.run_sync(client, records)
        self.assertEqual(result["inserted"], 1)
        self.assertEqual(remaining, [])
        self.assertEqual(client.rows[1][9], "=1+1")
        self.assertEqual(client.rows[1][5], "Chuvas Intensas")
        result, _ = self.run_sync(client, records)
        self.assertEqual(client.calls, 1)
        self.assertEqual(result["already_present"], 1)

    def test_timeout_after_write_is_reconciled_without_second_append(self):
        client = MemoryClient(fail="after")
        result, remaining = self.run_sync(client, [alert()])
        self.assertEqual(remaining, [])
        self.assertEqual(client.calls, 1)
        self.assertEqual(result["inserted"], 1)

    def test_timeout_before_write_retains_queue(self):
        result, remaining = self.run_sync(MemoryClient(fail="before"), [alert()])
        self.assertEqual(len(remaining), 1)
        self.assertEqual(result["status"], "pending")

    def test_schema_and_duplicate_keys_fail_closed(self):
        row = row_values(alert(), NOW)
        for rows in [[[], row], [["wrong"]], [list(HEADERS), row, row]]:
            with self.subTest(rows=rows):
                client = MemoryClient(rows)
                with self.assertRaises(ValueError):
                    self.run_sync(client, [alert("2")])
                self.assertEqual(client.calls, 0)

    def test_ignores_existing_rows_from_other_senders(self):
        national = row_values(alert("192115/2026"), NOW)
        national[7] = "Defesa Civil Nacional"
        existing = row_values(alert("state-existing"), NOW)
        client = MemoryClient([list(HEADERS), national, existing])

        result, remaining = self.run_sync(client, [alert("state-new")])

        self.assertEqual(result["inserted"], 1)
        self.assertEqual(result["already_present"], 0)
        self.assertEqual(remaining, [])
        self.assertEqual(len(client.rows), 4)

    def test_national_es_id_already_in_sheet_is_not_appended_again(self):
        national = alert("192115/2026", areaDesc="Guaçuí/ES")
        national["senderName"] = "Defesa Civil Nacional"
        existing = row_values(national, NOW)
        existing[7] = "Defesa Civil Nacional"
        client = MemoryClient([list(HEADERS), existing])

        result, remaining = self.run_sync(client, [national])

        self.assertEqual(result["already_present"], 1)
        self.assertEqual(result["inserted"], 0)
        self.assertEqual(remaining, [])
        self.assertEqual(len(client.rows), 2)

    def test_oversized_message_does_not_block_other_records(self):
        result, remaining = self.run_sync(MemoryClient(), [alert("big", description="a" * 50001), alert("small")])
        self.assertEqual(result["inserted"], 1)
        self.assertEqual(remaining[0]["identifier"], "big")
        self.assertEqual(result["status"], "pending")

    def test_no_credentials_on_nonproduction(self):
        with patch.dict(os.environ, {"GITHUB_REF": "refs/heads/development", "GITHUB_REPOSITORY": "defesacivil-es/Alertas_Idap"}):
            with self.assertRaises(ValueError):
                require_production()

    def test_extra_delivery_column_preserves_positions_and_deduplication(self):
        headers = [*HEADERS[:7], "Tipo de Envio", *HEADERS[7:]]
        existing = row_values(alert(), NOW)
        existing.insert(7, "SMS/WhatsApp")
        client = MemoryClient([headers, existing])
        result, remaining = self.run_sync(client, [alert(), alert("2", channel_list="Google")])
        self.assertEqual((result["inserted"], result["already_present"]), (1, 1))
        self.assertEqual(remaining, [])
        self.assertEqual(client.rows[1][7], "SMS/WhatsApp")
        self.assertEqual(client.rows[2][7:9], ["SMS/WhatsApp", TARGET_SENDER])
        self.assertEqual(len(client.rows[2]), 13)
        result, _ = self.run_sync(client, [alert("2", channel_list="Google")])
        self.assertEqual(result["inserted"], 0)
        self.assertEqual(client.calls, 1)

    def test_delivery_type_follows_user_approved_level_policy(self):
        headers = [*HEADERS[:7], "Tipo de Envio", *HEADERS[7:]]
        client = MemoryClient([headers])
        result, _ = self.run_sync(client, [alert("s", nivel="Severo"), alert("e", nivel="Extremo"), alert("m", nivel="Médio")])
        self.assertEqual(result["inserted"], 3)
        self.assertEqual([row[7] for row in client.rows[1:]], ["Cell Broadcast", "Cell Broadcast", "SMS/WhatsApp"])

    def test_reordered_columns_and_user_notes_do_not_break_sync(self):
        headers = ["Anotações", *reversed(HEADERS)]
        values = row_values(alert(), NOW)
        client = MemoryClient([headers, ["Preservar", *reversed(values)]])
        result, _ = self.run_sync(client, [alert(), alert("2", description="=1+1")])
        self.assertEqual(result["inserted"], 1)
        self.assertEqual(client.rows[1][0], "Preservar")
        self.assertEqual(client.rows[2][0], "")
        self.assertEqual(client.rows[2][headers.index("Mensagem")], "=1+1")
        self.assertEqual(client.rows[2][headers.index("Emissor")], TARGET_SENDER)

    def test_required_or_duplicate_headers_fail_without_dropping_queue(self):
        for headers in [list(HEADERS[:-1]), [*HEADERS, "emissor"], [*HEADERS, ""]]:
            client = MemoryClient([headers])
            with self.assertRaises(ValueError):
                self.run_sync(client, [alert()])
            self.assertEqual(client.calls, 0)

    def test_client_resolves_renamed_sheet_and_sends_raw(self):
        class Response:
            def __init__(self, payload): self.payload = payload
            def raise_for_status(self): pass
            def json(self): return self.payload
        class Session:
            def __init__(self): self.calls = []
            def request(self, method, url, **kwargs):
                self.calls.append((method, url, kwargs))
                if url.endswith("/book"):
                    return Response({"sheets": [{"properties": {"sheetId": 0, "title": "Nova aba",
                        "gridProperties": {"rowCount": 1001, "columnCount": 26}}}]})
                return Response({"values": []})
        session = Session()
        client = SheetsClient(session, "book", 0)
        self.assertEqual(client.read_rows(), [])
        self.assertEqual(len(session.calls), 3)
        client.append_rows([row_values(alert(), NOW)])
        params = session.calls[-1][2]["params"]
        self.assertEqual(params["valueInputOption"], "RAW")
        self.assertEqual(params["insertDataOption"], "INSERT_ROWS")
        self.assertIn("Nova%20aba", session.calls[-1][1])
        client.append_rows([["x"] * 13])
        self.assertIn("A%3AM:append", session.calls[-1][1])
