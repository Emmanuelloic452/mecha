# MECHA : Maintenance prédictive et pilotage industriel

MECHA est un groupe industriel qui usine des pièces mécaniques de précision sur
machines CNC, réparties entre la France et l'Espagne. Chaque site a son propre
tableur, sa propre définition du TRS et sa propre façon de constater les pannes :
une fois qu'elles sont arrivées. La direction voulait savoir si on pouvait
consolider tout ça et, surtout, voir venir les défaillances au lieu de les subir.

Ce dépôt est la réponse : toute la chaîne, de la donnée capteur brute jusqu'au
tableau de bord que regarde un responsable de site, avec un modèle prédictif au
milieu et une API pour que le reste du système d'information puisse s'en servir.

Périmètre : les usines FR-01 (Lyon) et ES-01 (Barcelone), 10 000 pièces.

---

## Démarrer

Avec Python 3.12 :

```bash
pip install -r requirements.txt
python scripts/pipeline.py          # ~1 min : reconstruit tout
streamlit run dashboards/Vue_Groupe.py
```

Le dashboard est sur http://localhost:8501.

L'API de scoring, séparément :

```bash
uvicorn api.main:app --port 8000    # doc interactive : http://localhost:8000/docs
```

Ou les trois services d'un coup :

```bash
docker compose -f docker/docker-compose.yml up --build
```

Les autres commandes sont dans le `Makefile`.

---

## Ce qu'il y a dedans

**La chaîne de données** suit une architecture en médaille. Le bronze garde la
donnée brute telle qu'elle arrive, pour pouvoir rejouer le pipeline sans
retourner à la source. Le silver est nettoyé puis validé par un schéma Pandera
(`mecha/schema.py`) : une seule valeur impossible arrête le pipeline. Le gold est
agrégé en modèle en étoile sous DuckDB, avec les KPI précalculés que le
dashboard consomme.

**Le modèle** est une classification binaire sur un problème très déséquilibré :
3,3 % de pannes. Un modèle qui ne prédit jamais rien atteindrait 96,7 %
d'exactitude tout en étant parfaitement inutile, donc la métrique retenue est la
PR-AUC et non l'exactitude. Trois familles comparées, de la régression
logistique au gradient boosting, avec suivi MLflow de chaque run.

**Le système d'alertes** a trois moteurs plutôt qu'un. Les seuils métier
attrapent ce que les équipes savent déjà reconnaître et savent expliquer à un
opérateur. Le z-score attrape ce que personne n'avait anticipé. Le modèle
attrape ce qu'aucun capteur isolé ne montre. Chaque alerte dit de quel moteur
elle vient, parce qu'une alerte dont on ignore l'origine finit ignorée.

**L'API** expose le modèle en REST. C'est le point par lequel une GMAO ou un ERP
appelle le scoring en fin de cycle et récupère, pour chaque pièce, une
probabilité et une priorité. Sans ça, le modèle reste dans un notebook.

---

## Résultats

Mesurés sur un jeu de test de 2 000 pièces, dont 66 pannes, par le notebook 07 :

| Modèle | PR-AUC | Précision | Rappel |
|---|---|---|---|
| Régression logistique | 0,414 | 0,160 | 0,818 |
| Random Forest | 0,762 | 0,815 | 0,667 |
| **XGBoost (retenu)** | **0,786** | 0,719 | 0,697 |

66 pannes, c'est peu : le score dépend beaucoup des pièces tirées pour le test. En
validation croisée sur les 10 000 pièces, la PR-AUC de XGBoost est de **0,792** en
moyenne, et va de 0,65 à 0,89 selon le pli.

Côté atelier, 76 % des alertes critiques du modèle sont justes, et elles signalent
74 % des pannes. Chaque pièce y est notée par un modèle qui ne l'a jamais vue.

Le rapport de soutenance annonçait une PR-AUC de 0,705. Il restait alors 70
pièces en double. Les retirer change le tirage du jeu de test, ce qui suffit à
déplacer le score : c'est une mesure plus propre, pas un meilleur modèle.

---

## Organisation

```
mecha/            noyau métier : features, moteurs d'alertes, contrôle et imputation
api/              service de scoring FastAPI
dashboards/       les cinq pages Streamlit, une par persona
notebooks/        le fil du raisonnement, de l'exploration aux alertes
scripts/          préparation des données et pipeline complet
configs/          règles et seuils d'alertes, éditables sans toucher au code
tests/            tests unitaires et d'intégration
docker/           image multi-stage et composition des trois services
reports/          rapports de qualité des données
```

Trois choix méritent une explication.

**Les features sont dans `mecha/features.py`, pas dans le notebook.**
L'entraînement et l'API appellent exactement la même fonction. C'est la seule
façon d'être sûr que la pièce scorée en production est préparée comme celles qui
ont servi à apprendre. Dupliquer cette logique, c'est créer un écart qui ne se
voit pas avant le jour où il coûte cher.

**Les seuils sont dans `configs/regles_alertes.yaml`, pas dans le code.**
Ils bougent après chaque campagne de calibrage avec la maintenance. Le
responsable maintenance doit pouvoir les changer sans ouvrir Python, et le
notebook comme l'API lisent le même fichier.

**Le pipeline exécute les notebooks, il ne les réécrit pas.** Les notebooks sont
le fil narratif du projet, c'est là qu'on voit les essais et les arbitrages.
`scripts/pipeline.py` les lance dans l'ordre. Une seule source de vérité, et le
dépôt se reconstruit en une commande.

---

## Tests

```bash
pytest -v
```

37 tests : préparation et contrôle des données, features, nettoyage, moteurs
d'alertes et contrat de l'API. La CI GitHub Actions enchaîne lint, entraînement, tests et
build de l'image à chaque push.

Un de ces tests mérite d'être signalé. L'imputation par médiane de groupe
(usine × gamme) laisse des valeurs manquantes quand un groupe ne contient aucune
valeur. Sur 10 000 lignes réparties entre deux usines, ça n'arrive jamais. Avec
une gamme rare, si. D'où le repli sur la médiane du site, et le test qui le vérifie.

---

## Les données

Le projet s'appuie sur le jeu **AI4I 2020 Predictive Maintenance Dataset**
(Stephan Matzka, UCI Machine Learning Repository,
[doi:10.24432/C5HS5C](https://doi.org/10.24432/C5HS5C), licence CC BY 4.0). Ce
sont des données simulées. Le fichier officiel est dans
`data/raw/ai4i2020_uci.csv`, sans modification.

`scripts/generer_donnees.py` y ajoute huit défauts pour le faire ressembler à une
vraie remontée SCADA : valeurs manquantes, pièces en double, pics de couple, texte
dans les colonnes numériques, codes d'erreur, gammes mal saisies, capteur à zéro et
pannes déclarées à tort. Un pipeline qui ne tourne que sur des données parfaites ne
sert à rien.

Le fichier sali d'origine n'avait pas été archivé. Le script le recrée à l'octet
près : son empreinte MD5 est celle que DVC avait enregistrée pendant le projet
(`3e6b160c59373af47c5dbf9f5b7c9cdd`), et un test le vérifie.

La répartition entre les deux usines, les horaires et la dérive d'ES-01 (outils
plus usés, capteur de couple plus bruité) sont ajoutés ensuite par le notebook 02.

Les versions de `requirements.txt` sont figées, parce qu'elles changent le score.

---

## Limites assumées

- L'ingestion est en batch. Le temps réel (OPC-UA, MQTT) reste à concevoir.
- Le périmètre est de deux usines. Généraliser demandera de vérifier l'absence
  de dérive entre sites.
- Le monitoring de dérive du modèle en production n'est pas implémenté. C'est la
  première chose à ajouter avant une vraie mise en service.
- L'authentification et le chiffrement au repos relèvent de l'infrastructure
  cible, pas du PoC.
- L'intégration ERP/GMAO est conçue et documentée, exposée via l'API, mais pas
  développée dans un progiciel.

---

## À propos

Projet de Mastère Expert en Intelligence Artificielle (EPSI), mené en binôme
avec Romaric Tchoffo Sambo, sous le coaching de Tesnim Charrad.

Nous avons travaillé ensemble sur toute la chaîne. Nous ne nous sommes réparti les
sujets que pour le rapport et la soutenance : l'ingénierie des données et
l'outillage MLOps pour Romaric, la modélisation, les alertes, l'API et le dashboard
pour moi.

Emmanuel Loïc Anega
