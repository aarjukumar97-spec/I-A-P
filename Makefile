.PHONY: install dev api web test lint build

install:
	python -m pip install -e 'backend[dev]'
	cd frontend && npm ci

api:
	uvicorn app.main:app --app-dir backend --reload

web:
	cd frontend && npm run dev

test:
	cd backend && pytest
	cd frontend && npm test

lint:
	cd backend && ruff check app tests && ruff format --check app tests && mypy app
	cd frontend && npm run lint

build:
	docker build -t image-annotation-platform .

