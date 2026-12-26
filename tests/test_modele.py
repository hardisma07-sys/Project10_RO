"""Tests de non-régression du modèle Make-or-Buy."""

import unittest

import data as D
import modele as M
import crise_IA as CIA


class TestModele(unittest.TestCase):
    """Vérifie les dimensions et les résultats de référence."""

    def setUp(self):
        D.verifier_donnees(strict=True)
        self.cons = M.construire_contraintes()
        self.sol = M.resoudre(M.cout_objectif(), self.cons)
        self.assertIsNotNone(self.sol)

    def test_structure(self):
        self.assertEqual(len(M.ALL_VARS), 40)
        self.assertEqual(len(M.construire_contraintes()), 41)

    def test_nominal_q2_q3(self):
        sol = self.sol
        nb_st = sum(sol["val"][("s", i)] for i in D.COMPOSANTS)
        self.assertAlmostEqual(sol["obj"], 68501.39, delta=1e-2)
        self.assertAlmostEqual(nb_st, 0.0, delta=1e-6)
        self.assertAlmostEqual(
            sol["duals"]["cap_max[IA]"],
            -1.8258,
            delta=1e-4,
        )
        self.assertAlmostEqual(
            sol["duals"]["cap_min[Plateforme]"],
            6.1795,
            delta=1e-4,
        )

    def test_crise_ia_q4(self):
        for crise in (
            CIA.crise_cap(self.cons, "IA", 0.85),
            CIA.crise_cap_prop(self.cons, "IA", 0.85),
        ):
            result = CIA.scenario_crise_capacite(crise)
            self.assertIsNotNone(result)
            self.assertAlmostEqual(result["Z"], 68645.04, delta=1e-2)
            self.assertAlmostEqual(result["nb_st"], 0.0, delta=1e-6)
            nominal_duals = M.resoudre(M.cout_objectif(), crise)["duals"]
            self.assertAlmostEqual(nominal_duals["cap_max[IA]"], -1.9420, delta=1e-4)
            self.assertAlmostEqual(nominal_duals["cap_max[Donnees]"], -0.1993, delta=1e-4)

    def test_sensibilite_q5(self):
        avant = M.scenario_hausse_st(self.cons, 0.0)
        apres = M.scenario_hausse_st(self.cons, 0.10)
        self.assertIsNotNone(avant)
        self.assertIsNotNone(apres)
        self.assertTrue(M.meme_decision(avant, apres))

        seuil = M.seuil_basculement(self.cons)
        self.assertAlmostEqual(seuil, -0.0395, delta=0.002)


if __name__ == "__main__":
    unittest.main()
