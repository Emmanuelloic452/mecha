"""Tests sur les trois moteurs d'alertes."""
from mecha.alertes import charger_regles, evaluer, moteur_modele, moteur_seuils


def test_regles_chargees():
    regles = charger_regles()
    assert regles["modele"]["seuil_p1"] > regles["modele"]["seuil_p2"]
    assert set(regles["priorites"]) == {"P1", "P2", "P3"}


def test_modele_deux_paliers():
    regles = charger_regles()
    assert moteur_modele(0.10, regles) == []
    assert moteur_modele(0.45, regles)[0].priorite == "P2"
    assert moteur_modele(0.85, regles)[0].priorite == "P1"


def test_seuil_usure_declenche():
    regles = charger_regles()
    alertes = moteur_seuils({"tool_wear_min": 215}, regles)
    assert [a.code for a in alertes] == ["tool_wear_eleve"]


def test_sous_les_seuils_aucune_alerte():
    regles = charger_regles()
    assert evaluer({"tool_wear_min": 10, "process_temperature_k": 305,
                    "torque_nm": 35}, 0.02, regles=regles) == []


def test_alertes_triees_par_priorite():
    regles = charger_regles()
    alertes = evaluer({"tool_wear_min": 215, "process_temperature_k": 313,
                       "torque_nm": 70}, 0.92, regles=regles)
    priorites = [a.priorite for a in alertes]
    assert priorites == sorted(priorites)
    assert priorites[0] == "P1"


def test_chaque_alerte_nomme_son_moteur():
    regles = charger_regles()
    alertes = evaluer({"tool_wear_min": 215}, 0.92, {"couple": 4.1}, regles)
    assert {a.moteur for a in alertes} == {"seuils", "statistique", "modele"}
