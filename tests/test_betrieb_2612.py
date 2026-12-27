import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import team, tryai_tricks as tricks


class Betrieb(unittest.TestCase):
    def test_vorher_keine_kopierbare_zeile(self):
        d = {"zeilen": ["Kino?", "Ich will einen Film.", "Drei Ideen.", "Jetzt genau eine.", "Beispiel", "Schluss"],
             "beats": [{}, {}, {}, {"art": "chat_gut"}, {}, {}]}
        k = {"trick": "Wähle genau eine Option."}
        tricks.zusatz_sprechen(d, k, {"sprache":"de"})
        self.assertIn(k["trick"], d["zeilen"][3])
        self.assertEqual(d["beats"][3]["art"], "prompt")
        self.assertEqual(d["beats"][4]["art"], "chat_gut")
        tricks.zusatz_sprechen(d, k, {"sprache":"de"})
        self.assertEqual(len(d["zeilen"]), 7)
        self.assertEqual(d["zeilen"][-1], "Schluss")

    def test_reserve_sperrt_bekanntes_und_zu_wenig_bilder(self):
        namen = list(team.ARCHIVRESERVE)
        with patch.object(team, "BISHER", [namen[0].lower()]), patch.object(team, "FAMILIEN_GESPERRT", set()), \
             patch.object(team.medien, "artikel_bilder", side_effect=[
                [{"url": str(i), "jahr": 1300} for i in range(10)],
                [{"url": str(i), "jahr": team.ARCHIVRESERVE[namen[3]]} for i in range(9)]
             ]) as bilder, patch.object(team, "ersatz_aus_artikel", side_effect=lambda n:n+": Quelle") as ersatz:
            self.assertEqual(team.archivreserve([namen[1].lower()], set()), namen[3]+": Quelle")
            self.assertEqual([x.args[0] for x in bilder.call_args_list], namen[2:4])
            ersatz.assert_called_once_with(namen[3])

    def test_nach_redaktion_andere_note_nur_fuer_neuen_text(self):
        d = {"zeilen": ["Neu"]}
        with patch.object(team, "kritiker_runde", return_value=(0,{},6.5)) as kritisch:
            self.assertEqual(team.endnote(d, ["Alt"], 9, "Q", "geschichte", {}), 6.5)
            self.assertEqual(team.endnote(d, ["Neu"], 7, "Q", "geschichte", {}), 7)
            kritisch.assert_called_once_with([d], "Q", "geschichte", {})

    def test_keine_eigenabnahme(self):
        with patch.object(team, "ROLLEN_LOG", [{"rolle":"Chefredakteur","model":"X"}]), \
             patch.object(team, "ruf", side_effect=lambda *a, **k: {"scores":[10]}):
            self.assertIsNone(team.endnote({"zeilen":["Neu"]}, ["Alt"], 5, "Q", "geschichte", {}))

if __name__ == "__main__":
    unittest.main()
