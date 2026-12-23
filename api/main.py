"""
API de scoring MECHA.

Le modele n'a de valeur que s'il sort du notebook. Cette API est le point
d'entree par lequel une GMAO, un ERP ou le dashboard consomment la
prediction, sans rien savoir de XGBoost ni de pandas.

Lancement :
    uvicorn api.main:app --reload --port 8000
Documentation interactive :
    http://localhost:8000/docs
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException

from api import scoring
from api.schemas import (
    Configuration,
    Lot,
    Piece,
    Prediction,
    ReponseLot,
    Sante,
)
from mecha import __version__
from mecha.alertes import charger_regles, evaluer

app = FastAPI(
    title="MECHA - API de scoring",
    description=(
        "Probabilite de panne et alertes priorisees pour une piece produite "
        "sur machine CNC. Concue pour etre appelee par une GMAO ou un ERP en "
        "fin de cycle."
    ),
    version=__version__,
)

ORDRE_PRIORITE = {"P1": 0, "P2": 1, "P3": 2}


def _predire(pieces: list[dict]) -> list[Prediction]:
    try:
        probabilites = scoring.scorer(pieces)
    except scoring.ModeleIndisponible as erreur:
        raise HTTPException(status_code=503, detail=str(erreur)) from erreur

    regles = charger_regles()
    sorties = []
    for piece, probabilite in zip(pieces, probabilites, strict=True):
        alertes = evaluer(
            scoring.mesures_pour_alertes(piece),
            probabilite,
            zscores=scoring.zscores(piece),
            regles=regles,
            usine=piece["usine"],
        )
        priorite = min(
            (a.priorite for a in alertes),
            key=lambda p: ORDRE_PRIORITE.get(p, 9),
            default=None,
        )
        sorties.append(Prediction(
            probabilite_panne=round(probabilite, 4),
            priorite=priorite,
            alertes=[a.to_dict() for a in alertes],
            usine=piece["usine"],
        ))
    return sorties


@app.get("/health", response_model=Sante, tags=["technique"])
def health() -> Sante:
    """Sonde de vie, utilisee par le healthcheck Docker."""
    disponible = scoring.modele_disponible()
    nom = None
    if disponible:
        try:
            nom = scoring.charger()[1]["best_model"]
        except Exception:
            disponible = False
    return Sante(
        status="ok" if disponible else "degrade",
        modele_charge=disponible,
        modele=nom,
        version_api=app.version,
    )


@app.get("/config", response_model=Configuration, tags=["technique"])
def config() -> Configuration:
    """Ce que le service applique reellement : modele servi et seuils actifs."""
    try:
        _, info = scoring.charger()
    except scoring.ModeleIndisponible as erreur:
        raise HTTPException(status_code=503, detail=str(erreur)) from erreur
    regles = charger_regles()
    return Configuration(
        modele=info["best_model"],
        metriques=info["metrics"],
        nombre_features=len(info["features"]),
        seuils_modele=regles["modele"],
        seuils_metier=regles["seuils_metier"],
        rafraichissement_minutes=regles["rafraichissement_minutes"],
    )


@app.post("/predict", response_model=Prediction, tags=["scoring"])
def predict(piece: Piece) -> Prediction:
    """Score une piece et retourne les alertes qu'elle declenche."""
    return _predire([piece.model_dump()])[0]


@app.post("/predict/batch", response_model=ReponseLot, tags=["scoring"])
def predict_batch(lot: Lot) -> ReponseLot:
    """Score un lot en fin de cycle. C'est l'appel que fait une GMAO."""
    predictions = _predire([p.model_dump() for p in lot.pieces])
    return ReponseLot(
        predictions=predictions,
        nombre=len(predictions),
        alertes_p1=sum(1 for p in predictions if p.priorite == "P1"),
    )
