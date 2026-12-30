# Software Design Doc Guidelines

**Goal:** Show *how* the software satisfies its requirements using the minimum information needed to understand, prototype, and verify—without over-prescribing implementation.

## Principles

- **Requirements-driven:** Every element traces to a requirement; address all requirements and flag gaps.
- **Diagram-first, no redundancy:** Prefer diagrams, tables, and code snippets over prose. Never repeat diagram/table content in text.
- **Lead with what matters:** Put purpose, architecture, key interfaces, and major decisions up front.
- **Keep it simple & flexible:** Choose the simplest design that meets constraints; leave implementation freedom where possible.
- **Document intent, not trivia:** Focus on behavior, contracts, constraints, and rationale—skip obvious code or standard language behavior.
- **Define terms:** Spell out non-obvious acronyms and domain terms on first use.

## Format Selection

| Content | Format |
| :--- | :--- |
| Architecture / components / dependencies | Block or component diagram |
| Data flow, execution order, timing | Data-flow, sequence, or timeline diagram |
| State transitions / class hierarchy | State machine or class diagram |
| Interfaces & API contracts | Tables + code snippets |
| Config, parameters, reqs, constraints | Tables or tight bullets |
| Rationale & tradeoffs | Short prose |

*Favor Mermaid diagrams wherever a diagram makes sense (version-controlled, renders natively on GitHub). Use diagrams only when clearer than a table or sentence; keep them self-explanatory.*

## Structure *(omit irrelevant sections)*

1. **Overview:** Purpose, scope, proposed solution, key takeaways.
2. **Requirements Coverage:** Requirement-to-design mapping, planned verification tests, and any gaps.
3. **Architecture:** High-level diagram, components, responsibilities, dependencies.
4. **Interfaces & Behavior:** Public APIs, data structures, contracts, flows/states.
5. **Constraints & Considerations:** Performance, timing, memory, concurrency, lifetimes, errors, platform/config.
6. **Design Decisions:** Key decisions, rationale, tradeoffs, assumptions, risks, open questions.

## Review Criteria

- **Coverage:** Every requirement addressed?
- **Correctness:** Matches intended Concept of Operations (CONOPS)?
- **Simplicity:** Simplest reasonable design?
- **Performance:** Meets resource/timing constraints?
- **Completeness:** Key interfaces, behaviors, and edge cases defined?
- **Implementability:** Clear enough to prototype without ambiguity?
