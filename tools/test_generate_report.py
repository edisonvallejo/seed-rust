#!/usr/bin/env python3
"""Unit tests for tools/generate_report.py."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_report as tr  # noqa: E402


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


class TraceabilityReportTests(unittest.TestCase):
    def _create_sample_repo(self, root: Path, include_rust: bool = True) -> None:
        write_file(
            root / "docs/requirements/REQ-001.md",
            """---
id: REQ-001
title: Sample Capability
status: approved
priority: high
targets: [cpp, rust]
---
# REQ-001
""",
        )
        write_file(
            root / "docs/requirements/REQ-002.md",
            """---
id: REQ-002
title: Future Draft Capability
status: draft
priority: low
targets: [cpp, rust]
---
# REQ-002
""",
        )
        write_file(
            root / "docs/design/DES-001.md",
            """---
id: DES-001
title: Sample Design
status: approved
satisfies: [REQ-001]
---
# DES-001
""",
        )
        write_file(root / "cpp/CMakeLists.txt", "cmake_minimum_required(VERSION 3.21)\n")
        write_file(
            root / "cpp/include/app.hpp",
            "// @req REQ-001\nint compute();\n",
        )
        write_file(
            root / "cpp/tests/test_app.cpp",
            "// @verifies REQ-001\nTEST(AppTest, Works) {}\n",
        )
        if include_rust:
            write_file(root / "rust/Cargo.toml", "[workspace]\n")
            write_file(
                root / "rust/crates/app/src/lib.rs",
                """// @req REQ-001
pub fn compute() -> i32 { 1 }

#[cfg(test)]
mod tests {
    // @verifies REQ-001
    #[test]
    fn works() { assert_eq!(super::compute(), 1); }
}
""",
            )

    def test_passing_cpp_and_rust_meets_strict_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_sample_repo(root, include_rust=True)

            cpp_junit = root / "cpp-junit.xml"
            write_file(
                cpp_junit,
                """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="seed">
  <testcase name="AppTest.Works" classname="AppTest.Works" status="run" />
</testsuite>
""",
            )
            rust_out = root / "rust-out.txt"
            write_file(
                rust_out,
                "running 1 test\ntest tests::works ... ok\ntest result: ok. 1 passed\n",
            )

            report = tr.build_report(root, [cpp_junit], [rust_out])
            self.assertTrue(report["summary"]["strict_pass"])
            self.assertEqual(report["summary"]["approved_passing_ci"], 1)
            self.assertEqual(report["summary"]["draft_requirements"], 1)
            req1 = report["requirements"][0]
            self.assertEqual(req1["ci_status"], "PASS")
            self.assertEqual(req1["languages"]["cpp"]["ci_status"], "PASS")
            self.assertEqual(req1["languages"]["rust"]["ci_status"], "PASS")

    def test_failing_test_fails_strict_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_sample_repo(root, include_rust=True)

            cpp_junit = root / "cpp-junit.xml"
            write_file(
                cpp_junit,
                """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="seed">
  <testcase name="AppTest.Works" classname="AppTest.Works" status="fail">
    <failure message="assertion failed" />
  </testcase>
</testsuite>
""",
            )
            rust_out = root / "rust-out.txt"
            write_file(rust_out, "test tests::works ... ok\n")

            report = tr.build_report(root, [cpp_junit], [rust_out])
            self.assertFalse(report["summary"]["strict_pass"])
            self.assertEqual(report["requirements"][0]["ci_status"], "FAIL")
            self.assertTrue(
                any("FAILED" in v for v in report["violations"]),
                report["violations"],
            )

    def test_single_language_repo_ignores_removed_toolchain(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_sample_repo(root, include_rust=False)

            cpp_junit = root / "cpp-junit.xml"
            write_file(
                cpp_junit,
                """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="seed">
  <testcase name="Works" classname="AppTest" status="run" />
</testsuite>
""",
            )

            report = tr.build_report(root, [cpp_junit])
            self.assertEqual(report["summary"]["active_languages"], ["cpp"])
            self.assertTrue(report["summary"]["strict_pass"])
            self.assertEqual(report["requirements"][0]["ci_status"], "PASS")

    def test_missing_design_or_test_reported_as_violation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(root / "cpp/CMakeLists.txt", "project(demo)\n")
            write_file(
                root / "docs/requirements/REQ-010.md",
                """---
id: REQ-010
title: Untested Approved Requirement
status: approved
targets: [cpp]
---
""",
            )

            report = tr.build_report(root)
            self.assertFalse(report["summary"]["strict_pass"])
            self.assertEqual(report["requirements"][0]["ci_status"], "MISSING_TEST")
            self.assertEqual(len(report["violations"]), 3)

    def test_repository_parses_and_renders_cleanly(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        report = tr.build_report(repo_root)
        md = tr.render_markdown(report)
        self.assertIn("# Requirements Traceability & CI Report", md)
        self.assertIsInstance(report["requirements"], list)
        for req in report["requirements"]:
            self.assertIn(req["id"], md)

    def test_unknown_req_references_fail_strict_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_sample_repo(root, include_rust=False)
            write_file(
                root / "docs/design/DES-001.md",
                "---\nid: DES-001\ntitle: Sample Design\nstatus: approved\nsatisfies: [REQ-001, REQ-997]\n---\n",
            )
            write_file(
                root / "cpp/include/app.hpp",
                "// @req REQ-001, REQ-998\nint compute();\n",
            )
            write_file(
                root / "cpp/tests/test_app.cpp",
                "// @verifies REQ-001, REQ-999\nTEST(AppTest, Works) {}\n",
            )
            cpp_junit = root / "cpp-junit.xml"
            write_file(
                cpp_junit,
                '<testsuite><testcase name="AppTest.Works" status="run" /></testsuite>\n',
            )
            report = tr.build_report(root, [cpp_junit])
            self.assertFalse(report["summary"]["strict_pass"])
            for missing_id in ("REQ-997", "REQ-998", "REQ-999"):
                self.assertTrue(
                    any(missing_id in v for v in report["violations"]),
                    (missing_id, report["violations"]),
                )

    def test_orphan_verifies_at_eof_is_flushed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_sample_repo(root, include_rust=False)
            write_file(root / "cpp/tests/test_app.cpp", "// @verifies REQ-001\n// TODO\n")
            report = tr.build_report(root)
            tests = report["requirements"][0]["languages"]["cpp"]["tests"]
            self.assertEqual(len(tests), 1)
            self.assertEqual(tests[0]["name"], "test_app:L1")
            self.assertEqual(tests[0]["ci_status"], "NOT_RUN")

    def test_untagged_tests_fail_strict_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_sample_repo(root, include_rust=True)
            write_file(
                root / "cpp/tests/test_app.cpp",
                "// @verifies REQ-001\nTEST(AppTest, Works) {}\nTEST(AppTest, Orphan) {}\n",
            )
            write_file(
                root / "rust/crates/app/src/lib.rs",
                """// @req REQ-001
pub fn compute() -> i32 { 1 }

#[cfg(test)]
mod tests {
    // @verifies REQ-001
    #[test] fn works() { assert_eq!(super::compute(), helper()); }

    #[test] fn inline_orphan() {}

    fn helper() -> i32 { 1 }

    #[test]
    #[should_panic(
        expected = "overflow"
    )]
    fn multiline_orphan() { panic!("overflow"); }
}
""",
            )
            cpp_junit = root / "cpp-junit.xml"
            write_file(
                cpp_junit,
                '<testsuite><testcase name="AppTest.Works" status="run" /></testsuite>\n',
            )
            rust_out = root / "rust-out.txt"
            write_file(rust_out, "test tests::works ... ok\n")

            report = tr.build_report(root, [cpp_junit], [rust_out])
            self.assertFalse(report["summary"]["strict_pass"])
            self.assertTrue(any("AppTest.Orphan" in v for v in report["violations"]))
            self.assertTrue(any("tests::inline_orphan" in v for v in report["violations"]))
            self.assertTrue(any("tests::multiline_orphan" in v for v in report["violations"]))
            self.assertFalse(any("helper" in v for v in report["violations"]))
            self.assertEqual(
                report["requirements"][0]["languages"]["rust"]["ci_status"], "PASS"
            )


if __name__ == "__main__":
    unittest.main()
