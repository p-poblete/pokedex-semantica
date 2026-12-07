.PHONY: up dev cargar test etl

up:
	docker compose up -d --build

dev:
	docker compose --profile dev up -d --build

cargar:
	docker compose run --rm cargador

test:
	.venv/bin/python -m pytest

etl:
	.venv/bin/python etl/pokeapi.py
	.venv/bin/python etl/wikidata.py
	.venv/bin/python etl/razonar.py
