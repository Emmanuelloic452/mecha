.PHONY: install pipeline api dashboard mlflow test lint docker clean

install:        ## Installe les dependances
	pip install -r requirements.txt && pip install pytest pytest-cov ruff

pipeline:       ## Rejoue toute la chaine, de la donnee brute au modele
	python scripts/pipeline.py

api:            ## Lance l'API de scoring sur le port 8000
	uvicorn api.main:app --reload --port 8000

dashboard:      ## Lance le dashboard sur le port 8501
	streamlit run dashboards/Vue_Groupe.py

mlflow:         ## Ouvre le suivi des experimentations
	mlflow ui --port 5000

test:           ## Joue la suite de tests
	pytest -v

lint:
	ruff check .

docker:         ## Lance les trois services en conteneurs
	docker compose -f docker/docker-compose.yml up --build

clean:
	rm -rf data/bronze/*.parquet data/silver/*.parquet data/gold/* mlruns .pytest_cache
