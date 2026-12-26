.DEFAULT_GOAL := help
DOCSMITH := uv run .docsmith/engine/docsmith.py

.PHONY: help setup validate score docs-render docs-build docs-serve precommit clean test test-flow test-myhooks test-install

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-13s\033[0m %s\n", $$1, $$2}'

setup:  ## Idempotent full bootstrap (uv, docs venv + deps, pre-commit hooks)
	@bash .docsmith/setup.sh

validate:  ## Validate documentation (fails on errors)
	@$(DOCSMITH) validate

score:  ## Score documentation freshness and update state
	@$(DOCSMITH) score --all --update-state

docs-render:  ## Regenerate the mkdocs config + nav from the docs tree
	@$(DOCSMITH) collect render

docs-build:  ## Build the static doc site (run 'make setup' first)
	@$(DOCSMITH) collect build

docs-serve:  ## Serve the doc site with live reload (run 'make setup' first)
	@$(DOCSMITH) collect serve

precommit:  ## Run all pre-commit hooks across the repo
	@pre-commit run --all-files

clean:  ## Remove the built site output
	@rm -rf .docsmith/site/site

.PHONY: verify-flow-agents
verify-flow-agents:  ## Verify the Claude and Codex Flow agent pairs
	@uv run plugins/flow/scripts/verify_agents.py
	@uv run --with 'PyYAML>=6,<7' python -B plugins/flow/scripts/test_verify_agents.py

test: verify-flow-agents test-flow test-myhooks test-install  ## Run every test suite

test-flow:  ## Run the docsmith pytest suite (flow plugin)
	@bash plugins/flow/skills/docs/scripts/run_tests.sh

test-myhooks:  ## Run the myhooks rule tests (pytest)
	@cd plugins/myhooks/hooks && uv run --with pytest --with ruff python -m pytest tests/

test-install:  ## Run the install.sh end-to-end tests (pytest)
	@uv run --with pytest python -m pytest tests/install
