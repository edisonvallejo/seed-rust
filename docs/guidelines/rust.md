# Rust Coding Guidelines

- Keep `cargo fmt --check` and `cargo clippy --workspace --all-targets -- -D warnings` clean (`make rust-check` and CI).
- **Error Handling:** Return explicit `Option`/`Result`; avoid unexpected `unwrap()`/`panic!()` in library code.
- **Memory & Bounds:** Prefer fixed/stack storage (`[T; N]`, const generics, `const { assert!(...); }`) over unnecessary heap allocation.
- **Types & API:** Mark pure getters and constructors `#[must_use]`; leverage the type system to make invalid states unrepresentable.
