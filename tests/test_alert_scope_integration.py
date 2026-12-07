import json
import tempfile
import unittest
from dataclasses import fields
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts import build_dashboard, idap_daily_maps as collector
from scripts.alert_scope import NATIONAL_SENDER, STATE_SENDER


def record(identifier, sender, area_desc):
    values = {field.name: None for field in fields(collector.AlertRecord)}
    values.update(
        identifier=identifier,
        entry_id=identifier,
        senderName=sender,
        sent="2026-12-07T10:00:00-03:00",
        onset="2026-12-07T10:00:00-03:00",
        expires="2026-12-07T13:00:00-03:00",
        nivel="Médio",
        event="Chuvas Intensas",
        areaDesc=area_desc,
        polygon_points=0,
        has_geocode=False,
    )
    return collector.AlertRecord(**values)


class AlertScopeIntegrationTests(unittest.TestCase):
    def test_history_keeps_same_identifier_from_distinct_emitters(self):
        state = record("same-id", STATE_SENDER, "Serra/ES")
        national = record("same-id", NATIONAL_SENDER, "Serra/ES")

        merged, added = collector._merge_history([state], [national])

        self.assertEqual(added, 1)
        self.assertEqual({item.senderName for item in merged}, {STATE_SENDER, NATIONAL_SENDER})

    def test_dashboard_includes_only_eligible_emitters(self):
        now = "2026-12-07T11:00:00-03:00"
        alerts = [
            {"identifier": "state", "senderName": STATE_SENDER, "areaDesc": "Serra/ES",
             "sent": now, "onset": now, "expires": "2026-12-07T14:00:00-03:00",
             "event": "Chuvas Intensas", "nivel": "Médio"},
            {"identifier": "national-es", "senderName": NATIONAL_SENDER, "areaDesc": "Serra/ES",
             "sent": now, "onset": now, "expires": "2026-12-07T14:00:00-03:00",
             "event": "Chuvas Intensas", "nivel": "Médio"},
            {"identifier": "national-mg", "senderName": NATIONAL_SENDER, "areaDesc": "Serra/MG",
             "sent": now, "onset": now, "expires": "2026-12-07T14:00:00-03:00",
             "event": "Chuvas Intensas", "nivel": "Médio"},
            {"identifier": "other", "senderName": "Defesa Civil Municipal",
             "areaDesc": "Serra/ES", "sent": now, "onset": now,
             "expires": "2026-12-07T14:00:00-03:00", "event": "Chuvas Intensas", "nivel": "Médio"},
        ]

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            history = root / "history.json"
            municipalities = root / "municipalities.json"
            history.write_text(json.dumps(alerts), encoding="utf-8")
            municipalities.write_text(json.dumps({"type": "FeatureCollection", "features": []}), encoding="utf-8")
            with patch.dict("os.environ", {"NOW_OVERRIDE": now}):
                result = build_dashboard.build_dashboard(history, 24, municipalities, STATE_SENDER)

        self.assertEqual(result["cards"]["ultimas24h"], 2)
        self.assertEqual(
            {item["senderName"] for item in result["all_alerts"]},
            {STATE_SENDER, NATIONAL_SENDER},
        )


if __name__ == "__main__":
    unittest.main()
