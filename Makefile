export PYTHONPATH=src
export UV_CACHE_DIR=$(CURDIR)/build/uv
export UV_SYSTEM_CERTS=1
setup:
	uv venv --allow-existing --python 3.12
	uv pip sync --require-hashes requirements.lock
	tools/postgres.sh setup
	npm --prefix web ci --ignore-scripts --no-audit --no-fund --cache $(CURDIR)/build/npm
	npm --prefix web run build
	docker pull python@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
demo:
	tools/postgres.sh start $(CURDIR)/build/local
	.venv/bin/python -m delaycue bootstrap
	.venv/bin/python -m delaycue worker & w=$$!; trap 'kill $$w' EXIT; .venv/bin/python -m delaycue serve
gate-C%:
	bash tools/isolated C$*
contracts:
	.venv/bin/python tools/contracts.py
test-static:
	bash tools/isolated static
test-isolation:
	bash tools/isolated C02
test-memory:
	bash tools/isolated C04
test-knowledge:
	bash tools/isolated C05
setup-ai:
	uv pip sync --require-hashes requirements-ai.lock requirements-static.lock
models-prepare:
	.venv/bin/python tools/encoder.py
	.venv/bin/python tools/generator.py
test-retrieval:
	.venv/bin/python tools/encoder.py
	bash tools/isolated C07
demo-rag: models-prepare
	DELAYCUE_RAG=1 $(MAKE) demo
test-rag: models-prepare
	bash tools/isolated C08
evaluate: models-prepare
	bash tools/isolated C09
test-recovery: models-prepare
	bash tools/isolated C10
test-e2e:
	bash tools/isolated C11
verify-core: models-prepare
	bash tools/isolated C12
	.venv/bin/python tools/card.py
evidence: verify-core
	.venv/bin/python tools/evidence.py
.PHONY: test-static setup setup-ai demo demo-rag contracts models-prepare test-isolation test-memory test-knowledge test-retrieval test-rag test-recovery test-e2e evaluate verify-core evidence
