import unittest

from scripts.alert_scope import is_es_alert


class AlertScopeTests(unittest.TestCase):
    def test_accepts_state_emitter_without_area_hint(self):
        self.assertTrue(is_es_alert({
            "senderName": "Defesa Civil Estadual do Espírito Santo",
            "areaDesc": "Brasil",
        }))

    def test_accepts_national_emitter_with_es_area_suffix(self):
        for area_desc in ("Guarapari/ES", "ESPÍRITO SANTO/ES", "serra / es"):
            with self.subTest(area_desc=area_desc):
                self.assertTrue(is_es_alert({
                    "senderName": "Defesa Civil Nacional",
                    "areaDesc": area_desc,
                }))

    def test_rejects_national_emitter_without_es_area_suffix(self):
        for area_desc in ("Guarapari", "Guarapari/MG", "ES - Guarapari"):
            with self.subTest(area_desc=area_desc):
                self.assertFalse(is_es_alert({
                    "senderName": "Defesa Civil Nacional",
                    "areaDesc": area_desc,
                }))

    def test_rejects_other_emitters_even_when_area_is_es(self):
        self.assertFalse(is_es_alert({
            "senderName": "Defesa Civil Municipal de Guarapari",
            "areaDesc": "Guarapari/ES",
        }))


if __name__ == "__main__":
    unittest.main()
