.PHONY: all dev test typecheck lint build install install-plugin plugins-build plugins-check plugins-pack clean help

# Default target
all: test

help:
	@echo "AGYOS Unified Makefile"
	@echo "======================="
	@echo "make dev            - Build static frontend and serve locally on port 8000"
	@echo "make test           - Run fast validation tests across scripts and frontend"
	@echo "make typecheck      - Run Python bytecode compile check and JS syntax check"
	@echo "make lint           - Run git hygiene and syntax checks"
	@echo "make build          - Build static frontend bundle into frontend/"
	@echo "make plugins-build  - Generate all universal coding-agent plugins & marketplace catalogs"
	@echo "make plugins-check  - Verify zero drift and validate all plugins & catalogs"
	@echo "make plugins-pack   - Package plugins into deterministic zip archives under dist/plugins/"
	@echo "make install-plugin - Non-destructively install AGYOS core plugin for detected agent CLI"
	@echo "make install        - Legacy ~/.gemini full sync (deprecated; requires confirmation)"
	@echo "make clean          - Remove temporary caches and build artifacts"

dev: build
	@echo "Serving AGYOS static frontend from frontend/ on http://127.0.0.1:8000..."
	uv run python -m http.server 8000 --directory frontend

test:
	@echo "Running AGYOS tests..."
	cd gemini/antigravity-cli/builtin && uv run --with-requirements scripts/requirements.txt python -m unittest discover -s scripts/tests -v
	node --test gemini/antigravity-cli/builtin/scripts/tests/test_materialize_documents.mjs

typecheck:
	@echo "Checking Python and frontend syntax..."
	uv run python -m compileall gemini/antigravity-cli/builtin/agyos_decision gemini/antigravity-cli/builtin/scripts
	node --check frontend/site.js

lint:
	@echo "Linting repository hygiene..."
	@git diff --check
	node --check frontend/site.js

build:
	@echo "Building AGYOS static frontend into frontend/..."
	uv run --with mistune python gemini/antigravity-cli/builtin/scripts/build_docs_site.py --out frontend --base /

plugins-build:
	uv run --with pyyaml python scripts/build_plugins.py

plugins-check:
	uv run --with pyyaml python scripts/build_plugins.py --check
	uv run python scripts/validate_plugins.py

plugins-pack: plugins-check
	@mkdir -p dist/plugins
	@for d in plugins/*; do name="$$(basename "$$d")"; (cd plugins && zip -qr "../dist/plugins/$$name.zip" "$$name"); done
	@echo "Packed plugins into dist/plugins/"

install-plugin:
	bash scripts/install-plugin.sh --host auto --packs core

install:
	@echo "Installing AGYOS/gemini into ~/.gemini (legacy)..."
	bash gemini/antigravity-cli/builtin/scripts/install.sh --legacy-full-sync

clean:
	@echo "Cleaning transient build caches..."
	rm -rf frontend/docs frontend/catalog frontend/assets frontend/index.html frontend/search-index.json frontend/content-inventory.json frontend/sitemap.xml frontend/robots.txt frontend/.nojekyll .pytest_cache .ruff_cache htmlcov dist
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
