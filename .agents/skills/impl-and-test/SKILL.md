---
name: impl-and-test
description: >-
  Use this skill when implementing code and automated tests from an approved
  DES-XXX design spec using TDD and verifying traceability and CI checks.
---

# Implement and Test (`impl-and-test`)

Follow `docs/guidelines/coding.md` (plus any language-specific guidelines under `docs/guidelines/`) and `AGENTS.md` to implement `docs/design/DES-XXX.md`.

## Steps

1. **Read specs**: Read `DES-XXX.md` and every `REQ-XXX.md` in its `satisfies:` frontmatter.
2. **Red (failing test)**: Write a failing test covering an acceptance criterion or edge case, tagged per `AGENTS.md`.
3. **Green (minimal code)**: Implement the minimal code matching `DES-XXX.md` to pass the test, tagged per `AGENTS.md`.
4. **Refine**: Simplify while keeping tests green, meeting `docs/guidelines/coding.md` and language guidelines, and preserving bidirectional `REQ <-> Code <-> Tests` mapping.
5. **Verify**: Run active checks/tests and `make report-strict` (per `AGENTS.md`); confirm `reports/traceability.md` shows `PASS` for all `approved` requirements.
6. **Next**: Recommend `code-review` before opening/merging a PR.
