.PHONY: up dev cargar test etl api

up:
	docker compose up -d --build

dev:
	docker compose --profile dev up -d --build

cargar:
	docker compose run --rm cargador

# API en local (necesita Fuseki en 127.0.0.1:3030: make dev)
api:
	FUSEKI_URL=http://127.0.0.1:3030/pokedex .venv/bin/uvicorn api.main:app --reload --port 8000

test:
	.venv/bin/python -m pytest

etl:
	.venv/bin/python etl/pokeapi.py
	.venv/bin/python etl/wikidata.py
	.venv/bin/python etl/razonar.py
