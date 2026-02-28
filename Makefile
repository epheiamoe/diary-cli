# Makefile for Diary CLI

.PHONY: help install install-dev test lint clean build upload

help:
	@echo "Diary CLI - Available targets:"
	@echo "  install      - Install the package"
	@echo "  install-dev  - Install in development mode"
	@echo "  test         - Run tests"
	@echo "  lint         - Run linting"
	@echo "  clean        - Clean build artifacts"
	@echo "  build        - Build distribution packages"
	@echo "  upload       - Upload to PyPI"

install:
	pip install .

install-dev:
	pip install -e .
	pip install -r requirements-dev.txt

test:
	pytest tests/ -v --cov=diary --cov-report=term-missing

lint:
	flake8 diary/ tests/
	black --check diary/ tests/
	isort --check-only diary/ tests/

format:
	black diary/ tests/
	isort diary/ tests/

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build: clean
	python setup.py sdist bdist_wheel

upload: build
	twine upload dist/*
