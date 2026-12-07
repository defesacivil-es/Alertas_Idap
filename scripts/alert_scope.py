"""Shared eligibility policy for IDAP alerts monitored in Espírito Santo."""

import re
import unicodedata

STATE_SENDER = "Defesa Civil Estadual do Espírito Santo"
NATIONAL_SENDER = "Defesa Civil Nacional"
MONITORED_SENDERS = (STATE_SENDER, NATIONAL_SENDER)


def normalize(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(text.casefold().split())


def is_es_alert(alert: dict) -> bool:
    if not isinstance(alert, dict):
        return False

    sender = normalize(alert.get("senderName"))
    if sender == normalize(STATE_SENDER):
        return True
    if sender != normalize(NATIONAL_SENDER):
        return False

    return bool(re.search(r"/\s*ES\b", str(alert.get("areaDesc") or ""), re.IGNORECASE))
