# Installs prek, at the version the Lint workflow uses, and sets it up to run
# the hooks in .pre-commit-config.yaml on each commit.
.PHONY: init
init:
	pip install --upgrade pip
	pip install --requirement .github/requirements/prek.txt
	prek install
