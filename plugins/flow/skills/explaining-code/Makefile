# Targets for the explaining-code skill.
#
# The prose gate is a uv script, so its interpreter requirement and its
# dependencies travel inside scripts/check_prose.py (a PEP 723 block). There
# is no virtualenv and no install step: `uv run` reads the block and provides
# both. A plain `python3` of 3.11 or later runs the script as well.
#
# DOCS is resolved from this folder, so pass an absolute path, or a path
# relative to this Makefile, when you run the target with -C from elsewhere.

UV ?= uv
DOCS ?= .
EXCLUDE ?=
ARGS ?=

# EXCLUDE takes one glob or a space-separated list of globs.
EXCLUDE_FLAGS := $(foreach pattern,$(EXCLUDE),--exclude '$(pattern)')

.PHONY: help check-prose

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-13s\033[0m %s\n", $$1, $$2}'

check-prose:  ## Run the prose gate (7.15) over DOCS (make check-prose DOCS=docs/<topic>)
	@$(UV) run scripts/check_prose.py $(EXCLUDE_FLAGS) $(ARGS) $(DOCS)
