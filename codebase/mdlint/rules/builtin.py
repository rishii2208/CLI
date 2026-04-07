import re
from typing import Callable

from mdlint.config import Config
from mdlint.violation import Violation


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

ATX_HEADING_RE = re.compile(r"^(#{1,6})(\s*)(.*?)\s*#*\s*$")
SETEXT_UNDERLINE_RE = re.compile(r"^(=+|-+)\s*$")
FENCE_OPEN_RE = re.compile(r"^(\s*)((`{3,})|(~{3,}))(.*)?$")
UL_ITEM_RE = re.compile(r"^(\s*)([-*+])(\s+)(.*)$")
OL_ITEM_RE = re.compile(r"^(\s*)(\d+)([.)])(\s+)(.*)$")
BARE_URL_RE = re.compile(r"\bhttps?://[^\s<>()\[\]`]+")
LINK_REF_DEF_RE = re.compile(r"^\s*\[[^\]]+\]:\s*\S+")
INLINE_LINK_RE = re.compile(r"\[[^\]]*\]\([^)]*\)")


def _parse_fence_ranges(lines: list[str]) -> list[tuple[int, int]]:
    """Return list of (open_idx, close_idx) for fenced code blocks (0-indexed)."""
    ranges = []
    i = 0
    while i < len(lines):
        m = FENCE_OPEN_RE.match(lines[i])
        if m:
            fence_char = lines[i].strip()[0]
            fence_len = len(m.group(2).strip()) if m.group(2) else 0
            # count the actual fence chars
            stripped = lines[i].lstrip()
            fence_len = 0
            for ch in stripped:
                if ch == fence_char:
                    fence_len += 1
                else:
                    break
            open_idx = i
            j = i + 1
            closed = False
            while j < len(lines):
                close_stripped = lines[j].lstrip()
                if close_stripped.startswith(fence_char):
                    close_count = 0
                    for ch in close_stripped:
                        if ch == fence_char:
                            close_count += 1
                        else:
                            break
                    # rest must be only whitespace
                    remainder = close_stripped[close_count:]
                    if close_count >= fence_len and remainder.strip() == "":
                        ranges.append((open_idx, j))
                        i = j + 1
                        closed = True
                        break
                j += 1
            if not closed:
                # unclosed fence extends to end of document
                ranges.append((open_idx, len(lines) - 1))
                break
        else:
            i += 1
    return ranges


def _is_in_fence(line_idx: int, fence_ranges: list[tuple[int, int]]) -> bool:
    """Check if a 0-indexed line is inside a fenced code block (inclusive of open/close)."""
    for open_idx, close_idx in fence_ranges:
        if open_idx <= line_idx <= close_idx:
            return True
    return False


def _is_inside_fence_content(line_idx: int, fence_ranges: list[tuple[int, int]]) -> bool:
    """Check if a 0-indexed line is inside fence content (between open and close inclusive)."""
    return _is_in_fence(line_idx, fence_ranges)


def _detect_headings(lines: list[str], fence_ranges: list[tuple[int, int]]) -> list[tuple[int, int, str]]:
    """
    Return list of (line_idx_0based, level, style) for all headings.
    style is 'atx' or 'setext'.
    """
    headings = []
    i = 0
    while i < len(lines):
        if _is_in_fence(i, fence_ranges):
            i += 1
            continue
        # Check ATX
        m = ATX_HEADING_RE.match(lines[i])
        if m:
            level = len(m.group(1))
            headings.append((i, level, "atx"))
            i += 1
            continue
        # Check setext: current line is text, next line is underline
        if i + 1 < len(lines):
            m_under = SETEXT_UNDERLINE_RE.match(lines[i + 1])
            if m_under and not _is_in_fence(i + 1, fence_ranges):
                # Preceding line must be non-empty, non-blank
                text_line = lines[i]
                if text_line.strip() != "":
                    # Must NOT be: blank, heading, fence, or list item
                    is_heading = ATX_HEADING_RE.match(text_line) is not None
                    is_fence = FENCE_OPEN_RE.match(text_line) is not None
                    is_list = UL_ITEM_RE.match(text_line) is not None or OL_ITEM_RE.match(text_line) is not None
                    # check if preceding line is blank
                    is_blank = text_line.strip() == ""
                    if not is_heading and not is_fence and not is_list and not is_blank:
                        underline_char = m_under.group(1)[0]
                        level = 1 if underline_char == "=" else 2
                        headings.append((i, level, "setext"))
                        i += 2  # skip underline
                        continue
        i += 1
    return headings


def _get_code_spans(line: str) -> list[tuple[int, int]]:
    """Return list of (start, end) ranges for backtick code spans in a line (0-indexed)."""
    spans = []
    i = 0
    while i < len(line):
        if line[i] == '`':
            # count backticks
            bt_start = i
            bt_count = 0
            while i < len(line) and line[i] == '`':
                bt_count += 1
                i += 1
            # find matching closing backticks
            closing = '`' * bt_count
            close_pos = line.find(closing, i)
            if close_pos != -1:
                spans.append((bt_start, close_pos + bt_count))
                i = close_pos + bt_count
            # else no closing found, not a code span
        else:
            i += 1
    return spans


def _is_in_code_span(pos: int, code_spans: list[tuple[int, int]]) -> bool:
    for start, end in code_spans:
        if start <= pos < end:
            return True
    return False


# ---------------------------------------------------------------------------
# Rule implementations
# ---------------------------------------------------------------------------


def check_md001(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """Heading levels must increment by exactly one."""
    if not config.is_rule_enabled("MD001"):
        return []
    severity = config.severity_of("MD001")
    fence_ranges = _parse_fence_ranges(lines)
    headings = _detect_headings(lines, fence_ranges)
    violations = []
    prev_level = None
    for line_idx, level, style in headings:
        if prev_level is not None and level > prev_level and level != prev_level + 1:
            expected = prev_level + 1
            violations.append(Violation(
                file_path=file_path,
                line=line_idx + 1,
                column=1,
                rule_id="MD001",
                severity=severity,
                message=f"Heading level jumps from h{prev_level} to h{level}; expected h{expected}",
            ))
        prev_level = level
    return violations


def check_md002(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """First heading must be level 1."""
    if not config.is_rule_enabled("MD002"):
        return []
    severity = config.severity_of("MD002")
    fence_ranges = _parse_fence_ranges(lines)
    headings = _detect_headings(lines, fence_ranges)
    if not headings:
        return []
    line_idx, level, style = headings[0]
    if level != 1:
        return [Violation(
            file_path=file_path,
            line=line_idx + 1,
            column=1,
            rule_id="MD002",
            severity=severity,
            message=f"First heading must be level 1, found level {level}",
        )]
    return []


def check_md003(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """Heading style consistency."""
    if not config.is_rule_enabled("MD003"):
        return []
    severity = config.severity_of("MD003")
    fence_ranges = _parse_fence_ranges(lines)
    headings = _detect_headings(lines, fence_ranges)
    if not headings:
        return []

    enforced_style = config.heading_style
    if enforced_style == "consistent":
        enforced_style = headings[0][2]  # style of first heading

    violations = []
    for line_idx, level, style in headings:
        if style != enforced_style:
            violations.append(Violation(
                file_path=file_path,
                line=line_idx + 1,
                column=1,
                rule_id="MD003",
                severity=severity,
                message=f"Heading style must be {enforced_style}, found {style}",
            ))
    return violations


def check_md004(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """Unordered list style consistency."""
    if not config.is_rule_enabled("MD004"):
        return []
    severity = config.severity_of("MD004")
    fence_ranges = _parse_fence_ranges(lines)

    style_map = {"dash": "-", "asterisk": "*", "plus": "+"}
    enforced = config.ul_style
    if enforced in style_map:
        expected_marker = style_map[enforced]
    else:
        expected_marker = None  # will be set from first occurrence

    violations = []
    for i, line in enumerate(lines):
        if _is_in_fence(i, fence_ranges):
            continue
        m = UL_ITEM_RE.match(line)
        if m:
            marker = m.group(2)
            if expected_marker is None:
                expected_marker = marker
            elif marker != expected_marker:
                violations.append(Violation(
                    file_path=file_path,
                    line=i + 1,
                    column=1,
                    rule_id="MD004",
                    severity=severity,
                    message=f"Unordered list marker must be '{expected_marker}', found '{marker}'",
                ))
    return violations


def check_md005(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """Ordered list numbering style consistency."""
    if not config.is_rule_enabled("MD005"):
        return []
    severity = config.severity_of("MD005")
    fence_ranges = _parse_fence_ranges(lines)

    ol_style = config.ol_style

    # Collect ordered list items with their info
    ol_items = []
    for i, line in enumerate(lines):
        if _is_in_fence(i, fence_ranges):
            continue
        m = OL_ITEM_RE.match(line)
        if m:
            indent = m.group(1)
            number = m.group(2)
            ol_items.append((i, len(indent), int(number), number))

    if not ol_items:
        return []

    # Group into contiguous list blocks
    # Two consecutive items are in the same block when they share indent width
    # and are separated by zero blank lines or exactly one blank line with no
    # intervening non-list content.
    blocks: list[list[tuple[int, int, int, str]]] = []
    current_block: list[tuple[int, int, int, str]] = []

    for idx, (line_idx, indent_width, number, number_str) in enumerate(ol_items):
        if not current_block:
            current_block.append((line_idx, indent_width, number, number_str))
        else:
            prev_line_idx, prev_indent, _, _ = current_block[-1]
            if indent_width != prev_indent:
                blocks.append(current_block)
                current_block = [(line_idx, indent_width, number, number_str)]
            else:
                # Check gap between prev and current
                gap_start = prev_line_idx + 1
                gap_end = line_idx
                gap_lines = lines[gap_start:gap_end]
                blank_count = 0
                has_non_list = False
                for gl in gap_lines:
                    if gl.strip() == "":
                        blank_count += 1
                    else:
                        # Check if it's a list item
                        if not OL_ITEM_RE.match(gl) and not UL_ITEM_RE.match(gl):
                            has_non_list = True
                if blank_count <= 1 and not has_non_list:
                    current_block.append((line_idx, indent_width, number, number_str))
                else:
                    blocks.append(current_block)
                    current_block = [(line_idx, indent_width, number, number_str)]
    if current_block:
        blocks.append(current_block)

    # Determine enforced style
    if ol_style == "consistent":
        # Style of first list block determines
        first_block = blocks[0]
        if len(first_block) >= 2:
            # Check if it's "one" style (all 1.) or "ordered" (1, 2, 3, ...)
            if all(num == 1 for _, _, num, _ in first_block):
                enforced = "one"
            else:
                enforced = "ordered"
        else:
            # Single item: check if it's 1
            if first_block[0][2] == 1:
                # Ambiguous; assume ordered (1 is valid for both)
                # But we need to look at subsequent blocks too
                enforced = "ordered"
            else:
                enforced = "ordered"
    else:
        enforced = ol_style

    violations = []
    for block in blocks:
        if enforced == "one":
            for line_idx, indent_width, number, number_str in block:
                if number_str != "1":
                    violations.append(Violation(
                        file_path=file_path,
                        line=line_idx + 1,
                        column=1,
                        rule_id="MD005",
                        severity=severity,
                        message=f"Ordered list numbering must be one, found 'ordered'",
                    ))
        elif enforced == "ordered":
            expected_num = 1
            for line_idx, indent_width, number, number_str in block:
                if number != expected_num:
                    violations.append(Violation(
                        file_path=file_path,
                        line=line_idx + 1,
                        column=1,
                        rule_id="MD005",
                        severity=severity,
                        message=f"Ordered list numbering must be ordered, found 'one'",
                    ))
                expected_num += 1

    return violations


def check_md006(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """Code fence style consistency."""
    if not config.is_rule_enabled("MD006"):
        return []
    severity = config.severity_of("MD006")

    style_map = {"backtick": "`", "tilde": "~"}
    enforced = config.code_fence_style
    if enforced in style_map:
        expected_char = style_map[enforced]
    else:
        expected_char = None

    violations = []
    i = 0
    while i < len(lines):
        m = FENCE_OPEN_RE.match(lines[i])
        if m:
            fence_char = lines[i].lstrip()[0]
            fence_stripped = lines[i].lstrip()
            fence_len = 0
            for ch in fence_stripped:
                if ch == fence_char:
                    fence_len += 1
                else:
                    break

            actual_style = "backtick" if fence_char == "`" else "tilde"
            if expected_char is None:
                expected_char = fence_char
            elif fence_char != expected_char:
                expected_style = "backtick" if expected_char == "`" else "tilde"
                violations.append(Violation(
                    file_path=file_path,
                    line=i + 1,
                    column=1,
                    rule_id="MD006",
                    severity=severity,
                    message=f"Code fence style must be {expected_style}, found '{actual_style}'",
                ))

            # Skip to closing fence
            j = i + 1
            while j < len(lines):
                close_stripped = lines[j].lstrip()
                if close_stripped.startswith(fence_char):
                    close_count = 0
                    for ch in close_stripped:
                        if ch == fence_char:
                            close_count += 1
                        else:
                            break
                    remainder = close_stripped[close_count:]
                    if close_count >= fence_len and remainder.strip() == "":
                        i = j + 1
                        break
                j += 1
            else:
                i = len(lines)
        else:
            i += 1
    return violations


def check_md007(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """Line length check."""
    if not config.is_rule_enabled("MD007"):
        return []
    severity = config.severity_of("MD007")
    limit = config.line_length
    fence_ranges = _parse_fence_ranges(lines)

    url_re = re.compile(r"\bhttps?://[^\s<>()\[\]`]+")

    violations = []
    for i, line in enumerate(lines):
        if _is_in_fence(i, fence_ranges):
            continue
        if len(line) <= limit:
            continue

        # Check URL exemption
        urls = list(url_re.finditer(line))
        if urls:
            # Remove all URLs and check if remaining length is within limit
            remaining = line
            for url_match in reversed(urls):
                remaining = remaining[:url_match.start()] + remaining[url_match.end():]
            if len(remaining) <= limit:
                continue

        violations.append(Violation(
            file_path=file_path,
            line=i + 1,
            column=limit + 1,
            rule_id="MD007",
            severity=severity,
            message=f"Line length {len(line)} exceeds maximum {limit}",
        ))
    return violations


def check_md008(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """No trailing whitespace."""
    if not config.is_rule_enabled("MD008"):
        return []
    severity = config.severity_of("MD008")
    violations = []
    for i, line in enumerate(lines):
        if line != line.rstrip(" \t"):
            stripped = line.rstrip(" \t")
            col = len(stripped) + 1
            violations.append(Violation(
                file_path=file_path,
                line=i + 1,
                column=col,
                rule_id="MD008",
                severity=severity,
                message="Trailing whitespace",
            ))
    return violations


def check_md009(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """No trailing blank lines."""
    if not config.is_rule_enabled("MD009"):
        return []
    severity = config.severity_of("MD009")

    if not lines:
        return []

    # Count trailing blank lines
    trailing_blank = 0
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].strip() == "":
            trailing_blank += 1
        else:
            break

    # A single trailing blank line (the last line being empty) is permitted.
    # More than 1 trailing blank line is a violation.
    if trailing_blank > 1:
        return [Violation(
            file_path=file_path,
            line=len(lines),
            column=1,
            rule_id="MD009",
            severity=severity,
            message=f"Document has {trailing_blank} trailing blank lines; expected at most 1",
        )]
    return []


def check_md010(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """Blanks around headings."""
    if not config.is_rule_enabled("MD010"):
        return []
    severity = config.severity_of("MD010")
    fence_ranges = _parse_fence_ranges(lines)
    headings = _detect_headings(lines, fence_ranges)

    violations = []
    for line_idx, level, style in headings:
        # Determine the range of lines this heading occupies
        if style == "setext":
            heading_start = line_idx
            heading_end = line_idx + 1  # underline line
        else:
            heading_start = line_idx
            heading_end = line_idx

        # Check blank line above (unless at very start)
        if heading_start > 0:
            above = lines[heading_start - 1]
            if above.strip() != "":
                violations.append(Violation(
                    file_path=file_path,
                    line=heading_start + 1,
                    column=1,
                    rule_id="MD010",
                    severity=severity,
                    message="Heading must be surrounded by blank lines",
                ))
                continue  # only one violation per heading

        # Check blank line below (unless at very end)
        if heading_end < len(lines) - 1:
            below = lines[heading_end + 1]
            if below.strip() != "":
                violations.append(Violation(
                    file_path=file_path,
                    line=heading_start + 1,
                    column=1,
                    rule_id="MD010",
                    severity=severity,
                    message="Heading must be surrounded by blank lines",
                ))
    return violations


def check_md011(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """Blanks around fences."""
    if not config.is_rule_enabled("MD011"):
        return []
    severity = config.severity_of("MD011")
    fence_ranges = _parse_fence_ranges(lines)

    violations = []
    for open_idx, close_idx in fence_ranges:
        # Check blank line before opening fence (unless at very start)
        if open_idx > 0:
            above = lines[open_idx - 1]
            if above.strip() != "":
                violations.append(Violation(
                    file_path=file_path,
                    line=open_idx + 1,
                    column=1,
                    rule_id="MD011",
                    severity=severity,
                    message="Fenced code block must be surrounded by blank lines",
                ))

        # Check blank line after closing fence (unless at very end)
        if close_idx < len(lines) - 1:
            below = lines[close_idx + 1]
            if below.strip() != "":
                violations.append(Violation(
                    file_path=file_path,
                    line=close_idx + 1,
                    column=1,
                    rule_id="MD011",
                    severity=severity,
                    message="Fenced code block must be surrounded by blank lines",
                ))
    return violations


def check_md012(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """No bare URLs."""
    if not config.is_rule_enabled("MD012"):
        return []
    severity = config.severity_of("MD012")
    fence_ranges = _parse_fence_ranges(lines)

    violations = []
    for i, line in enumerate(lines):
        if _is_in_fence(i, fence_ranges):
            continue

        # Skip link reference definitions
        if LINK_REF_DEF_RE.match(line):
            continue

        code_spans = _get_code_spans(line)

        # Find inline links to get their URL ranges
        inline_link_ranges: list[tuple[int, int]] = []
        for m in INLINE_LINK_RE.finditer(line):
            inline_link_ranges.append((m.start(), m.end()))

        for m in BARE_URL_RE.finditer(line):
            url = m.group()
            start = m.start()
            end = m.end()

            # Check if inside code span
            if _is_in_code_span(start, code_spans):
                continue

            # Check if autolink <url>
            if start > 0 and line[start - 1] == '<' and end < len(line) and line[end] == '>':
                continue

            # Check if inside inline link parentheses [text](url)
            in_inline_link = False
            for link_start, link_end in inline_link_ranges:
                if link_start <= start and end <= link_end:
                    in_inline_link = True
                    break
            if in_inline_link:
                continue

            violations.append(Violation(
                file_path=file_path,
                line=i + 1,
                column=start + 1,
                rule_id="MD012",
                severity=severity,
                message=f"Bare URL '{url}' must be wrapped in a Markdown link or autolink",
            ))
    return violations


def check_md013(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """No duplicate headings at the same level."""
    if not config.is_rule_enabled("MD013"):
        return []
    severity = config.severity_of("MD013")
    fence_ranges = _parse_fence_ranges(lines)
    headings = _detect_headings(lines, fence_ranges)

    # Track heading texts by level
    seen: dict[int, dict[str, int]] = {}  # level -> {text: first_line_idx}
    violations = []

    for line_idx, level, style in headings:
        # Extract heading text
        if style == "atx":
            m = ATX_HEADING_RE.match(lines[line_idx])
            if m:
                text = m.group(3).strip()
            else:
                text = ""
        else:
            text = lines[line_idx].strip()

        if level not in seen:
            seen[level] = {}

        if text in seen[level]:
            violations.append(Violation(
                file_path=file_path,
                line=line_idx + 1,
                column=1,
                rule_id="MD013",
                severity=severity,
                message=f"Duplicate heading '{text}' at level {level}",
            ))
        else:
            seen[level][text] = line_idx

    return violations


def check_md014(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """Unused link reference definitions."""
    if not config.is_rule_enabled("MD014"):
        return []
    severity = config.severity_of("MD014")
    fence_ranges = _parse_fence_ranges(lines)

    # Find all link reference definitions
    link_ref_def_re = re.compile(r"^\s*\[([^\]]+)\]:\s*\S+")
    definitions: list[tuple[int, str]] = []  # (line_idx, label)
    for i, line in enumerate(lines):
        if _is_in_fence(i, fence_ranges):
            continue
        m = link_ref_def_re.match(line)
        if m:
            definitions.append((i, m.group(1)))

    if not definitions:
        return []

    # Build full text for reference checking (excluding definitions and fenced blocks)
    # A reference is [label] or [text][label] or [][label]
    # We need to find uses of each label
    ref_use_re = re.compile(r"\[([^\]]*)\]\[([^\]]*)\]|\[([^\]]+)\](?!\s*[:\[(])")

    used_labels: set[str] = set()
    for i, line in enumerate(lines):
        if _is_in_fence(i, fence_ranges):
            continue
        # Skip the definition lines themselves for reference scanning
        is_def_line = False
        for def_idx, _ in definitions:
            if i == def_idx:
                is_def_line = True
                break
        if is_def_line:
            continue

        for m in ref_use_re.finditer(line):
            if m.group(2) is not None:
                # [text][label] form - label is group 2, or if empty, text is group 1
                label = m.group(2) if m.group(2) else m.group(1)
                used_labels.add(label.lower())
            elif m.group(3) is not None:
                # [label] shortcut form
                used_labels.add(m.group(3).lower())

    violations = []
    for line_idx, label in definitions:
        if label.lower() not in used_labels:
            violations.append(Violation(
                file_path=file_path,
                line=line_idx + 1,
                column=1,
                rule_id="MD014",
                severity=severity,
                message=f"Unused link reference definition '{label}'",
            ))
    return violations


def check_md015(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """List marker must be followed by exactly one space."""
    if not config.is_rule_enabled("MD015"):
        return []
    severity = config.severity_of("MD015")
    fence_ranges = _parse_fence_ranges(lines)
    violations = []

    for i, line in enumerate(lines):
        if _is_in_fence(i, fence_ranges):
            continue
        # Check unordered list
        m = UL_ITEM_RE.match(line)
        if m:
            space_after = m.group(3)
            if space_after != " ":
                # Column = position right after the marker (1-indexed)
                col = len(m.group(1)) + len(m.group(2)) + 1
                violations.append(Violation(
                    file_path=file_path,
                    line=i + 1,
                    column=col,
                    rule_id="MD015",
                    severity=severity,
                    message="List marker must be followed by exactly one space",
                ))
            continue

        # Check ordered list
        m = OL_ITEM_RE.match(line)
        if m:
            space_after = m.group(4)
            if space_after != " ":
                col = len(m.group(1)) + len(m.group(2)) + len(m.group(3)) + 1
                violations.append(Violation(
                    file_path=file_path,
                    line=i + 1,
                    column=col,
                    rule_id="MD015",
                    severity=severity,
                    message="List marker must be followed by exactly one space",
                ))
    return violations


def check_md016(lines: list[str], config: Config, file_path: str) -> list[Violation]:
    """Heading hash sequence must be followed by exactly one space."""
    if not config.is_rule_enabled("MD016"):
        return []
    severity = config.severity_of("MD016")
    fence_ranges = _parse_fence_ranges(lines)
    violations = []

    for i, line in enumerate(lines):
        if _is_in_fence(i, fence_ranges):
            continue
        m = ATX_HEADING_RE.match(line)
        if m:
            hashes = m.group(1)
            space = m.group(2)
            text = m.group(3)
            # Only flag if there's heading text (not a line of just hashes)
            if text and space != " ":
                col = len(hashes) + 1
                violations.append(Violation(
                    file_path=file_path,
                    line=i + 1,
                    column=col,
                    rule_id="MD016",
                    severity=severity,
                    message="Heading hash sequence must be followed by exactly one space",
                ))
    return violations


# ---------------------------------------------------------------------------
# Rule registry
# ---------------------------------------------------------------------------

RULES: dict[str, Callable[[list[str], Config, str], list[Violation]]] = {
    "MD001": check_md001,
    "MD002": check_md002,
    "MD003": check_md003,
    "MD004": check_md004,
    "MD005": check_md005,
    "MD006": check_md006,
    "MD007": check_md007,
    "MD008": check_md008,
    "MD009": check_md009,
    "MD010": check_md010,
    "MD011": check_md011,
    "MD012": check_md012,
    "MD013": check_md013,
    "MD014": check_md014,
    "MD015": check_md015,
    "MD016": check_md016,
}
