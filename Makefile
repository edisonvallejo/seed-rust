SHELL := /bin/bash
.PHONY: help rust-check rust-test tools-test report report-strict clean

REPORTS_DIR ?= reports
REPORT_FLAGS ?=
REPORT_CMD = python3 tools/generate_report.py \
	--rust-output "$(REPORTS_DIR)/rust-test-output.txt" $(REPORT_FLAGS)

help:
	@echo "Targets:"
	@echo "  rust-check     Run cargo fmt --check & clippy"
	@echo "  rust-test      Run Rust tests (saves output for traceability)"
	@echo "  tools-test     Run Python tooling unit tests"
	@echo "  report         Generate reports/traceability.md & .json"
	@echo "  report-strict  Generate report & enforce CI gate"
	@echo "  clean          Remove build artifacts & generated reports"

rust-check:
	cargo fmt --manifest-path rust/Cargo.toml --all -- --check && \
	cargo clippy --manifest-path rust/Cargo.toml --workspace --all-targets -- -D warnings

rust-test:
	@mkdir -p "$(REPORTS_DIR)"
	set -o pipefail && \
	cargo test --manifest-path rust/Cargo.toml --workspace -- --nocapture | tee "$(REPORTS_DIR)/rust-test-output.txt"

tools-test:
	python3 -m unittest discover -s tools -v

report:
	$(REPORT_CMD)

report-strict:
	$(REPORT_CMD) --strict

clean:
	rm -rf rust/target "$(REPORTS_DIR)"/*.{md,json,xml,txt}
