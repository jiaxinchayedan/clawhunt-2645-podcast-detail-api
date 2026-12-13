PY ?= python
DATABASE_URL ?= postgresql+psycopg://podcast:podcast@localhost:5432/podcast
ARTIFACTS ?= .artifacts

.PHONY: dev db migrate seed test check openapi clean

db:
	docker compose up -d db

migrate:
	DATABASE_URL=$(DATABASE_URL) alembic upgrade head

seed:
	DATABASE_URL=$(DATABASE_URL) $(PY) scripts/seed.py

dev: db migrate seed
	DATABASE_URL=$(DATABASE_URL) uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

test:
	mkdir -p $(ARTIFACTS)
	$(PY) -m pytest --junitxml=$(ARTIFACTS)/junit.xml | tee $(ARTIFACTS)/test.log
	$(PY) scripts/check_junit.py $(ARTIFACTS)/junit.xml

openapi:
	$(PY) scripts/export_openapi.py

check: test openapi
	$(PY) scripts/check_openapi.py

clean:
	rm -rf $(ARTIFACTS)
