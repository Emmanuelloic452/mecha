"""
Rejoue toute la chaine, de la donnee brute au modele entraine.

Les notebooks restent le fil narratif du projet : c'est la qu'on voit le
raisonnement, les essais et les arbitrages. Ce script ne les double pas, il
les execute dans l'ordre. Une seule source de verite, et le depot se
reconstruit en une commande.

Usage :
    python scripts/pipeline.py              # chaine complete
    python scripts/pipeline.py --avec-exploration
    python scripts/pipeline.py --depuis 06
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

RACINE = Path(__file__).resolve().parents[1]
NOTEBOOKS = RACINE / "notebooks"

EXPLORATION = ["01_exploration_donnees", "01bis_tests_statistiques"]
CHAINE = [
    "02_ingestion_bronze",
    "03_qualite_donnees",
    "04_kpis_metiers",
    "05_entrepot_etoile",
    "06_feature_engineering",
    "07_machine_learning",
    "08_alertes",
]

ARTEFACTS = [
    "data/gold/mecha.duckdb",
    "data/gold/kpis_jour.parquet",
    "data/gold/kpis_heure.parquet",
    "data/gold/features.parquet",
    "data/gold/best_model.joblib",
    "data/gold/best_model_info.json",
    "data/gold/risques.parquet",
    "data/gold/alerts.parquet",
]


def executer(nom: str) -> float:
    import nbformat
    from nbclient import NotebookClient

    chemin = NOTEBOOKS / f"{nom}.ipynb"
    if not chemin.exists():
        raise FileNotFoundError(chemin)

    debut = time.perf_counter()
    nb = nbformat.read(chemin, as_version=4)
    client = NotebookClient(
        nb,
        timeout=1800,
        kernel_name="python3",
        resources={"metadata": {"path": str(NOTEBOOKS)}},
    )
    client.execute()
    return time.perf_counter() - debut


def main() -> int:
    parser = argparse.ArgumentParser(description="Pipeline MECHA")
    parser.add_argument("--avec-exploration", action="store_true",
                        help="execute aussi les notebooks d'exploration (plus long)")
    parser.add_argument("--depuis", default=None,
                        help="reprend a partir d'un numero de notebook, par ex. 06")
    args = parser.parse_args()

    sys.path.insert(0, str(RACINE))
    from scripts.generer_donnees import main as preparer_donnees
    preparer_donnees()
    print()

    etapes = (EXPLORATION if args.avec_exploration else []) + CHAINE
    if args.depuis:
        etapes = [e for e in etapes if e.split("_")[0] >= args.depuis]

    for i, nom in enumerate(etapes, 1):
        print(f"[{i}/{len(etapes)}] {nom} ...", end=" ", flush=True)
        try:
            duree = executer(nom)
        except Exception as erreur:
            print("ECHEC")
            print(f"\n  {type(erreur).__name__}: {str(erreur)[:800]}")
            return 1
        print(f"{duree:.1f}s")

    print("\nArtefacts :")
    manquants = 0
    for rel in ARTEFACTS:
        chemin = RACINE / rel
        if chemin.exists():
            print(f"  OK  {rel}  ({chemin.stat().st_size / 1024:.0f} Ko)")
        else:
            print(f"  --  {rel}  MANQUANT")
            manquants += 1
    return 1 if manquants else 0


if __name__ == "__main__":
    raise SystemExit(main())
