---
name: req-review
description: >-
  Use this skill when reviewing one or more REQ-XXX.md requirement files for
  clarity, testability, completeness, contradictions, and readiness for approval.
---

# Review Requirements (`req-review`)

Audit `docs/requirements/REQ-*.md` files before approval.

## Checklist

1. **Frontmatter**: Unique `id` matching filename; valid fields per `AGENTS.md` with `targets` matching active workspaces.
2. **Clarity & Scope**: Single cohesive capability; concrete observable behavior (no vague terms like "fast" or "gracefully"); complies with `docs/guidelines/docs.md`.
3. **Testability**: Every acceptance criterion maps directly to an automated test and covers boundary/error cases (empty, zero, overflow, invalid input).
4. **Consistency**: No contradictions or duplicate IDs across neighboring `docs/requirements/REQ-*.md` files.

## Output

Group findings by **Blocking** (must fix before `status: approved`), **Suggestions**, and **Verdict** (`Ready to Approve` | `Needs Revision`).
