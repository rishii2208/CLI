"""Tests for mdlint.rules.builtin — all 16 lint rules."""
import pytest

try:
    from mdlint.rules.builtin import RULES
    from mdlint.config import Config
    _IMPORTS_OK = True
except ImportError:
    RULES = None
    Config = None
    _IMPORTS_OK = False


def _run_rule(rule_id, text, config=None):
    """Helper: run a single rule on text, return violations."""
    if config is None:
        config = Config()
    lines = text.splitlines()
    return RULES[rule_id](lines, config, "test.md")


# =====================================================================
# RULES dict structure
# =====================================================================

class TestRulesDict:

    def test_importable(self):
        assert _IMPORTS_OK, "mdlint.rules.builtin should be importable"

    def test_has_sixteen_entries(self):
        assert _IMPORTS_OK, "Imports failed"
        assert len(RULES) == 16

    def test_all_rule_ids_present(self):
        assert _IMPORTS_OK, "Imports failed"
        for i in range(1, 17):
            rid = f"MD{i:03d}"
            assert rid in RULES, f"{rid} missing from RULES"

    def test_all_values_callable(self):
        assert _IMPORTS_OK, "Imports failed"
        for rid, func in RULES.items():
            assert callable(func), f"RULES[{rid!r}] should be callable"

    def test_check_functions_accessible_by_name(self):
        assert _IMPORTS_OK, "Imports failed"
        import mdlint.rules.builtin as mod
        for i in range(1, 17):
            name = f"check_md{i:03d}"
            assert hasattr(mod, name), f"{name} should exist in mdlint.rules.builtin"

    def test_insertion_order(self):
        assert _IMPORTS_OK, "Imports failed"
        keys = list(RULES.keys())
        expected = [f"MD{i:03d}" for i in range(1, 17)]
        assert keys == expected


# =====================================================================
# MD001 — heading-increment
# =====================================================================

class TestMD001:

    def test_clean_sequential(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# H1\n\n## H2\n\n### H3\n"
        violations = _run_rule("MD001", text)
        assert len(violations) == 0

    def test_skip_level(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# H1\n\n### H3\n"
        violations = _run_rule("MD001", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD001"

    def test_decreasing_is_permitted(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# H1\n\n## H2\n\n### H3\n\n# Back to H1\n"
        violations = _run_rule("MD001", text)
        assert len(violations) == 0

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# H1\n\n### H3\n"
        violations = _run_rule("MD001", text)
        assert len(violations) > 0
        msg = violations[0].message
        assert "Heading level jumps from" in msg
        assert "expected" in msg

    def test_setext_heading_sequential(self):
        """Setext headings h1(==) -> h2(--) is a valid increment."""
        assert _IMPORTS_OK, "Imports failed"
        text = "H1\n==\n\nH2\n--\n"
        violations = _run_rule("MD001", text)
        assert len(violations) == 0


# =====================================================================
# MD002 — first-heading-h1
# =====================================================================

class TestMD002:

    def test_first_heading_is_h1(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# First\n\n## Second\n"
        violations = _run_rule("MD002", text)
        assert len(violations) == 0

    def test_first_heading_not_h1(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "## Not H1\n"
        violations = _run_rule("MD002", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD002"

    def test_no_headings(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "Just plain text\n"
        violations = _run_rule("MD002", text)
        assert len(violations) == 0

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "## Level 2\n"
        violations = _run_rule("MD002", text)
        assert len(violations) > 0
        assert "First heading must be level 1" in violations[0].message

    def test_setext_first_heading_not_h1(self):
        """Setext h2 as first heading triggers MD002."""
        assert _IMPORTS_OK, "Imports failed"
        text = "Not H1\n------\n"
        violations = _run_rule("MD002", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD002"


# =====================================================================
# MD003 — heading-style
# =====================================================================

class TestMD003:

    def test_all_atx_with_atx_config(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.heading_style = "atx"
        text = "# H1\n\n## H2\n"
        violations = _run_rule("MD003", text, c)
        assert len(violations) == 0

    def test_setext_when_atx_required(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.heading_style = "atx"
        text = "# H1\n\nH2\n--\n"
        violations = _run_rule("MD003", text, c)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD003"

    def test_consistent_uses_first(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.heading_style = "consistent"
        text = "# H1\n\n## H2\n"
        violations = _run_rule("MD003", text, c)
        assert len(violations) == 0

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.heading_style = "atx"
        text = "# H1\n\nH2\n--\n"
        violations = _run_rule("MD003", text, c)
        assert len(violations) > 0
        assert "Heading style must be" in violations[0].message

    def test_consistent_flags_mixed_after_first(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.heading_style = "consistent"
        # First heading is ATX, second is setext → should flag
        text = "# H1\n\nH2\n--\n"
        violations = _run_rule("MD003", text, c)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD003"

    def test_setext_config_flags_atx(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.heading_style = "setext"
        text = "H1\n==\n\n# Also H1\n"
        violations = _run_rule("MD003", text, c)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD003"


# =====================================================================
# MD004 — ul-style
# =====================================================================

class TestMD004:

    def test_all_dash_with_dash_config(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ul_style = "dash"
        text = "- item1\n- item2\n"
        violations = _run_rule("MD004", text, c)
        assert len(violations) == 0

    def test_wrong_marker(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ul_style = "dash"
        text = "- item1\n* item2\n"
        violations = _run_rule("MD004", text, c)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD004"

    def test_consistent_uses_first(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ul_style = "consistent"
        text = "* item1\n* item2\n"
        violations = _run_rule("MD004", text, c)
        assert len(violations) == 0

    def test_all_plus_with_plus_config(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ul_style = "plus"
        text = "+ item1\n+ item2\n"
        violations = _run_rule("MD004", text, c)
        assert len(violations) == 0

    def test_wrong_marker_with_plus_config(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ul_style = "plus"
        text = "- item1\n"
        violations = _run_rule("MD004", text, c)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD004"

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ul_style = "dash"
        text = "* bad\n"
        violations = _run_rule("MD004", text, c)
        assert len(violations) > 0
        assert "Unordered list marker must be" in violations[0].message

    def test_consistent_flags_second_marker(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ul_style = "consistent"
        text = "- item1\n* item2\n"
        violations = _run_rule("MD004", text, c)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD004"


# =====================================================================
# MD005 — ol-style
# =====================================================================

class TestMD005:

    def test_ordered_sequential(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ol_style = "ordered"
        text = "1. first\n2. second\n3. third\n"
        violations = _run_rule("MD005", text, c)
        assert len(violations) == 0

    def test_ordered_wrong_numbering(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ol_style = "ordered"
        text = "1. first\n1. second\n1. third\n"
        violations = _run_rule("MD005", text, c)
        assert len(violations) > 0

    def test_one_style_all_ones(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ol_style = "one"
        text = "1. first\n1. second\n1. third\n"
        violations = _run_rule("MD005", text, c)
        assert len(violations) == 0

    def test_one_style_non_one(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ol_style = "one"
        text = "1. first\n2. second\n"
        violations = _run_rule("MD005", text, c)
        assert len(violations) > 0

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ol_style = "ordered"
        text = "1. first\n1. second\n"
        violations = _run_rule("MD005", text, c)
        assert len(violations) > 0
        assert "Ordered list numbering must be" in violations[0].message

    def test_ordered_separate_blocks_restart(self):
        """Separate contiguous list blocks each start numbering from 1."""
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ol_style = "ordered"
        text = "1. first\n2. second\n\nParagraph\n\n1. a\n2. b\n"
        violations = _run_rule("MD005", text, c)
        assert len(violations) == 0

    def test_consistent_infers_ordered_from_first(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ol_style = "consistent"
        text = "1. first\n2. second\n3. third\n"
        violations = _run_rule("MD005", text, c)
        assert len(violations) == 0

    def test_consistent_infers_one_from_first(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ol_style = "consistent"
        text = "1. first\n1. second\n1. third\n"
        violations = _run_rule("MD005", text, c)
        assert len(violations) == 0

    def test_consistent_flags_mismatch(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.ol_style = "consistent"
        # First list uses ordered (1,2,3), so "1." repeated would violate
        text = "1. first\n2. second\n\n1. a\n1. b\n"
        violations = _run_rule("MD005", text, c)
        # The second block uses "one" style which conflicts with first block's "ordered"
        assert any(v.rule_id == "MD005" for v in violations)


# =====================================================================
# MD006 — code-fence-style
# =====================================================================

class TestMD006:

    def test_all_backtick(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.code_fence_style = "backtick"
        text = "# Title\n\n```\ncode\n```\n"
        violations = _run_rule("MD006", text, c)
        assert len(violations) == 0

    def test_tilde_when_backtick_required(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.code_fence_style = "backtick"
        text = "# Title\n\n~~~\ncode\n~~~\n"
        violations = _run_rule("MD006", text, c)
        assert len(violations) > 0

    def test_all_tilde(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.code_fence_style = "tilde"
        text = "# Title\n\n~~~\ncode\n~~~\n"
        violations = _run_rule("MD006", text, c)
        assert len(violations) == 0

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.code_fence_style = "backtick"
        text = "# Title\n\n~~~\ncode\n~~~\n"
        violations = _run_rule("MD006", text, c)
        assert len(violations) > 0
        assert "Code fence style must be" in violations[0].message

    def test_consistent_all_backtick(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.code_fence_style = "consistent"
        text = "# Title\n\n```\ncode\n```\n\n```\nmore\n```\n"
        violations = _run_rule("MD006", text, c)
        assert len(violations) == 0

    def test_consistent_flags_mixed(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.code_fence_style = "consistent"
        text = "# Title\n\n```\ncode\n```\n\n~~~\nmore\n~~~\n"
        violations = _run_rule("MD006", text, c)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD006"


# =====================================================================
# MD007 — line-length
# =====================================================================

class TestMD007:

    def test_within_limit(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.line_length = 80
        text = "# Title\n\n" + "a" * 80 + "\n"
        violations = _run_rule("MD007", text, c)
        assert len(violations) == 0

    def test_exceeds_limit(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.line_length = 80
        text = "# Title\n\n" + "a" * 81 + "\n"
        violations = _run_rule("MD007", text, c)
        md007 = [v for v in violations if v.rule_id == "MD007"]
        assert len(md007) > 0
        assert md007[0].column == 81  # limit + 1

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.line_length = 80
        text = "# Title\n\n" + "a" * 85 + "\n"
        violations = _run_rule("MD007", text, c)
        assert len(violations) > 0
        assert "Line length" in violations[0].message
        assert "exceeds maximum" in violations[0].message

    def test_url_exemption(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.line_length = 10
        # The text without the URL would be just "See " (4 chars, under limit)
        text = "# T\n\nSee https://example.com/a/b/c/d/e/f\n"
        violations = _run_rule("MD007", text, c)
        md007_on_3 = [v for v in violations if v.rule_id == "MD007" and v.line == 3]
        assert len(md007_on_3) == 0, "Line with URL should be exempt"

    def test_markdown_link_url_exemption(self):
        """Markdown link URL exempts line from length check."""
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.line_length = 15
        # "[click](https://example.com/very/long/path)" is 45 chars
        # Without URL: "[click]()" is 9 chars, under 15
        text = "# T\n\n[click](https://example.com/very/long/path)\n"
        violations = _run_rule("MD007", text, c)
        md007 = [v for v in violations if v.rule_id == "MD007" and v.line == 3]
        assert len(md007) == 0, "Markdown link URL should exempt line"

    def test_fenced_lines_exempt(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.line_length = 20
        text = "# T\n\n```\n" + "a" * 50 + "\n```\n"
        violations = _run_rule("MD007", text, c)
        md007 = [v for v in violations if v.rule_id == "MD007"]
        assert len(md007) == 0, "Lines inside fenced blocks should be exempt"


# =====================================================================
# MD008 — no-trailing-whitespace
# =====================================================================

class TestMD008:

    def test_clean(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Hello\n\nWorld\n"
        violations = _run_rule("MD008", text)
        assert len(violations) == 0

    def test_trailing_spaces(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "hello   \n"
        violations = _run_rule("MD008", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD008"
        assert violations[0].message == "Trailing whitespace"

    def test_trailing_tab(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "hello\t\n"
        violations = _run_rule("MD008", text)
        assert len(violations) > 0

    def test_column_position(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "hello   \n"
        violations = _run_rule("MD008", text)
        assert len(violations) > 0
        # "hello   " → first trailing whitespace at position 6 (1-indexed)
        assert violations[0].column == 6


# =====================================================================
# MD009 — no-trailing-blank-lines
# =====================================================================

class TestMD009:

    def test_single_trailing_newline_ok(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "hello\n"
        violations = _run_rule("MD009", text)
        assert len(violations) == 0

    def test_multiple_trailing_blank_lines(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "hello\n\n\n\n"
        violations = _run_rule("MD009", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD009"

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "hello\n\n\n\n"
        violations = _run_rule("MD009", text)
        assert len(violations) > 0
        assert "trailing blank line" in violations[0].message
        assert "expected at most 1" in violations[0].message

    def test_no_trailing_newline_ok(self):
        """Document without trailing newline should not trigger MD009."""
        assert _IMPORTS_OK, "Imports failed"
        text = "hello"
        violations = _run_rule("MD009", text)
        assert len(violations) == 0


# =====================================================================
# MD010 — blanks-around-headings
# =====================================================================

class TestMD010:

    def test_clean(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# H1\n\nContent\n\n## H2\n\nMore\n"
        violations = _run_rule("MD010", text)
        assert len(violations) == 0

    def test_heading_without_blank_above(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "Content\n## H2\n\nMore\n"
        violations = _run_rule("MD010", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD010"

    def test_heading_without_blank_below(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# H1\n\n## H2\nContent\n"
        violations = _run_rule("MD010", text)
        assert len(violations) > 0

    def test_heading_at_start_exempt(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# H1\n\nContent\n"
        violations = _run_rule("MD010", text)
        assert len(violations) == 0

    def test_heading_at_end_exempt(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "Content\n\n# Last\n"
        violations = _run_rule("MD010", text)
        assert len(violations) == 0

    def test_message(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "Content\n## H2\n\nMore\n"
        violations = _run_rule("MD010", text)
        assert len(violations) > 0
        assert "surrounded by blank lines" in violations[0].message

    def test_setext_heading_needs_blank_above(self):
        """Setext headings also need blank line above."""
        assert _IMPORTS_OK, "Imports failed"
        text = "Content\nH1\n==\n\nMore\n"
        violations = _run_rule("MD010", text)
        assert len(violations) > 0
        assert any(v.rule_id == "MD010" for v in violations)

    def test_setext_underline_not_recognized_after_blank_line(self):
        """Setext underline preceded by blank line MUST NOT be recognized as heading."""
        assert _IMPORTS_OK, "Imports failed"
        text = "# H1\n\nContent\n\n---\n\nMore\n"
        violations = _run_rule("MD010", text)
        # The '---' after a blank line is not a heading, so no heading-blank violation
        md010 = [v for v in violations if v.rule_id == "MD010"]
        assert len(md010) == 0


# =====================================================================
# MD011 — blanks-around-fences
# =====================================================================

class TestMD011:

    def test_clean(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\n```\ncode\n```\n\nAfter\n"
        violations = _run_rule("MD011", text)
        assert len(violations) == 0

    def test_fence_without_blank_before(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\nBefore\n```\ncode\n```\n\nAfter\n"
        violations = _run_rule("MD011", text)
        assert len(violations) > 0
        assert any(v.rule_id == "MD011" for v in violations)

    def test_fence_at_start_exempt(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "```\ncode\n```\n\nAfter\n"
        violations = _run_rule("MD011", text)
        assert len(violations) == 0

    def test_fence_at_end_exempt(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "Before\n\n```\ncode\n```\n"
        violations = _run_rule("MD011", text)
        assert len(violations) == 0

    def test_message(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\nBefore\n```\ncode\n```\n\nAfter\n"
        violations = _run_rule("MD011", text)
        assert len(violations) > 0
        assert any(
            "Fenced code block must be surrounded by blank lines" in v.message
            for v in violations
        )


# =====================================================================
# MD012 — no-bare-urls
# =====================================================================

class TestMD012:

    def test_link_syntax_clean(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\n[example](https://example.com)\n"
        violations = _run_rule("MD012", text)
        assert len(violations) == 0

    def test_bare_url_flagged(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\nVisit https://example.com for info\n"
        violations = _run_rule("MD012", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD012"

    def test_autolink_exempt(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\n<https://example.com>\n"
        violations = _run_rule("MD012", text)
        assert len(violations) == 0

    def test_code_span_exempt(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\nSee `https://example.com` for ref\n"
        violations = _run_rule("MD012", text)
        assert len(violations) == 0

    def test_link_ref_definition_exempt(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\n[ref]: https://example.com\n"
        violations = _run_rule("MD012", text)
        assert len(violations) == 0

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\nhttps://example.com\n"
        violations = _run_rule("MD012", text)
        assert len(violations) > 0
        assert "Bare URL" in violations[0].message
        assert "must be wrapped" in violations[0].message

    def test_column_position(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\nSee https://example.com\n"
        violations = _run_rule("MD012", text)
        assert len(violations) > 0
        # "See " is 4 chars → URL starts at column 5
        assert violations[0].column == 5

    def test_fenced_block_url_exempt(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\n```\nhttps://example.com\n```\n"
        violations = _run_rule("MD012", text)
        md012 = [v for v in violations if v.rule_id == "MD012"]
        assert len(md012) == 0


# =====================================================================
# MD013 — no-duplicate-headings
# =====================================================================

class TestMD013:

    def test_unique_headings(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Intro\n\n## A\n\n## B\n"
        violations = _run_rule("MD013", text)
        assert len(violations) == 0

    def test_duplicate_same_level(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\n## Section\n\n## Section\n"
        violations = _run_rule("MD013", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD013"

    def test_same_text_different_level_ok(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Intro\n\n## Intro\n"
        violations = _run_rule("MD013", text)
        assert len(violations) == 0

    def test_case_sensitive(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\n## Hello\n\n## hello\n"
        violations = _run_rule("MD013", text)
        # "Hello" and "hello" differ in case → not duplicates
        assert len(violations) == 0

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\n## Dup\n\n## Dup\n"
        violations = _run_rule("MD013", text)
        assert len(violations) > 0
        assert "Duplicate heading" in violations[0].message


# =====================================================================
# MD014 — unused-link-refs
# =====================================================================

class TestMD014:

    def test_used_ref(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\n[click here][ref]\n\n[ref]: https://example.com\n"
        violations = _run_rule("MD014", text)
        assert len(violations) == 0

    def test_unused_ref(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\nSome text\n\n[unused]: https://example.com\n"
        violations = _run_rule("MD014", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD014"

    def test_message_format(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\nText\n\n[myref]: https://example.com\n"
        violations = _run_rule("MD014", text)
        assert len(violations) > 0
        assert "Unused link reference" in violations[0].message

    def test_violation_on_definition_line(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Title\n\nText\n\n[myref]: https://example.com\n"
        violations = _run_rule("MD014", text)
        assert len(violations) > 0
        # Definition is on line 5
        assert violations[0].line == 5


# =====================================================================
# MD015 — list-marker-space
# =====================================================================

class TestMD015:

    def test_clean(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "- item1\n- item2\n1. ordered\n"
        violations = _run_rule("MD015", text)
        assert len(violations) == 0

    def test_multiple_spaces_after_ul_marker(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "-  item1\n"
        violations = _run_rule("MD015", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD015"
        assert violations[0].message == "List marker must be followed by exactly one space"

    def test_multiple_spaces_after_ol_marker(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "1.  item1\n"
        violations = _run_rule("MD015", text)
        assert len(violations) > 0

    def test_column_position(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "-  item\n"
        violations = _run_rule("MD015", text)
        assert len(violations) > 0
        # "-" is col 1, so character after marker is col 2
        assert violations[0].column == 2


# =====================================================================
# MD016 — heading-hash-space
# =====================================================================

class TestMD016:

    def test_clean(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# Hello\n\n## World\n"
        violations = _run_rule("MD016", text)
        assert len(violations) == 0

    def test_no_space_after_hash(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "#Hello\n"
        violations = _run_rule("MD016", text)
        assert len(violations) > 0
        assert violations[0].rule_id == "MD016"

    def test_multiple_spaces_after_hash(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "#  Hello\n"
        violations = _run_rule("MD016", text)
        assert len(violations) > 0

    def test_message(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "#Hello\n"
        violations = _run_rule("MD016", text)
        assert len(violations) > 0
        assert violations[0].message == (
            "Heading hash sequence must be followed by exactly one space"
        )

    def test_column_position(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "#Hello\n"
        violations = _run_rule("MD016", text)
        assert len(violations) > 0
        # "#" is col 1, character after hash sequence is col 2
        assert violations[0].column == 2

    def test_level2_column(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "##Hello\n"
        violations = _run_rule("MD016", text)
        assert len(violations) > 0
        # "##" occupies cols 1-2, character after hashes is col 3
        assert violations[0].column == 3


# =====================================================================
# Additional cross-cutting tests
# =====================================================================

class TestMD001MultipleViolations:

    def test_multiple_skip_violations(self):
        assert _IMPORTS_OK, "Imports failed"
        text = "# H1\n\n### H3\n\n###### H6\n"
        violations = _run_rule("MD001", text)
        # h1→h3 is a skip, h3→h6 is a skip: expect at least 2
        assert len(violations) >= 2


class TestRulesDisabledConfig:

    def test_disabled_rules_return_empty(self):
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        for rid in RULES:
            c.rules[rid].enabled = False
        # Create text that would trigger many rules
        text = "## Bad heading  \n* mixed\nhttps://example.com\n"
        lines = text.splitlines()
        for rid in RULES:
            violations = RULES[rid](lines, c, "test.md")
            assert violations == [], f"{rid} should return [] when disabled"


# =====================================================================
# Setext heading detection edge cases (Section 3.4)
# =====================================================================

class TestSetextDetection:

    def test_dash_after_blank_not_heading(self):
        """--- after a blank line must not be recognized as a setext heading."""
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.heading_style = "atx"
        text = "# H1\n\nSome text\n\n---\n"
        violations = _run_rule("MD003", text, c)
        md003 = [v for v in violations if v.rule_id == "MD003"]
        assert len(md003) == 0

    def test_dash_after_list_not_heading(self):
        """--- after a list item must not be recognized as a setext heading."""
        assert _IMPORTS_OK, "Imports failed"
        c = Config()
        c.heading_style = "atx"
        text = "# H1\n\n- item\n---\n"
        violations = _run_rule("MD003", text, c)
        md003 = [v for v in violations if v.rule_id == "MD003"]
        assert len(md003) == 0
