.PHONY: up dev cargar test etl api capturas figuras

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

# Evidencias del informe (necesita la app en :8000 y Fuseki dev en 127.0.0.1:3030: make dev)
# Capturas en docs/informe/capturas/ y figuras en docs/informe/figuras/ (desde docs/informe/diagramas/*.svg)
capturas:
	node scripts/capturas.mjs

figuras:
	node scripts/capturas.mjs figuras
