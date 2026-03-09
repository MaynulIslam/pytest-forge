# pytest-forge Makefile
# Run `make help` to see all available targets.

.PHONY: install test test-integration test-all test-parallel report lint clean docker-up docker-down help

# ── Installation ──────────────────────────────────────────────────────────────

install:  ## Install the package and dev dependencies, then install Playwright browsers
	pip install -e ".[dev]"
	playwright install chromium

# ── Testing ───────────────────────────────────────────────────────────────────

test:  ## Run unit tests only
	pytest tests/unit -v --tb=short

test-integration:  ## Run integration tests only
	pytest tests/integration -v --tb=short

test-all:  ## Run the full test suite and generate an Allure report
	pytest tests/ -v --tb=short --alluredir=./allure-results

test-parallel:  ## Run all tests in parallel using pytest-xdist
	pytest tests/ -n auto -v --tb=short

# ── Reporting ─────────────────────────────────────────────────────────────────

report:  ## Open the Allure report in the browser (requires allure CLI)
	allure serve ./allure-results

# ── Code Quality ──────────────────────────────────────────────────────────────

lint:  ## Run black, flake8, and mypy
	black .
	flake8 . --max-line-length=88 --extend-ignore=E203,W503
	mypy pytest_forge/

format:  ## Auto-format code with black only
	black .

# ── Clean ─────────────────────────────────────────────────────────────────────

clean:  ## Remove build artefacts, caches, and generated reports
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache .mypy_cache build dist *.egg-info
	rm -rf allure-results reports screenshots
	rm -f .forge_retry_cache.json forge_metrics.json

# ── Docker ────────────────────────────────────────────────────────────────────

docker-up:  ## Start all services via docker-compose
	docker-compose -f docker/docker-compose.yml up -d

docker-down:  ## Stop and remove all docker-compose services
	docker-compose -f docker/docker-compose.yml down

docker-build:  ## Build the test-runner Docker image
	docker build -f docker/Dockerfile -t pytest-forge:latest .

# ── Help ──────────────────────────────────────────────────────────────────────

help:  ## Show this help message
	@echo ""
	@echo "pytest-forge — available make targets:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'
	@echo ""
