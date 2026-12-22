# --- Variables (Original Project Configuration) ---
SPHINXOPTS      ?=
SPHINXBUILD     ?= sphinx-build
SOURCEDIR       = source
BUILDDIR        = build
XMLDIR          = builxml
AUTOSUMMERYDIR  = $(SOURCEDIR)/devel/api
PYTHON          = python

WORKSPACEDIR    = ..
COVER_PROG      = interrogate
COVER_PROG_ARGS = -c $(WORKSPACEDIR)/pyproject.toml \
                  --generate-badge $(WORKSPACEDIR) \
                  --exclude $(WORKSPACEDIR)/**/_version.py \
                  --exclude $(WORKSPACEDIR)/**/test-*.py

BADGE_FILE      = interrogate_badge.svg

# Color codes for terminal feedback
GREEN           = \033[0;32m
YELLOW          = \033[1;33m
BLUE            = \033[0;34m
NC              = \033[0m

# Explicit default goal
.DEFAULT_GOAL := help

.PHONY: help docs info html htmlpure json coverage html-debug html-coverage-full epub clean check-sphinx

# Compact help menu (default target)
help:
	@printf "$(BLUE)FTW PKI Build System$(NC)\n"
	@printf "Usage: make <target> [SPHINXOPTS=...] [O=...]\n\n"
	@printf "  $(GREEN)html$(NC)                Clean, run interrogate badge, build dirhtml\n"
	@printf "  $(GREEN)htmlpure$(NC)            Build standard HTML only\n"
	@printf "  $(GREEN)epub$(NC)                Build ePub output\n"
	@printf "  $(BLUE)coverage$(NC)            Run verbose interrogate report for uncovered items\n"
	@printf "  $(BLUE)html-coverage-full$(NC)  Run Sphinx coverage builder + dirhtml\n"
	@printf "  $(BLUE)json$(NC)                Build Sphinx JSON output\n"
	@printf "  $(BLUE)html-debug$(NC)          Build pseudoxml debug output into $(XMLDIR)\n"
	@printf "  $(YELLOW)clean$(NC)               Remove $(BUILDDIR), $(XMLDIR), and generated API RSTs\n"
	@printf "  $(YELLOW)info$(NC)                Show resolved paths and tool variables\n"
	@printf "  $(YELLOW)docs$(NC)                Show detailed workflow and target documentation\n"

# Detailed documentation for targets and workflows
docs:
	@printf "$(BLUE)FTW PKI Documentation & Workflow Guide$(NC)\n\n"
	@printf "Targets:\n"
	@printf "  html                Runs 'clean' and 'check-sphinx', updates the interrogate\n"
	@printf "                      SVG badge in $(WORKSPACEDIR)/doc/source/, then builds dirhtml.\n"
	@printf "  htmlpure            Runs Sphinx 'html' builder without badge regeneration.\n"
	@printf "  epub                Runs Sphinx 'epub' builder.\n"
	@printf "  coverage            Runs interrogate with --omit-covered-files -vv on $(WORKSPACEDIR)/src.\n"
	@printf "  html-coverage-full  Runs Sphinx '-b coverage' and '-b dirhtml' into $(BUILDDIR).\n"
	@printf "  json                Runs Sphinx 'json' builder.\n"
	@printf "  html-debug          Runs Sphinx '-T -b pseudoxml' into $(XMLDIR).\n"
	@printf "  clean               Deletes $(BUILDDIR), $(XMLDIR), and *.rst files under $(AUTOSUMMERYDIR).\n"
	@printf "  info                Prints configured directories and binaries.\n\n"
	@printf "Examples:\n"
	@printf "  make html\n"
	@printf "  make coverage\n"
	@printf "  make SPHINXOPTS='-W' htmlpure\n"

# Show resolved configuration
info:
	@printf "WORKSPACEDIR   = %s\n" "$(WORKSPACEDIR)"
	@printf "SOURCEDIR      = %s\n" "$(SOURCEDIR)"
	@printf "BUILDDIR       = %s\n" "$(BUILDDIR)"
	@printf "XMLDIR         = %s\n" "$(XMLDIR)"
	@printf "AUTOSUMMERYDIR = %s\n" "$(AUTOSUMMERYDIR)"
	@printf "SPHINXBUILD    = %s\n" "$(SPHINXBUILD)"
	@printf "COVER_PROG     = %s\n" "$(COVER_PROG)"

# Verify environment
check-sphinx:
	@command -v $(SPHINXBUILD) >/dev/null 2>&1 || { echo >&2 "Error: $(SPHINXBUILD) not found."; exit 1; }

# --- Original Workflows ---

# Always cleans and refreshes coverage badge before building dirhtml
html: clean check-sphinx
	@printf "$(GREEN)%s$(NC)\n" "--- Running Coverage ---"
	-@$(COVER_PROG) $(COVER_PROG_ARGS) $(WORKSPACEDIR)/src
	-@ $(PYTHON) -c "import shutil, pathlib; src = pathlib.Path('$(WORKSPACEDIR)/$(BADGE_FILE)'); dst = pathlib.Path('$(WORKSPACEDIR)/doc/source/$(BADGE_FILE)'); src.exists() and (dst.parent.mkdir(parents=True, exist_ok=True), shutil.copy2(src, dst))"
	@printf "$(GREEN)%s$(NC)\n" "--- Building HTML (dirhtml) ---"
	@$(SPHINXBUILD) -M dirhtml "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

htmlpure: check-sphinx
	@$(SPHINXBUILD) -M html "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

json: check-sphinx
	@$(SPHINXBUILD) -M json "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

coverage: check-sphinx
	@printf "$(GREEN)%s$(NC)\n" "--- Running Coverage ---"
	@$(COVER_PROG) $(COVER_PROG_ARGS) --omit-covered-files -vv $(WORKSPACEDIR)/src

html-debug:
	@$(SPHINXBUILD) -T -b pseudoxml "$(SOURCEDIR)" "$(XMLDIR)" $(SPHINXOPTS) $(O)

html-coverage-full: check-sphinx
	@echo "INFO: Starting FULL COVERAGE check..."
	@$(SPHINXBUILD) -b coverage "$(SOURCEDIR)" "$(BUILDDIR)/coverage"
	@echo "INFO: Starting HTML Build..."
	@$(SPHINXBUILD) -b dirhtml "$(SOURCEDIR)" "$(BUILDDIR)/html"
	@echo "SUCCESS: Reports in $(BUILDDIR)/coverage, HTML in $(BUILDDIR)/html"

# --- New Asset-aware Targets ---

epub: check-sphinx
	@printf "$(YELLOW)%s$(NC)\n" "--- Building ePub output ---"
	@$(SPHINXBUILD) -M epub "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

# --- Cleanup ---

clean:
	@printf "$(YELLOW)%s$(NC)\n" "--- Cleaning build directory and API cache ---"
	rm -rf $(BUILDDIR) $(XMLDIR)
	@if [ -d "$(AUTOSUMMERYDIR)" ]; then \
		find "$(AUTOSUMMERYDIR)" -name "*.rst" -type f -delete 2>/dev/null || true; \
	fi
	@printf "$(GREEN)%s$(NC)\n" "Clean complete."
