"""
Systeme d'alertes a trois moteurs.

Un seul moteur ne suffit pas. Les seuils metier attrapent ce que les equipes
savent deja reconnaitre et savent expliquer. Le z-score attrape ce que
personne n'avait anticipe. Le modele attrape ce qu'aucun capteur isole ne
montre. Les trois se completent, et chacun dit d'ou vient son alerte, parce
qu'une alerte dont on ignore l'origine finit ignoree.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml

RACINE = Path(__file__).resolve().parents[1]
CHEMIN_REGLES = RACINE / "configs" / "regles_alertes.yaml"


def charger_regles(chemin: Path | str | None = None) -> dict[str, Any]:
    chemin = Path(chemin) if chemin else CHEMIN_REGLES
    with open(chemin, encoding="utf-8") as f:
        return yaml.safe_load(f)


@dataclass
class Alerte:
    code: str
    priorite: str
    moteur: str
    message: str
    valeur: float
    seuil: float
    usine: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def priorite_du_code(code: str, regles: dict[str, Any]) -> str:
    return regles.get("codes", {}).get(code, "P3")


def _alerte(code, moteur, message, valeur, seuil, regles, usine=None) -> Alerte:
    return Alerte(
        code=code,
        priorite=priorite_du_code(code, regles),
        moteur=moteur,
        message=message,
        valeur=round(float(valeur), 3),
        seuil=float(seuil),
        usine=usine,
    )


def moteur_seuils(mesures: dict[str, float], regles: dict[str, Any],
                  usine: str | None = None) -> list[Alerte]:
    """Depassement direct d'un seuil defini avec les equipes."""
    s = regles["seuils_metier"]
    alertes: list[Alerte] = []

    usure = mesures.get("tool_wear_min")
    if usure is not None and usure > s["tool_wear_max_min"]:
        alertes.append(_alerte(
            "tool_wear_eleve", "seuils",
            f"Usure outil a {usure:.0f} min, au-dela du seuil de remplacement",
            usure, s["tool_wear_max_min"], regles, usine))

    temp = mesures.get("process_temperature_k")
    if temp is not None and temp > s["temp_process_max_k"]:
        alertes.append(_alerte(
            "temp_process_max", "seuils",
            f"Temperature process a {temp:.1f} K",
            temp, s["temp_process_max_k"], regles, usine))

    couple = mesures.get("torque_nm")
    if couple is not None and couple > s["torque_max_nm"]:
        alertes.append(_alerte(
            "anomalie_couple", "seuils",
            f"Couple a {couple:.1f} Nm, hors plage nominale",
            couple, s["torque_max_nm"], regles, usine))

    return alertes


def moteur_statistique(zscores: dict[str, float], regles: dict[str, Any],
                       usine: str | None = None) -> list[Alerte]:
    """Ecart a la distribution historique, pour ce qu'aucun seuil n'anticipe."""
    limite = regles["statistique"]["zscore_abs_max"]
    return [
        _alerte("anomalie_couple", "statistique",
                f"{variable} s'ecarte de {z:.1f} ecarts-types de l'historique",
                abs(z), limite, regles, usine)
        for variable, z in zscores.items()
        if abs(z) > limite
    ]


def moteur_modele(probabilite: float, regles: dict[str, Any],
                  usine: str | None = None) -> list[Alerte]:
    """Score du modele, en deux paliers."""
    m = regles["modele"]
    if probabilite >= m["seuil_p1"]:
        return [_alerte("ml_risque_critique", "modele",
                        f"Probabilite de panne a {probabilite:.0%}, intervention immediate",
                        probabilite, m["seuil_p1"], regles, usine)]
    if probabilite >= m["seuil_p2"]:
        return [_alerte("ml_risque_eleve", "modele",
                        f"Probabilite de panne a {probabilite:.0%}, a planifier",
                        probabilite, m["seuil_p2"], regles, usine)]
    return []


def evaluer(mesures: dict[str, float], probabilite: float,
            zscores: dict[str, float] | None = None,
            regles: dict[str, Any] | None = None,
            usine: str | None = None) -> list[Alerte]:
    """Passe une piece dans les trois moteurs, du plus prioritaire au moins."""
    regles = regles or charger_regles()
    alertes = (
        moteur_seuils(mesures, regles, usine)
        + moteur_statistique(zscores or {}, regles, usine)
        + moteur_modele(probabilite, regles, usine)
    )
    ordre = {"P1": 0, "P2": 1, "P3": 2}
    return sorted(alertes, key=lambda a: ordre.get(a.priorite, 9))
