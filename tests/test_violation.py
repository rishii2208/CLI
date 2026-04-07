"""Tests for mdlint.violation.Violation dataclass."""
import pytest

try:
    from mdlint.violation import Violation
except ImportError:
    Violation = None


class TestViolation:

    def test_importable(self):
        assert Violation is not None, "Violation should be importable from mdlint.violation"

    def test_create_with_all_fields(self):
        assert Violation is not None, "Violation not importable"
        v = Violation(
            file_path="test.md",
            line=1,
            column=1,
            rule_id="MD001",
            severity="error",
            message="test message",
        )
        assert v.file_path == "test.md"
        assert v.line == 1
        assert v.column == 1
        assert v.rule_id == "MD001"
        assert v.severity == "error"
        assert v.message == "test message"

    def test_format_exact(self):
        """format() returns '{file_path}:{line}:{column}: {severity} {rule_id} {message}'."""
        assert Violation is not None, "Violation not importable"
        v = Violation(
            file_path="readme.md",
            line=5,
            column=3,
            rule_id="MD007",
            severity="warning",
            message="Line length 90 exceeds maximum 80",
        )
        expected = "readme.md:5:3: warning MD007 Line length 90 exceeds maximum 80"
        assert v.format() == expected

    def test_format_no_trailing_newline(self):
        assert Violation is not None, "Violation not importable"
        v = Violation("f.md", 1, 1, "MD008", "error", "Trailing whitespace")
        assert not v.format().endswith("\n")

    def test_frozen_cannot_modify(self):
        assert Violation is not None, "Violation not importable"
        v = Violation("f.md", 1, 1, "MD001", "error", "msg")
        with pytest.raises(AttributeError):
            v.line = 2

    def test_hashable(self):
        assert Violation is not None, "Violation not importable"
        v = Violation("f.md", 1, 1, "MD001", "error", "msg")
        s = {v}
        assert v in s

    def test_equality(self):
        assert Violation is not None, "Violation not importable"
        v1 = Violation("a.md", 1, 1, "MD001", "error", "msg")
        v2 = Violation("a.md", 1, 1, "MD001", "error", "msg")
        assert v1 == v2

    def test_inequality(self):
        assert Violation is not None, "Violation not importable"
        v1 = Violation("a.md", 1, 1, "MD001", "error", "msg")
        v2 = Violation("b.md", 1, 1, "MD001", "error", "msg")
        assert v1 != v2
