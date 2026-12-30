# Coding Guidelines

**Goal:** Write minimal, verifiable code that traces bidirectionally to requirements.

## Development Workflow

```mermaid
flowchart LR
    R[REQ-XXX] --> D["DES-XXX & Docs"]
    D --> Red["Red: Failing Test"]
    Red --> Green["Green: Minimal Code"]
    Green --> Ref[Refine]
    Ref --> Red
    Ref --> T[make report-strict]
```

1. **Specs before code:** Align on `REQ-XXX.md` and update `DES-XXX.md` (and affected docs) first.
2. **Test-Driven Development (TDD):** Iterate **Red -> Green -> Refine** (failing test -> minimal implementation -> simplify while green).
3. **Bidirectional traceability:** Tag code and tests per `AGENTS.md` so every `approved` requirement has code + passing tests and no untraceable features or orphan tests exist.
4. **Language standards:** Follow the language-specific guidelines in `docs/guidelines/` and keep all compiler/linter checks warning-free.

## Review Criteria
- **Traceability:** Bidirectional `REQ <-> Code <-> Tests` verified by `make report-strict`?
- **TDD & Coverage:** Tests cover acceptance criteria, boundaries, and failure paths?
- **Language Standards:** Abides by language guidelines and passes automated checks with zero warnings?
- **Simplicity:** Minimal, readable, and free of dead code?
