-include .env
################################################################################################################################
##
##    Linters
##
################################################################################################################################

.PHONY: python-format
python-format:
	@ruff format . --config pyproject.toml
	@ruff check . --config pyproject.toml --fix

.PHONY: check-python-code
check-python-code:
	@ruff check . --config pyproject.toml
	@ruff format . --config pyproject.toml --check

.PHONY: inventory-registration
inventory-registration:
	@python3 main.py --register

.PHONY: inventory-validation
inventory-validation:
	@python3 main.py --validate


