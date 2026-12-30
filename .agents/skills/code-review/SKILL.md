---
name: code-review
description: >-
  Use this skill when reviewing code and test changes for correctness,
  requirement alignment, language standards, and traceability coverage.
---

# Review Code and Tests (`code-review`)

Audit code and test changes against linked specs, `docs/guidelines/coding.md` (and any language-specific guidelines under `docs/guidelines/`), and `AGENTS.md`.

## Checklist

1. **Spec & Bidirectional Traceability**: Every `REQ-XXX` criterion and `DES-XXX` invariant is satisfied, and all production code and tests map back to requirements (per `AGENTS.md`).
2. **TDD & Edge Cases**: Tests exercise happy paths, boundaries, and failure modes—no skipped or weakened criteria.
3. **Language Standards**: Follows `docs/guidelines/coding.md` and language-specific guidelines with zero linter/compiler warnings.
4. **Verification**: Active checks/tests and `make report-strict` pass (per `AGENTS.md`).

## Output

List findings by severity (`Critical`, `Major`, `Minor`) with `file:line`, plus **Verdict** (`Approve` | `Request Changes`).
