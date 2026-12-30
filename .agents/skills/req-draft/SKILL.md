---
name: req-draft
description: >-
  Use this skill when the user wants to define or draft new project requirements
  from a feature idea, problem statement, or issue into atomic REQ-XXX.md files.
---

# Draft Requirements (`req-draft`)

Turn a feature idea or problem statement into atomic, testable specs under `docs/requirements/`.

## Steps

1. **Inspect workspace**: Check `docs/requirements/REQ-*.md` for the next sequential ID (avoid duplicates) and check active target languages in `AGENTS.md` to set `targets:`.
2. **Decompose**: Split into single-responsibility requirements—one independently testable behavior per file. Specify *what*, not implementation internals.
3. **Write spec(s)**: Follow `docs/templates/requirement.template.md` and `docs/guidelines/docs.md`. Use `status: draft` and write falsifiable **Acceptance Criteria** covering normal, boundary, and error paths.
4. **Validate**: Run `make report` to confirm clean parsing in `reports/traceability.md`, then recommend `req-review` before approval.
