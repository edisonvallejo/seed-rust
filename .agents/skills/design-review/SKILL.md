---
name: design-review
description: >-
  Use this skill when reviewing a proposed DES-XXX.md design spec for
  requirement coverage, API ergonomics, safety, edge cases,
  and verification completeness.
---

# Review Design Specification (`design-review`)

Audit `docs/design/DES-XXX.md` against `docs/guidelines/design.md` and `docs/guidelines/docs.md` before coding.

## Checklist

1. **Coverage & Scope**: Every `REQ-XXX` in `satisfies:` and all acceptance criteria are covered with planned `@verifies` tests per active target; flag scope creep.
2. **Design Quality**: Check against `docs/guidelines/design.md` review criteria (simplicity, completeness, implementability, no over-prescription, diagram/table-first conciseness).
3. **Systems & Language Safety**: Check ownership/lifetimes, bounds, concurrency, error handling, performance, and platform/build constraints against `docs/guidelines/`.

## Output

Group findings by **Blocking Issues**, **Trade-offs / Suggestions**, and **Verdict** (`Approve Design` | `Revise Before Implementing`).
