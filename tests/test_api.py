"""Tests d'integration de l'API (plan de test, I-01 a I-04)."""
import pytest

from api import scoring

pytestmark = pytest.mark.skipif(
    not scoring.modele_disponible(),
    reason="modele absent : lancer python scripts/pipeline.py",
)


def test_i01_health(client):
    reponse = client.get("/health")
    assert reponse.status_code == 200
    assert reponse.json()["status"] == "ok"


def test_i02_config_expose_les_seuils(client):
    corps = client.get("/config").json()
    assert corps["nombre_features"] > 0
    assert corps["seuils_modele"]["seuil_p1"] > corps["seuils_modele"]["seuil_p2"]


def test_i03_hors_domaine_rejete(client, piece_valide):
    assert client.post("/predict", json={**piece_valide, "torque_nm": -5}).status_code == 422
    assert client.post("/predict", json={**piece_valide, "type_produit": "Z"}).status_code == 422
    assert client.post("/predict", json={**piece_valide, "usine": "IT-99"}).status_code == 422


def test_i04_champ_manquant_rejete(client, piece_valide):
    incomplete = {k: v for k, v in piece_valide.items() if k != "torque_nm"}
    assert client.post("/predict", json=incomplete).status_code == 422


def test_predict_retourne_une_probabilite(client, piece_valide):
    corps = client.post("/predict", json=piece_valide).json()
    assert 0.0 <= corps["probabilite_panne"] <= 1.0
    assert corps["usine"] == "FR-01"


def test_predict_batch(client, piece_valide):
    lot = {"pieces": [piece_valide, {**piece_valide, "tool_wear_min": 5, "torque_nm": 30}]}
    corps = client.post("/predict/batch", json=lot).json()
    assert corps["nombre"] == 2
    assert len(corps["predictions"]) == 2


def test_batch_vide_rejete(client):
    assert client.post("/predict/batch", json={"pieces": []}).status_code == 422


def test_usure_elevee_leve_une_alerte(client, piece_valide):
    corps = client.post("/predict", json={**piece_valide, "tool_wear_min": 230}).json()
    assert any(a["code"] == "tool_wear_eleve" for a in corps["alertes"])


def test_couple_trop_bas_vu_par_le_seul_zscore(client, piece_valide):
    """A 5 Nm, aucun seuil ne reagit : seul le z-score voit l'anomalie."""
    piece = {**piece_valide, "tool_wear_min": 50, "torque_nm": 5}
    moteurs = {a["moteur"] for a in client.post("/predict", json=piece).json()["alertes"]}
    assert "statistique" in moteurs
    assert "seuils" not in moteurs
