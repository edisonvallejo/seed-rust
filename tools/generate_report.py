#!/usr/bin/env python3
"""Generate a requirements-to-design-to-code-to-tests traceability & CI report.

Zero external dependencies (Python 3.9+ stdlib only).

Usage:
    python3 tools/generate_report.py \
        --cpp-junit reports/cpp-junit.xml \
        --rust-output reports/rust-test-output.txt \
        --strict
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REQ_ID_RE = re.compile(r"\bREQ-\d+\b")
TAG_REQ_RE = re.compile(r"@req\b(.*)$")
TAG_VERIFIES_RE = re.compile(r"@verifies\b(.*)$")

GTEST_MACRO_RE = re.compile(
    r"\b(?:TEST|TEST_F|TEST_P|TYPED_TEST|TYPED_TEST_P)\s*\(\s*([A-Za-z_]\w*)\s*,\s*([A-Za-z_]\w*)\s*\)"
)
RUST_MOD_RE = re.compile(r"^\s*(?:pub\s+)?mod\s+([A-Za-z_]\w*)\s*\{")
RUST_TEST_ATTR_RE = re.compile(r"^\s*#\[(?:[\w:]+::)?test\b")
RUST_FN_RE = re.compile(
    r"^\s*(?:#\[[^\]]*\]\s*)*(?:pub\s+)?(?:async\s+)?fn\s+([A-Za-z_]\w*)\s*\("
)
CARGO_TEST_LINE_RE = re.compile(r"^test\s+([A-Za-z0-9_:]+)\s+\.\.\.\s+(ok|FAILED|ignored)\b")

LANG_EXTENSIONS = {
    "cpp": {".h", ".hh", ".hpp", ".hxx", ".c", ".cc", ".cpp", ".cxx"},
    "rust": {".rs"},
}
IGNORED_DIRS = {"build", "target", ".git", "__pycache__", "_deps", "CMakeFiles"}
CARGO_STATUS_MAP = {"ok": "PASS", "FAILED": "FAIL", "ignored": "SKIP"}
STATUS_BADGES = {
    "PASS": "✅ PASS",
    "FAIL": "❌ FAIL",
    "MISSING_TEST": "⚠️ MISSING TEST",
    "NOT_RUN": "⏳ NOT RUN",
    "SKIP": "⏭️ SKIP",
    "DEPRECATED": "🗄️ DEPRECATED",
    "NO_TARGETS": "➖ NO TARGETS",
}


@dataclass
class Requirement:
    req_id: str
    title: str
    status: str
    priority: str
    targets: list[str]
    file: str


@dataclass
class DesignSpec:
    des_id: str
    title: str
    status: str
    satisfies: list[str]
    file: str


@dataclass
class CodeRef:
    lang: str
    file: str
    line: int


@dataclass
class TestRef:
    lang: str
    file: str
    line: int
    name: str


@dataclass
class ScanResult:
    code_by_req: dict[str, list[CodeRef]] = field(default_factory=dict)
    tests_by_req: dict[str, list[TestRef]] = field(default_factory=dict)
    orphan_tests: list[TestRef] = field(default_factory=list)


def parse_frontmatter(text: str) -> dict[str, Any]:
    """Parse minimal YAML frontmatter (scalars, inline lists, multi-line lists)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    end_idx = next(
        (idx for idx, line in enumerate(lines[1:], start=1) if line.strip() == "---"),
        None,
    )
    if end_idx is None:
        return {}

    data: dict[str, Any] = {}
    list_key: str | None = None
    for raw_line in lines[1:end_idx]:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and list_key is not None:
            data.setdefault(list_key, []).append(stripped[2:].strip().strip("'\""))
            continue

        list_key = None
        if ":" not in stripped:
            continue
        key, raw_val = stripped.split(":", 1)
        key, val = key.strip(), raw_val.strip()
        if not val:
            data[key] = []
            list_key = key
        elif val.startswith("[") and val.endswith("]"):
            data[key] = [
                item.strip().strip("'\"")
                for item in val[1:-1].split(",")
                if item.strip()
            ]
        else:
            data[key] = val.strip("'\"")
    return data


def _as_list(raw: Any) -> list[str]:
    items = raw.split(",") if isinstance(raw, str) else raw
    return [s for item in items if (s := str(item).strip())]


def _iter_frontmatter_docs(
    repo_root: Path, subdir: str, pattern: str
) -> Iterator[tuple[Path, str, dict[str, Any]]]:
    doc_dir = repo_root / subdir
    if not doc_dir.is_dir():
        return
    for path in sorted(doc_dir.glob(pattern)):
        meta = parse_frontmatter(path.read_text(encoding="utf-8"))
        yield path, path.relative_to(repo_root).as_posix(), meta


def detect_active_languages(repo_root: Path) -> list[str]:
    markers = (("cpp", "cpp/CMakeLists.txt"), ("rust", "rust/Cargo.toml"))
    return [lang for lang, rel in markers if (repo_root / rel).is_file()]


def load_requirements(repo_root: Path) -> list[Requirement]:
    reqs: list[Requirement] = []
    for path, rel, meta in _iter_frontmatter_docs(repo_root, "docs/requirements", "REQ-*.md"):
        req_id = str(meta.get("id") or path.stem).strip()
        reqs.append(
            Requirement(
                req_id=req_id,
                title=str(meta.get("title") or req_id).strip(),
                status=str(meta.get("status") or "draft").strip().lower(),
                priority=str(meta.get("priority") or "medium").strip().lower(),
                targets=[t.lower() for t in _as_list(meta.get("targets", []))],
                file=rel,
            )
        )
    return reqs


def load_designs(repo_root: Path) -> list[DesignSpec]:
    designs: list[DesignSpec] = []
    for path, rel, meta in _iter_frontmatter_docs(repo_root, "docs/design", "DES-*.md"):
        des_id = str(meta.get("id") or path.stem).strip()
        satisfies = REQ_ID_RE.findall(" ".join(_as_list(meta.get("satisfies", []))))
        designs.append(
            DesignSpec(
                des_id=des_id,
                title=str(meta.get("title") or des_id).strip(),
                status=str(meta.get("status") or "proposed").strip().lower(),
                satisfies=satisfies,
                file=rel,
            )
        )
    return designs


def iter_source_files(base_dir: Path, extensions: set[str]) -> list[Path]:
    if not base_dir.is_dir():
        return []
    files: list[Path] = []
    for root, dirs, filenames in os.walk(base_dir):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        for fname in sorted(filenames):
            fpath = Path(root) / fname
            if fpath.suffix.lower() in extensions:
                files.append(fpath)
    return files


def _match_test_name(line: str, lang: str, mod_stack: list[tuple[str, int]]) -> str | None:
    if lang == "cpp":
        m = GTEST_MACRO_RE.search(line.split("//", 1)[0])
        return f"{m.group(1)}.{m.group(2)}" if m else None
    if lang == "rust":
        m = RUST_FN_RE.match(line)
        if not m:
            return None
        prefix = "::".join(name for name, _ in mod_stack)
        return f"{prefix}::{m.group(1)}" if prefix else m.group(1)
    raise ValueError(f"Unsupported language: {lang}")


def scan_source_file(repo_root: Path, path: Path, lang: str, result: ScanResult) -> None:
    rel = path.relative_to(repo_root).as_posix()
    pending: list[tuple[int, str]] = []
    pending_age = 0
    brace_depth = 0
    mod_stack: list[tuple[str, int]] = []
    saw_rust_test_attr = False
    attr_bracket_depth = 0

    def flush(name: str | None = None) -> None:
        nonlocal pending_age
        for tag_line, req_id in pending:
            result.tests_by_req.setdefault(req_id, []).append(
                TestRef(lang, rel, tag_line, name or f"{path.stem}:L{tag_line}")
            )
        pending.clear()
        pending_age = 0

    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for lineno, line in enumerate(lines, start=1):
        if m := TAG_REQ_RE.search(line):
            for req_id in REQ_ID_RE.findall(m.group(1)):
                result.code_by_req.setdefault(req_id, []).append(CodeRef(lang, rel, lineno))

        ver_match = TAG_VERIFIES_RE.search(line)
        if ver_match:
            pending.extend((lineno, req_id) for req_id in REQ_ID_RE.findall(ver_match.group(1)))
            pending_age = 0

        code_part = line.split("//", 1)[0]
        if lang == "rust":
            if m := RUST_MOD_RE.match(line):
                mod_stack.append((m.group(1), brace_depth + 1))
            if RUST_TEST_ATTR_RE.match(line):
                saw_rust_test_attr = True
                attr_bracket_depth = 0

        if pending and not ver_match:
            if test_name := _match_test_name(line, lang, mod_stack):
                flush(test_name)
                saw_rust_test_attr = False
                attr_bracket_depth = 0
            else:
                pending_age += 1
                if pending_age > 15:
                    flush()
        elif not ver_match:
            if lang == "cpp":
                if test_name := _match_test_name(line, lang, mod_stack):
                    result.orphan_tests.append(TestRef(lang, rel, lineno, test_name))
            elif lang == "rust" and saw_rust_test_attr:
                if test_name := _match_test_name(line, lang, mod_stack):
                    result.orphan_tests.append(TestRef(lang, rel, lineno, test_name))
                    saw_rust_test_attr = False
                    attr_bracket_depth = 0
                elif stripped := code_part.strip():
                    if attr_bracket_depth > 0 or stripped.startswith("#["):
                        attr_bracket_depth = max(
                            0,
                            attr_bracket_depth + stripped.count("[") - stripped.count("]"),
                        )
                    else:
                        saw_rust_test_attr = False
                        attr_bracket_depth = 0

        if lang == "rust":
            brace_depth += code_part.count("{") - code_part.count("}")
            while mod_stack and brace_depth < mod_stack[-1][1]:
                mod_stack.pop()

    if pending:
        flush()


def scan_repository(repo_root: Path) -> ScanResult:
    result = ScanResult()
    for lang, extensions in LANG_EXTENSIONS.items():
        for path in iter_source_files(repo_root / lang, extensions):
            scan_source_file(repo_root, path, lang, result)
    return result


def _record_result(results: dict[str, str], key: str, outcome: str) -> None:
    # Preserve FAIL if duplicate entries exist across suites.
    if results.get(key) != "FAIL":
        results[key] = outcome


def parse_junit_xml(paths: list[Path]) -> dict[str, str]:
    """Parse one or more JUnit XML files into {test_name: PASS|FAIL|SKIP}."""
    results: dict[str, str] = {}
    for path in paths:
        if not path.is_file():
            continue
        for tc in ET.parse(path).getroot().iter("testcase"):
            name = (tc.attrib.get("name") or "").strip()
            if not name:
                continue
            classname = (tc.attrib.get("classname") or "").strip()
            status_attr = (tc.attrib.get("status") or "").strip().lower()

            if (
                tc.find("failure") is not None
                or tc.find("error") is not None
                or status_attr in {"fail", "failed", "error"}
            ):
                outcome = "FAIL"
            elif tc.find("skipped") is not None or status_attr in {"notrun", "disabled", "skipped"}:
                outcome = "SKIP"
            else:
                outcome = "PASS"

            candidates = {name}
            if classname and classname != name and not name.startswith(f"{classname}."):
                candidates.update((f"{classname}.{name}", f"{classname}::{name}"))
            for key in candidates:
                _record_result(results, key, outcome)
    return results


def parse_cargo_test_output(paths: list[Path]) -> dict[str, str]:
    """Parse `cargo test` stdout into {test_name: PASS|FAIL|SKIP}."""
    results: dict[str, str] = {}
    for path in paths:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if m := CARGO_TEST_LINE_RE.match(line.strip()):
                _record_result(results, m.group(1), CARGO_STATUS_MAP[m.group(2)])
    return results


def lookup_test_result(test_name: str, results: dict[str, str]) -> str:
    if test_name in results:
        return results[test_name]
    # Support suffix match for nested Rust module paths (e.g., crate::tests::foo vs tests::foo).
    suffixes = (f"::{test_name}", f".{test_name}")
    matches = [outcome for recorded, outcome in results.items() if recorded.endswith(suffixes)]
    if len(matches) == 1:
        return matches[0]
    if "FAIL" in matches:
        return "FAIL"
    if matches and all(s == "PASS" for s in matches):
        return "PASS"
    return "NOT_RUN"


def aggregate_statuses(statuses: list[str], empty: str) -> str:
    if not statuses:
        return empty
    if "FAIL" in statuses:
        return "FAIL"
    if "MISSING_TEST" in statuses:
        return "MISSING_TEST"
    if all(s == "PASS" for s in statuses):
        return "PASS"
    if "NOT_RUN" in statuses:
        return "NOT_RUN"
    return "SKIP"


def build_report(
    repo_root: Path,
    cpp_junit_paths: list[Path] | None = None,
    rust_output_paths: list[Path] | None = None,
) -> dict[str, Any]:
    active_langs = detect_active_languages(repo_root)
    reqs = load_requirements(repo_root)
    designs = load_designs(repo_root)
    scan = scan_repository(repo_root)

    results_by_lang = {
        "cpp": parse_junit_xml(cpp_junit_paths or []),
        "rust": parse_cargo_test_output(rust_output_paths or []),
    }

    designs_by_req: dict[str, list[DesignSpec]] = {}
    for des in designs:
        for req_id in des.satisfies:
            designs_by_req.setdefault(req_id, []).append(des)

    req_entries: list[dict[str, Any]] = []
    violations: list[str] = []

    known_reqs = {req.req_id for req in reqs}
    for des in designs:
        for req_id in des.satisfies:
            if req_id not in known_reqs:
                violations.append(
                    f"Unknown requirement {req_id} in {des.file} (satisfies)"
                )
    for tag, refs_by_req in (("@req", scan.code_by_req), ("@verifies", scan.tests_by_req)):
        for req_id, refs in sorted(refs_by_req.items()):
            if req_id not in known_reqs:
                for ref in refs:
                    violations.append(
                        f"Unknown requirement {tag} {req_id} in {ref.file}:{ref.line}"
                    )
    for test in scan.orphan_tests:
        violations.append(
            f"Untagged test `{test.name}` in {test.file}:{test.line} (missing @verifies REQ-XXX)"
        )

    for req in reqs:
        expected_langs = (
            [lang for lang in req.targets if lang in active_langs]
            if req.targets
            else list(active_langs)
        )
        linked_designs = designs_by_req.get(req.req_id, [])
        all_code = scan.code_by_req.get(req.req_id, [])
        all_tests = scan.tests_by_req.get(req.req_id, [])

        per_lang: dict[str, dict[str, Any]] = {}
        req_violations: list[str] = []
        if not linked_designs and req.status == "approved":
            req_violations.append(f"{req.req_id}: missing linked design spec (DES-XXX)")

        for lang in expected_langs:
            lang_code = [{"file": c.file, "line": c.line} for c in all_code if c.lang == lang]
            lang_tests = [
                {
                    "file": t.file,
                    "line": t.line,
                    "name": t.name,
                    "ci_status": lookup_test_result(t.name, results_by_lang.get(lang, {})),
                }
                for t in all_tests
                if t.lang == lang
            ]
            lang_status = aggregate_statuses([t["ci_status"] for t in lang_tests], "MISSING_TEST")
            per_lang[lang] = {"code": lang_code, "tests": lang_tests, "ci_status": lang_status}

            if req.status == "approved":
                if not lang_code:
                    req_violations.append(f"{req.req_id} [{lang}]: missing implementation (@req)")
                if not lang_tests:
                    req_violations.append(f"{req.req_id} [{lang}]: missing verification test (@verifies)")
                elif lang_status == "FAIL":
                    req_violations.append(f"{req.req_id} [{lang}]: one or more tests FAILED in CI")
                elif lang_status != "PASS":
                    req_violations.append(
                        f"{req.req_id} [{lang}]: tests did not pass (status={lang_status})"
                    )

        overall_ci = (
            "DEPRECATED"
            if req.status == "deprecated"
            else aggregate_statuses(
                [per_lang[lang]["ci_status"] for lang in expected_langs], "NO_TARGETS"
            )
        )
        violations.extend(req_violations)
        req_entries.append(
            {
                "id": req.req_id,
                "title": req.title,
                "status": req.status,
                "priority": req.priority,
                "file": req.file,
                "expected_languages": expected_langs,
                "designs": [
                    {"id": d.des_id, "title": d.title, "status": d.status, "file": d.file}
                    for d in linked_designs
                ],
                "languages": per_lang,
                "ci_status": overall_ci,
                "compliant": not req_violations,
                "violations": req_violations,
            }
        )

    approved = [r for r in req_entries if r["status"] == "approved"]

    def all_langs_have(entry: dict[str, Any], key: str) -> bool:
        langs = entry["expected_languages"]
        return bool(langs) and all(entry["languages"][lang][key] for lang in langs)

    summary = {
        "active_languages": active_langs,
        "total_requirements": len(req_entries),
        "approved_requirements": len(approved),
        "draft_requirements": sum(r["status"] == "draft" for r in req_entries),
        "deprecated_requirements": sum(r["status"] == "deprecated" for r in req_entries),
        "approved_with_design": sum(bool(r["designs"]) for r in approved),
        "approved_with_code": sum(all_langs_have(r, "code") for r in approved),
        "approved_with_tests": sum(all_langs_have(r, "tests") for r in approved),
        "approved_passing_ci": sum(r["ci_status"] == "PASS" for r in approved),
        "strict_pass": not violations,
        "violation_count": len(violations),
    }
    return {"summary": summary, "requirements": req_entries, "violations": violations}


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    reqs = report["requirements"]
    violations = report["violations"]
    langs = ", ".join(summary["active_languages"]) or "none"
    approved_total = summary["approved_requirements"]

    lines: list[str] = [
        "# Requirements Traceability & CI Report",
        "",
        f"**Active Languages:** `{langs}`  ",
        f"**Strict Gate:** {'✅ PASSED' if summary['strict_pass'] else '❌ FAILED'}",
        "",
        "## Summary",
        "",
        "| Metric | Count |",
        "| :--- | ---: |",
        f"| Total Requirements Defined | {summary['total_requirements']} |",
        f"| Approved Requirements | {approved_total} |",
        f"| Draft Requirements | {summary['draft_requirements']} |",
        f"| Approved with Design Spec | {summary['approved_with_design']} / {approved_total} |",
        f"| Approved with Code (`@req`) | {summary['approved_with_code']} / {approved_total} |",
        f"| Approved with Tests (`@verifies`) | {summary['approved_with_tests']} / {approved_total} |",
        f"| Approved Passing in CI | {summary['approved_passing_ci']} / {approved_total} |",
        "",
        "## Traceability Matrix",
        "",
        "| Req ID | Title | Status | Design | Code | Tests | CI Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for req in reqs:
        req_link = f"[`{req['id']}`]({req['file']})"
        design_col = (
            ", ".join(f"[`{d['id']}`]({d['file']})" for d in req["designs"]) or "❌ Missing"
        )
        code_parts: list[str] = []
        test_parts: list[str] = []
        for lang in req["expected_languages"]:
            ldata = req["languages"][lang]
            nfiles = len({c["file"] for c in ldata["code"]})
            code_parts.append(
                f"`{lang}` ({nfiles} file{'s' if nfiles != 1 else ''})" if nfiles else f"`{lang}` ❌"
            )
            ntests = len(ldata["tests"])
            test_parts.append(
                f"`{lang}` ({ntests} — {ldata['ci_status']})" if ntests else f"`{lang}` ❌"
            )

        code_col = "<br>".join(code_parts) or "—"
        test_col = "<br>".join(test_parts) or "—"
        ci_badge = STATUS_BADGES.get(req["ci_status"], req["ci_status"])
        lines.append(
            f"| {req_link} | {req['title']} | `{req['status']}` | {design_col} | {code_col} | {test_col} | {ci_badge} |"
        )

    lines.extend(["", "## Detailed Links", ""])
    for req in reqs:
        des_str = ", ".join(f"`{d['id']}` ({d['file']})" for d in req["designs"]) or "None"
        lines.append(f"### {req['id']}: {req['title']} (`{req['status']}`)")
        lines.append(f"- **Design:** {des_str}")
        for lang in req["expected_languages"]:
            ldata = req["languages"][lang]
            code_locs = ", ".join(f"`{c['file']}:{c['line']}`" for c in ldata["code"]) or "None"
            lines.append(f"- **Code (`{lang}`):** {code_locs}")
            if ldata["tests"]:
                for t in ldata["tests"]:
                    badge = STATUS_BADGES.get(t["ci_status"], t["ci_status"])
                    lines.append(
                        f"- **Test (`{lang}`):** `{t['name']}` (`{t['file']}:{t['line']}`) -> {badge}"
                    )
            else:
                lines.append(f"- **Test (`{lang}`):** None")
        lines.append("")

    if violations:
        lines.extend(["## Strict Gate Violations", ""])
        lines.extend(f"- ❌ {v}" for v in violations)
        lines.append("")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate requirements traceability and CI status reports."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Path to the repository root (default: auto-detected).",
    )
    parser.add_argument(
        "--cpp-junit",
        type=Path,
        action="append",
        default=[],
        help="Path to C++ JUnit XML test results (repeatable).",
    )
    parser.add_argument(
        "--rust-output",
        type=Path,
        action="append",
        default=[],
        help="Path to `cargo test` stdout log (repeatable).",
    )
    parser.add_argument(
        "--md-out",
        type=Path,
        default=None,
        help="Output Markdown path (default: <repo-root>/reports/traceability.md).",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Output JSON path (default: <repo-root>/reports/traceability.json).",
    )
    parser.add_argument(
        "--github-summary",
        action="store_true",
        help="Append Markdown report to $GITHUB_STEP_SUMMARY if set.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if any approved requirement has missing links or non-passing tests.",
    )
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    md_out = args.md_out or (repo_root / "reports" / "traceability.md")
    json_out = args.json_out or (repo_root / "reports" / "traceability.json")

    report = build_report(
        repo_root=repo_root,
        cpp_junit_paths=args.cpp_junit,
        rust_output_paths=args.rust_output,
    )
    markdown = render_markdown(report)

    for out_path, content in (
        (md_out, markdown),
        (json_out, json.dumps(report, indent=2) + "\n"),
    ):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8")

    if args.github_summary and (summary_path := os.environ.get("GITHUB_STEP_SUMMARY")):
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write(markdown + "\n")

    summary = report["summary"]
    print(
        f"Traceability report written to {md_out} and {json_out} "
        f"(approved passing: {summary['approved_passing_ci']}/{summary['approved_requirements']})."
    )

    if args.strict and not summary["strict_pass"]:
        print("Strict traceability gate FAILED:", file=sys.stderr)
        for violation in report["violations"]:
            print(f"  - {violation}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
