# Software Documentation & README Guidelines

**Goal:** Give humans and agents the minimum information needed to understand, build, test, and navigate the repository or component.

## Principles

- **Front-load what matters:** Lead with what it is, how to run it, and where to go next.
- **Super concise, no filler:** Prefer commands, trees, tables, and tight bullets over prose. Cut fluff and obvious explanations.
- **Single source of truth:** Link to code, CI, or specs instead of repeating them—duplicated docs rot.
- **Keep it accurate:** Every path and command must work as written; update docs in the same change as code.
- **Minimal diffs:** When editing docs, change only what the task requires; don't rewrite untouched sections.
- **Define terms:** Expand non-obvious acronyms and domain terms on first use.

## Format Selection

| Content | Format |
| :--- | :--- |
| Repo or module layout | Directory tree |
| Setup, build, test, run | Copy-pasteable command block |
| Flags, options, env vars, matrices | Table |
| Multi-step workflows | Short numbered list or Mermaid diagram |
| Purpose or rationale ("why") | 1–2 sentences of prose |

*Prefer Mermaid diagrams (version-controlled, GitHub-native) where clearer than tables or prose.*

## Root `README.md` Structure *(omit irrelevant sections)*

1. **Summary:** 1–2 lines stating what the project does.
2. **Structure:** Short top-level directory map.
3. **Prerequisites & Quickstart:** Required tools + exact build/test/run commands.
4. **Core Workflows:** Key tasks (e.g., cloning/bootstrapping, reporting) and links to deeper docs (`AGENTS.md`, `docs/guidelines/`).

## Subdirectory READMEs & Other Docs

- Create only when a directory or topic isn't self-explanatory.
- Keep brief: purpose, key entry points, local commands, and links—never repeat root docs or code comments.

## Review Criteria

- **Scannable:** Can a reader grasp purpose and run it in <30 seconds?
- **Verified:** Do all referenced paths, flags, and commands work?
- **Non-redundant:** Is every detail stored in one canonical place?
- **Minimal:** Can anything be cut without losing clarity?
