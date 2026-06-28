.PHONY: setup test lint format clean dist install

# Color variables for pretty printing
BLUE := \033[34m
NC := \033[0m

setup:
	@echo "$(BLUE)Installing system dependencies...$(NC)"
	pkg install -y android-tools proot termux-api
	@echo "$(BLUE)Installing python dependencies...$(NC)"
	pip install -e .
	@echo "$(BLUE)Setup complete. You can now use the 'sxentrie' command.$(NC)"

install:
	@echo "$(BLUE)Installing sxentrie...$(NC)"
	pip install .

test:
	@echo "$(BLUE)Running tests...$(NC)"
	python -m pytest

lint:
	@echo "$(BLUE)Running linter...$(NC)"
	ruff check src/ tests/
	mypy src/sxentrie

format:
	@echo "$(BLUE)Formatting code...$(NC)"
	ruff format src/ tests/
	ruff check --select I --fix src/ tests/

clean:
	@echo "$(BLUE)Cleaning workspace...$(NC)"
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .ruff_cache .mypy_cache
	rm -rf build/ dist/ *.egg-info src/*.egg-info
	rm -f *.zip

dist:
	@chmod +x build_dist.sh
	@bash build_dist.sh
