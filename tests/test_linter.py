"""Tests for mdlint.linter.Linter."""
import pytest
import os
import tempfile

try:
    from mdlint.linter import Linter
    from mdlint.config import Config
except ImportError:
    Linter = None
    Config = None


class TestLinter:

    def test_importable(self):
        assert Linter is not None, "Linter should be importable from mdlint.linter"

    def test_stores_config(self):
        assert Linter is not None and Config is not None, "Imports failed"
        c = Config()
        linter = Linter(config=c)
        assert linter.config is c

    def test_lint_text_returns_list(self):
        assert Linter is not None and Config is not None, "Imports failed"
        linter = Linter(config=Config())
        result = linter.lint_text("# Hello\n", "test.md")
        assert isinstance(result, list)

    def test_lint_text_empty_document(self):
        assert Linter is not None and Config is not None, "Imports failed"
        linter = Linter(config=Config())
        assert linter.lint_text("", "test.md") == []

    def test_lint_text_sorted_by_line_col_ruleid(self):
        assert Linter is not None and Config is not None, "Imports failed"
        # Document with multiple violations
        text = "## Wrong first heading  \n"
        linter = Linter(config=Config())
        result = linter.lint_text(text, "test.md")
        for i in range(len(result) - 1):
            a = (result[i].line, result[i].column, result[i].rule_id)
            b = (result[i + 1].line, result[i + 1].column, result[i + 1].rule_id)
            assert a <= b, f"Violations not sorted: {a} > {b}"

    def test_lint_file_reads_file(self):
        assert Linter is not None and Config is not None, "Imports failed"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False, encoding="utf-8"
        ) as f:
            f.write("## Not h1\n")
            path = f.name
        try:
            linter = Linter(config=Config())
            result = linter.lint_file(path)
            assert isinstance(result, list)
            assert len(result) > 0
            assert any(v.rule_id == "MD002" for v in result)
        finally:
            os.unlink(path)

    def test_lint_file_missing_raises_oserror(self):
        assert Linter is not None and Config is not None, "Imports failed"
        linter = Linter(config=Config())
        with pytest.raises(OSError):
            linter.lint_file("/nonexistent/file.md")

    def test_disabled_rule_produces_no_violations(self):
        assert Linter is not None and Config is not None, "Imports failed"
        c = Config()
        c.rules["MD002"].enabled = False
        linter = Linter(config=c)
        result = linter.lint_text("## Not h1\n", "test.md")
        assert all(v.rule_id != "MD002" for v in result)

    def test_file_path_attached_to_violations(self):
        assert Linter is not None and Config is not None, "Imports failed"
        linter = Linter(config=Config())
        result = linter.lint_text("## Bad\n", "myfile.md")
        for v in result:
            assert v.file_path == "myfile.md"

    def test_severity_uses_config(self):
        assert Linter is not None and Config is not None, "Imports failed"
        c = Config()
        c.rules["MD002"].severity = "warning"
        linter = Linter(config=c)
        result = linter.lint_text("## Not h1\n", "test.md")
        for v in result:
            if v.rule_id == "MD002":
                assert v.severity == "warning"

    def test_bom_stripped_in_lint_text(self):
        assert Linter is not None and Config is not None, "Imports failed"
        linter = Linter(config=Config())
        text = "\ufeff# Hello\n\nWorld\n"
        result = linter.lint_text(text, "test.md")
        assert isinstance(result, list)
        # BOM should not cause the heading to be misrecognized as non-h1
        md002_viols = [v for v in result if v.rule_id == "MD002"]
        assert len(md002_viols) == 0

    def test_bom_stripped_in_lint_file(self):
        assert Linter is not None and Config is not None, "Imports failed"
        with tempfile.NamedTemporaryFile(
            mode="wb", suffix=".md", delete=False
        ) as f:
            f.write(b"\xef\xbb\xbf# Hello\n\nWorld\n")
            path = f.name
        try:
            linter = Linter(config=Config())
            result = linter.lint_file(path)
            assert isinstance(result, list)
            md002_viols = [v for v in result if v.rule_id == "MD002"]
            assert len(md002_viols) == 0
        finally:
            os.unlink(path)

    def test_fenced_blocks_exempt_from_line_length(self):
        assert Linter is not None and Config is not None, "Imports failed"
        c = Config()
        c.line_length = 20
        linter = Linter(config=c)
        text = (
            "# Title\n\n"
            "```\n"
            "This is a very very very long line inside a fence\n"
            "```\n"
        )
        result = linter.lint_text(text, "test.md")
        # Line 4 (inside fence) should NOT trigger MD007
        md007_in_fence = [v for v in result if v.rule_id == "MD007" and v.line == 4]
        assert len(md007_in_fence) == 0

    def test_fenced_blocks_exempt_from_bare_urls(self):
        assert Linter is not None and Config is not None, "Imports failed"
        linter = Linter(config=Config())
        text = (
            "# Title\n\n"
            "```\n"
            "https://example.com/inside/fence\n"
            "```\n"
        )
        result = linter.lint_text(text, "test.md")
        md012_in_fence = [v for v in result if v.rule_id == "MD012" and v.line == 4]
        assert len(md012_in_fence) == 0

    def test_crlf_treated_same_as_lf(self):
        assert Linter is not None and Config is not None, "Imports failed"
        linter = Linter(config=Config())
        text_lf = "# Hello\n\nWorld\n"
        text_crlf = "# Hello\r\n\r\nWorld\r\n"
        result_lf = linter.lint_text(text_lf, "test.md")
        result_crlf = linter.lint_text(text_crlf, "test.md")
        # Same rule violations regardless of line ending
        ids_lf = [(v.rule_id, v.line) for v in result_lf]
        ids_crlf = [(v.rule_id, v.line) for v in result_crlf]
        assert ids_lf == ids_crlf

    def test_lint_file_and_lint_text_same_result(self):
        assert Linter is not None and Config is not None, "Imports failed"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False, encoding="utf-8"
        ) as f:
            content = "## Bad heading\n"
            f.write(content)
            path = f.name
        try:
            linter = Linter(config=Config())
            from_file = linter.lint_file(path)
            from_text = linter.lint_text(content, path)
            # Both should produce the same violations
            assert len(from_file) == len(from_text)
            for a, b in zip(from_file, from_text):
                assert a.rule_id == b.rule_id
                assert a.line == b.line
        finally:
            os.unlink(path)

    def test_multiple_rules_fire_on_same_line(self):
        assert Linter is not None and Config is not None, "Imports failed"
        linter = Linter(config=Config())
        # "## Bad  " triggers MD002 (not h1), MD008 (trailing ws)
        result = linter.lint_text("## Bad  \n", "test.md")
        rule_ids = {v.rule_id for v in result}
        assert "MD002" in rule_ids
        assert "MD008" in rule_ids
