.PHONY: up dev cargar test etl api capturas figuras informe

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

# Informe PDF (docs/informe/informe.md -> docs/informe/informe.pdf). Reproducible y sin red:
# pandoc inserta los fragmentos de código desde el repositorio (incluir.lua) y Chromium (playwright-core) imprime el PDF.
informe:
	pandoc docs/informe/informe.md -f markdown+smart -t html5 --standalone --lua-filter docs/informe/incluir.lua \
	  --css informe.css --metadata pagetitle="Pokédex semántica - Informe final" --wrap=none -o docs/informe/.informe.html
	node scripts/informe.mjs
	rm -f docs/informe/.informe.html
