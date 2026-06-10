.PHONY: install test lint run build deploy auth clean

install:
	pip install -r requirements.txt

test:
	pytest tests/ -v --tb=short

lint:
	ruff check agent/ tests/

run:
	python -m agent

mail:
	python -m agent mail

cv:
	@read -p "Paste job description: " jd; python -m agent cv "$$jd"

search:
	@read -p "Search query: " q; python -m agent search "$$q"

auth:
	python -m agent auth

build:
	docker build -t personal-agent .

deploy:
	docker compose up -d --build

logs:
	docker compose logs -f agent

stop:
	docker compose down

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete
	rm -rf .pytest_cache
