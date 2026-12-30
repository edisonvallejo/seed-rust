---
name: design-draft
description: >-
  Use this skill when proposing or drafting a DES-XXX.md design specification
  from one or more requirements in docs/requirements/.
---

# Draft Design Specification (`design-draft`)

Draft `docs/design/DES-XXX.md` mapping requirements to interfaces, invariants, and planned tests.

## Steps

1. **Read context**: Read target `docs/requirements/REQ-*.md`, check `docs/design/DES-*.md` for the next sequential ID and existing conventions, and inspect relevant existing interfaces.
2. **Draft `DES-XXX.md`**: Follow `docs/templates/design.template.md` and `docs/guidelines/design.md`. Set `status: proposed` and list all addressed IDs in `satisfies: [...]`.
3. **Validate**: Run `make report` to confirm `REQ -> DES` links in `reports/traceability.md`, then recommend `design-review` before coding.
