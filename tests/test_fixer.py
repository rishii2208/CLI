"""Tests for mdlint.fixer.Fixer."""
import pytest
import os
import tempfile

try:
    from mdlint.fixer import Fixer
    from mdlint.config import Config
except ImportError:
    Fixer = None
    Config = None


class TestFixer:

    def test_importable(self):
        assert Fixer is not None, "Fixer should be importable from mdlint.fixer"

    def test_stores_config(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        c = Config()
        fixer = Fixer(config=c)
        assert fixer.config is c

    def test_fix_text_returns_tuple(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        result = fixer.fix_text("# Hello\n")
        assert isinstance(result, tuple)
        assert len(result) == 2
        assert isinstance(result[0], str)
        assert isinstance(result[1], list)

    def test_fix_text_no_fixes_needed(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "# Hello\n\nWorld\n"
        fixed, fixes = fixer.fix_text(text)
        assert fixes == []

    # --- MD008: strip trailing whitespace ---

    def test_fix_md008_strips_trailing_whitespace(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "# Hello   \n\nWorld  \n"
        fixed, fixes = fixer.fix_text(text)
        for line in fixed.splitlines():
            assert line == line.rstrip(), f"Trailing whitespace remains: {line!r}"
        assert len(fixes) > 0

    def test_fix_md008_description_format(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "hello   \n"
        fixed, fixes = fixer.fix_text(text)
        assert any(
            "MD008" in f and "stripped trailing whitespace" in f for f in fixes
        )

    # --- MD009: collapse trailing blank lines ---

    def test_fix_md009_collapses_trailing_blank_lines(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "# Hello\n\n\n\n"
        fixed, fixes = fixer.fix_text(text)
        assert fixed.endswith("\n")
        assert not fixed.endswith("\n\n")
        assert any("MD009" in f for f in fixes)

    def test_fix_md009_description_format(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "hello\n\n\n\n"
        fixed, fixes = fixer.fix_text(text)
        assert any(
            "MD009" in f and "removed" in f and "trailing blank line" in f
            for f in fixes
        )

    # --- MD004: rewrite unordered list markers ---

    def test_fix_md004_rewrites_to_dash(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        c = Config()
        c.ul_style = "dash"
        fixer = Fixer(config=c)
        text = "* item1\n+ item2\n"
        fixed, fixes = fixer.fix_text(text)
        for line in fixed.splitlines():
            stripped = line.lstrip()
            if stripped and stripped[0] in "-*+":
                assert stripped.startswith("- "), (
                    f"Expected dash marker, got: {stripped!r}"
                )

    def test_fix_md004_rewrites_to_asterisk(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        c = Config()
        c.ul_style = "asterisk"
        fixer = Fixer(config=c)
        text = "- item1\n+ item2\n"
        fixed, fixes = fixer.fix_text(text)
        for line in fixed.splitlines():
            stripped = line.lstrip()
            if stripped and stripped[0] in "-*+":
                assert stripped.startswith("* "), (
                    f"Expected asterisk marker, got: {stripped!r}"
                )

    def test_fix_md004_rewrites_to_plus(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        c = Config()
        c.ul_style = "plus"
        fixer = Fixer(config=c)
        text = "- item1\n* item2\n"
        fixed, fixes = fixer.fix_text(text)
        for line in fixed.splitlines():
            stripped = line.lstrip()
            if stripped and stripped[0] in "-*+":
                assert stripped.startswith("+ "), (
                    f"Expected plus marker, got: {stripped!r}"
                )

    def test_fix_md004_description_format(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        c = Config()
        c.ul_style = "dash"
        fixer = Fixer(config=c)
        text = "* item\n"
        fixed, fixes = fixer.fix_text(text)
        assert any("MD004" in f and "rewrote list marker" in f for f in fixes)

    # --- MD016: normalize heading hash spacing ---

    def test_fix_md016_normalizes_hash_spacing(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "#Hello\n\n##  World\n"
        fixed, fixes = fixer.fix_text(text)
        lines = fixed.splitlines()
        # First line should have exactly one space after #
        assert lines[0].startswith("# ")
        assert any("MD016" in f for f in fixes)

    def test_fix_md016_description_format(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "#Hello\n"
        fixed, fixes = fixer.fix_text(text)
        assert any(
            "MD016" in f and "normalized heading hash spacing" in f for f in fixes
        )

    # --- MD015: normalize list marker spacing ---

    def test_fix_md015_normalizes_list_spacing(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "-  item1\n-   item2\n"
        fixed, fixes = fixer.fix_text(text)
        for line in fixed.splitlines():
            if line.startswith("-"):
                assert line.startswith("- "), (
                    f"Expected single space after marker: {line!r}"
                )
        assert any("MD015" in f for f in fixes)

    def test_fix_md015_description_format(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "-  item\n"
        fixed, fixes = fixer.fix_text(text)
        assert any(
            "MD015" in f and "normalized list marker spacing" in f for f in fixes
        )

    # --- MD003: heading style conversion ---

    def test_fix_md003_setext_to_atx(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        c = Config()
        c.heading_style = "atx"
        fixer = Fixer(config=c)
        text = "Hello\n=====\n\nWorld\n-----\n"
        fixed, fixes = fixer.fix_text(text)
        lines = fixed.splitlines()
        assert any(line.startswith("# ") for line in lines), "Should have ATX h1"
        assert any(line.startswith("## ") for line in lines), "Should have ATX h2"
        assert any("MD003" in f and "converted heading" in f for f in fixes)

    def test_fix_md003_atx_to_setext(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        c = Config()
        c.heading_style = "setext"
        fixer = Fixer(config=c)
        text = "# Hello\n\n## World\n"
        fixed, fixes = fixer.fix_text(text)
        # After conversion, should have setext underlines
        assert "===" in fixed or "=" * 3 in fixed, "Should have setext h1 underline"
        assert "---" in fixed or "-" * 3 in fixed, "Should have setext h2 underline"
        assert any("MD003" in f for f in fixes)

    def test_fix_md003_atx_level3_unchanged_in_setext(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        c = Config()
        c.heading_style = "setext"
        fixer = Fixer(config=c)
        text = "# H1\n\n### H3\n"
        fixed, fixes = fixer.fix_text(text)
        # H3 should remain ATX since setext only supports level 1 and 2
        assert "### " in fixed

    # --- Fixer.fix_file ---

    def test_fix_file_writes_back(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False, encoding="utf-8"
        ) as f:
            f.write("# Hello   \n\nWorld  \n")
            path = f.name
        try:
            fixer = Fixer(config=Config())
            fixes = fixer.fix_file(path)
            assert isinstance(fixes, list)
            assert len(fixes) > 0
            content = open(path, encoding="utf-8").read()
            for line in content.splitlines():
                assert line == line.rstrip(), (
                    f"Trailing whitespace should be fixed: {line!r}"
                )
        finally:
            os.unlink(path)

    def test_fix_file_no_rewrite_when_clean(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False, encoding="utf-8"
        ) as f:
            f.write("# Hello\n\nWorld\n")
            path = f.name
        try:
            mtime_before = os.path.getmtime(path)
            fixer = Fixer(config=Config())
            fixes = fixer.fix_file(path)
            assert fixes == []
            mtime_after = os.path.getmtime(path)
            assert mtime_before == mtime_after, "File should not be rewritten when no fixes"
        finally:
            os.unlink(path)

    # --- Trailing newline preservation (Section 7.3) ---

    def test_fix_text_preserves_trailing_newline(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "# Hello   \n"
        fixed, fixes = fixer.fix_text(text)
        assert fixed.endswith("\n"), "Trailing newline should be preserved"

    def test_fix_text_no_trailing_newline_when_input_has_none(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        c = Config()
        # Disable MD009 so it doesn't add a trailing newline
        c.rules["MD009"].enabled = False
        fixer = Fixer(config=c)
        text = "# Hello"
        fixed, fixes = fixer.fix_text(text)
        assert not fixed.endswith("\n"), "No trailing newline when input had none"

    # --- Disabled rule skips fix ---

    def test_fix_skips_disabled_rule(self):
        assert Fixer is not None and Config is not None, "Imports failed"
        c = Config()
        c.rules["MD008"].enabled = False
        fixer = Fixer(config=c)
        text = "hello   \n"
        fixed, fixes = fixer.fix_text(text)
        # MD008 disabled → trailing whitespace should remain
        assert "hello   " in fixed
        assert not any("MD008" in f for f in fixes)

    # --- Fix application order (Section 7.1) ---

    def test_fix_order_md008_before_md016(self):
        """MD008 runs before MD016: trailing whitespace on heading is stripped,
        then heading spacing is normalized."""
        assert Fixer is not None and Config is not None, "Imports failed"
        fixer = Fixer(config=Config())
        text = "#  Hello   \n"
        fixed, fixes = fixer.fix_text(text)
        lines = fixed.splitlines()
        # After both MD008 and MD016: should be "# Hello" with no trailing ws
        assert lines[0] == lines[0].rstrip()
        assert lines[0].startswith("# ")
        assert any("MD008" in f for f in fixes)
        assert any("MD016" in f for f in fixes)
