.PHONY: all dev test typecheck lint build install-plugin plugins-build plugins-check plugins-pack clean help

# Default target
all: test

help:
	@echo "AGYOS Unified Makefile"
	@echo "======================="
	@echo "make dev            - Build static frontend and serve locally on port 8000"
	@echo "make test           - Run validation tests across plugins and scripts"
	@echo "make typecheck      - Run Python bytecode compile check and JS syntax check"
	@echo "make lint           - Run git hygiene and syntax checks"
	@echo "make build          - Build static frontend bundle into frontend/"
	@echo "make plugins-build  - Generate all universal coding-agent plugins & marketplace catalogs"
	@echo "make plugins-check  - Verify zero drift, archive parity, and validate all 14 plugins"
	@echo "make plugins-pack   - Package plugins into deterministic zip archives under dist/plugins/"
	@echo "make install-plugin - Non-destructively install AGYOS core plugin for detected agent CLI"
	@echo "make clean          - Remove temporary caches and build artifacts"

dev: build
	@echo "Serving AGYOS static frontend from frontend/ on http://127.0.0.1:8000..."
	uv run python -m http.server 8000 --directory frontend

test: plugins-check
	@echo "Running AGYOS plugin tests..."
	node --test plugins/agyos/tests/test_mcp.cjs
	uv run python -m unittest plugins/agyos/tests/test_guard.py -v

typecheck:
	@echo "Checking Python and JS syntax..."
	uv run python -m compileall plugins/agyos/kernel scripts
	node --check frontend/site.js
	node --check plugins/agyos/mcp/agyos-mcp.cjs
	node --check plugins/agyos-browser/mcp/obscura-server.cjs

lint:
	@echo "Linting repository hygiene..."
	@git diff --check
	node --check frontend/site.js

build:
	@echo "Building AGYOS static frontend into frontend/..."
	uv run --with mistune python scripts/build_docs_site.py --out frontend --base /

plugins-build:
	uv run --with pyyaml python scripts/build_plugins.py

plugins-check:
	uv run --with pyyaml python scripts/build_plugins.py --check --verify-archive
	uv run python scripts/validate_plugins.py

plugins-pack: plugins-check
	@mkdir -p dist/plugins
	@for d in plugins/*; do name="$$(basename "$$d")"; (cd plugins && zip -qr "../dist/plugins/$$name.zip" "$$name" -x "*/tests/*" "*/__pycache__/*"); done
	@echo "Packed plugins into dist/plugins/"

install-plugin:
	bash scripts/install-plugin.sh --host auto --packs core

clean:
	@echo "Cleaning transient build caches..."
	rm -rf frontend/docs frontend/catalog frontend/assets frontend/index.html frontend/search-index.json frontend/content-inventory.json frontend/sitemap.xml frontend/robots.txt frontend/.nojekyll .pytest_cache .ruff_cache htmlcov dist
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
