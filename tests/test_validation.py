import os
import unittest
from unittest import mock

from pipeline import sources
from pipeline.validation import valider

PROMOS = [{"id": 1, "promo": 2026, "nom": "A"}, {"id": 2, "promo": 2027, "nom": "B"}, {"id": 3, "promo": 2028, "nom": "C"}]


def pers(id, prenom, promo, parrain=None, nom="Test"):
    return {"id": id, "prenom": prenom, "nom": nom, "promo": promo, "parrain": parrain}


class TestValidation(unittest.TestCase):
    def test_donnees_saines(self):
        erreurs, avert = valider(PROMOS, [pers(1, "Anne", 2026), pers(2, "Bob", 2027, 1), pers(3, "Cleo", 2028, 2)])
        self.assertEqual(erreurs, [])
        self.assertEqual(avert, [])

    def test_cycle(self):
        erreurs, _ = valider(PROMOS, [pers(1, "Anne", 2026, 2), pers(2, "Bob", 2027, 1)])
        self.assertTrue(any(e.startswith("Cycle") for e in erreurs))

    def test_parrain_inconnu_et_texte(self):
        erreurs, _ = valider(PROMOS, [pers(1, "Anne", 2026, 99), pers(2, "Bob", 2027, "Jean Dupont (2026)")])
        self.assertEqual(sum("Parrain non reconnu" in e for e in erreurs), 2)

    def test_doublon_insensible_aux_accents(self):
        erreurs, _ = valider(PROMOS, [pers(1, "Clément", 2026), pers(2, "clement", 2026)])
        self.assertTrue(any("Doublon" in e for e in erreurs))

    def test_doublon_ligature(self):
        erreurs, _ = valider(PROMOS, [pers(1, "Lœtitia", 2026), pers(2, "Loetitia", 2026)])
        self.assertTrue(any("Doublon" in e for e in erreurs))

    def test_promo_vide_ou_aberrante(self):
        for promo in (0, None, 20229):
            erreurs, _ = valider(PROMOS + [{"id": 4, "promo": promo, "nom": ""}], [pers(1, "Anne", 2026)])
            self.assertTrue(any("Promo invalide" in e for e in erreurs), promo)

    def test_aucune_personne(self):
        """Une table Personnes vide ne doit pas remplacer le site par un arbre vide."""
        erreurs, _ = valider(PROMOS, [])
        self.assertTrue(any("Aucune personne" in e for e in erreurs))

    def test_homonymes_de_promos_differentes(self):
        erreurs, _ = valider(PROMOS, [pers(1, "Manon", 2026), pers(2, "Manon", 2027)])
        self.assertEqual(erreurs, [])

    def test_parrain_plus_jeune(self):
        erreurs, _ = valider(PROMOS, [pers(1, "Anne", 2027, 2), pers(2, "Bob", 2027)])
        self.assertTrue(any("pas plus ancien" in e for e in erreurs))

    def test_ecart_et_trop_de_fillots(self):
        ps = [pers(1, "Anne", 2026)] + [pers(i, f"F{i}", 2027, 1) for i in range(2, 6)] + [pers(9, "Z", 2028, 1)]
        erreurs, avert = valider(PROMOS, ps)
        self.assertEqual(erreurs, [])
        self.assertTrue(any("5 fillots" in a for a in avert))
        self.assertTrue(any("Écart de 2 ans" in a for a in avert))

    def test_redoublant(self):
        ps = [pers(1, "Anne", 2026), pers(2, "Bob", 2028, 1)]
        _, avert = valider(PROMOS, ps)
        self.assertTrue(any("Écart de 2 ans" in a for a in avert))
        ps[0]["redoublant"] = True
        _, avert = valider(PROMOS, ps)
        self.assertFalse(any("Écart" in a for a in avert))

    def test_promo_inconnue(self):
        erreurs, _ = valider(PROMOS, [pers(1, "Anne", 2030)])
        self.assertTrue(any("Promo inconnue" in e for e in erreurs))

    def test_rapport_public_sans_nom(self):
        """Le rapport de GitHub Actions est public : aucun nom ne doit y figurer."""
        ps = [pers(1, "Anne", 2026), pers(2, "Anne", 2026), pers(3, "Bob", 2027, "Jean Dupont (2026)"),
              pers(4, "Cleo", 2028, 1, nom=""), pers(5, "Zoe", "Durand")]
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}):
            texte = "\n".join(sum(valider(PROMOS, ps), []))
        self.assertIn("ligne 3", texte)
        for nom in ("Anne", "Bob", "Cleo", "Dupont", "Zoe", "Durand", "Test"):
            self.assertNotIn(nom, texte)

    def test_exemple_valide(self):
        """Les données fictives d'exemple passent la validation."""
        erreurs, _ = valider(*sources.lire_csv())
        self.assertEqual(erreurs, [])


if __name__ == "__main__":
    unittest.main()
