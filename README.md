# seed-rust

Minimal **Rust** GitHub template repository with a **Requirements -> Design -> TDD -> CI Traceability Report** workflow. Shared guidelines, skills, and traceability tooling sync from [edisonvallejo/seed](https://github.com/edisonvallejo/seed).

## Structure

```text
seed-rust/
├── AGENTS.md           # Traceability tags, agent rules, workspace skills
├── Makefile            # Lint, test, and report targets
├── .agents/skills/     # Drafting & review skills (synced from seed)
├── .github/            # PR template & Rust CI workflow
├── docs/
│   ├── guidelines/     # Shared docs/design/coding + Rust guidelines (rust.md)
│   ├── templates/      # Blank REQ and DES templates
│   ├── requirements/   # Example: REQ-001..003
│   └── design/         # Example: DES-001
├── rust/               # Rust Cargo workspace
├── tools/              # Traceability reporter + unit tests (synced from seed)
└── reports/            # Generated reports (gitignored)
```

## Prerequisites & Quickstart

Requires **Rust / Cargo** and **Python 3.9+**.

```bash
make rust-check      # cargo fmt --check + clippy -D warnings
make rust-test       # Run Cargo tests (writes reports/rust-test-output.txt)
make tools-test      # Run traceability tool unit tests
make report          # Generate reports/traceability.md & .json
make report-strict   # Same, exiting non-zero on missing links or failures
```

**Example:** Zero-allocation `RingBuffer` traced end-to-end: [REQ-001](docs/requirements/REQ-001.md)–[REQ-003](docs/requirements/REQ-003.md) -> [DES-001](docs/design/DES-001.md) -> [lib.rs](rust/crates/seed_core/src/lib.rs) -> `reports/traceability.md`.

See [AGENTS.md](AGENTS.md) for traceability conventions and skills, and `docs/guidelines/` ([docs](docs/guidelines/docs.md), [design](docs/guidelines/design.md), [coding](docs/guidelines/coding.md), [rust](docs/guidelines/rust.md)) for standards.
