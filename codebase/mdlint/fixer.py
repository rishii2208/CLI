import re

from mdlint.config import Config


ATX_HEADING_RE = re.compile(r"^(#{1,6})(\s*)(.*?)\s*#*\s*$")
SETEXT_UNDERLINE_RE = re.compile(r"^(=+|-+)\s*$")
UL_ITEM_RE = re.compile(r"^(\s*)([-*+])(\s+)(.*)$")
OL_ITEM_RE = re.compile(r"^(\s*)(\d+)([.)])(\s+)(.*)$")
FENCE_OPEN_RE = re.compile(r"^(\s*)((`{3,})|(~{3,}))(.*)?$")


class Fixer:
    def __init__(self, config: Config) -> None:
        self.config = config

    def fix_text(self, text: str) -> tuple[str, list[str]]:
        applied_fixes: list[str] = []

        # Determine if input had trailing newline
        had_trailing_newline = text.endswith("\n") if text else False

        # --- Pass 1: MD008 - strip trailing whitespace ---
        if self.config.is_rule_enabled("MD008"):
            lines = text.splitlines()
            new_lines = []
            for i, line in enumerate(lines):
                stripped = line.rstrip(" \t")
                if stripped != line:
                    applied_fixes.append(f"MD008: stripped trailing whitespace on line {i + 1}")
                new_lines.append(stripped)
            # Reconstruct text preserving trailing newline behavior
            text = "\n".join(new_lines)
            if had_trailing_newline:
                text += "\n"

        # --- Pass 2: MD016 - normalize heading hash spacing ---
        if self.config.is_rule_enabled("MD016"):
            lines = text.splitlines()
            new_lines = []
            fence_ranges = self._parse_fence_ranges(lines)
            for i, line in enumerate(lines):
                if self._is_in_fence(i, fence_ranges):
                    new_lines.append(line)
                    continue
                m = ATX_HEADING_RE.match(line)
                if m:
                    hashes = m.group(1)
                    space = m.group(2)
                    rest = m.group(3)
                    if rest and space != " ":
                        # Reconstruct: hashes + " " + text (strip trailing # from original match)
                        new_line = hashes + " " + rest
                        new_lines.append(new_line)
                        applied_fixes.append(f"MD016: normalized heading hash spacing on line {i + 1}")
                        continue
                new_lines.append(line)
            text = "\n".join(new_lines)
            if had_trailing_newline:
                text += "\n"

        # --- Pass 3: MD015 - normalize list marker spacing ---
        if self.config.is_rule_enabled("MD015"):
            lines = text.splitlines()
            new_lines = []
            fence_ranges = self._parse_fence_ranges(lines)
            for i, line in enumerate(lines):
                if self._is_in_fence(i, fence_ranges):
                    new_lines.append(line)
                    continue
                # Unordered list
                m = UL_ITEM_RE.match(line)
                if m:
                    indent = m.group(1)
                    marker = m.group(2)
                    space = m.group(3)
                    content = m.group(4)
                    if space != " ":
                        new_line = indent + marker + " " + content
                        new_lines.append(new_line)
                        applied_fixes.append(f"MD015: normalized list marker spacing on line {i + 1}")
                        continue
                    new_lines.append(line)
                    continue
                # Ordered list
                m = OL_ITEM_RE.match(line)
                if m:
                    indent = m.group(1)
                    number = m.group(2)
                    delim = m.group(3)
                    space = m.group(4)
                    content = m.group(5)
                    if space != " ":
                        new_line = indent + number + delim + " " + content
                        new_lines.append(new_line)
                        applied_fixes.append(f"MD015: normalized list marker spacing on line {i + 1}")
                        continue
                    new_lines.append(line)
                    continue
                new_lines.append(line)
            text = "\n".join(new_lines)
            if had_trailing_newline:
                text += "\n"

        # --- Pass 4: MD004 - rewrite unordered list markers ---
        if self.config.is_rule_enabled("MD004"):
            style = self.config.ul_style
            style_map = {"dash": "-", "asterisk": "*", "plus": "+"}
            target_marker = None
            if style in style_map:
                target_marker = style_map[style]
            elif style == "consistent":
                # Resolve from first occurrence
                lines = text.splitlines()
                fence_ranges = self._parse_fence_ranges(lines)
                for idx, line in enumerate(lines):
                    if self._is_in_fence(idx, fence_ranges):
                        continue
                    m = UL_ITEM_RE.match(line)
                    if m:
                        target_marker = m.group(2)
                        break

            if target_marker is not None:
                lines = text.splitlines()
                new_lines = []
                fence_ranges = self._parse_fence_ranges(lines)
                for i, line in enumerate(lines):
                    if self._is_in_fence(i, fence_ranges):
                        new_lines.append(line)
                        continue
                    m = UL_ITEM_RE.match(line)
                    if m:
                        indent = m.group(1)
                        marker = m.group(2)
                        space = m.group(3)
                        content = m.group(4)
                        if marker != target_marker:
                            new_line = indent + target_marker + space + content
                            new_lines.append(new_line)
                            applied_fixes.append(f"MD004: rewrote list marker on line {i + 1} to '{target_marker}'")
                            continue
                    new_lines.append(line)
                text = "\n".join(new_lines)
                if had_trailing_newline:
                    text += "\n"

        # --- Pass 5: MD003 - convert heading styles ---
        if self.config.is_rule_enabled("MD003"):
            heading_style = self.config.heading_style
            if heading_style == "consistent":
                # Resolve from first heading
                lines = text.splitlines()
                fence_ranges = self._parse_fence_ranges(lines)
                first_style = None
                i = 0
                while i < len(lines):
                    if self._is_in_fence(i, fence_ranges):
                        i += 1
                        continue
                    m = ATX_HEADING_RE.match(lines[i])
                    if m and m.group(3):
                        first_style = "atx"
                        break
                    # Check setext
                    if i + 1 < len(lines):
                        m_under = SETEXT_UNDERLINE_RE.match(lines[i + 1])
                        if m_under and not self._is_in_fence(i + 1, fence_ranges):
                            text_line = lines[i]
                            if text_line.strip() != "":
                                is_heading = ATX_HEADING_RE.match(text_line) is not None
                                is_fence = FENCE_OPEN_RE.match(text_line) is not None
                                is_list = UL_ITEM_RE.match(text_line) is not None or OL_ITEM_RE.match(text_line) is not None
                                if not is_heading and not is_fence and not is_list:
                                    first_style = "setext"
                                    break
                    i += 1
                heading_style = first_style

            if heading_style == "atx":
                lines = text.splitlines()
                new_lines = []
                fence_ranges = self._parse_fence_ranges(lines)
                skip_next = False
                for i, line in enumerate(lines):
                    if skip_next:
                        skip_next = False
                        continue
                    if self._is_in_fence(i, fence_ranges):
                        new_lines.append(line)
                        continue
                    # Check if this line + next form a setext heading
                    if i + 1 < len(lines) and not self._is_in_fence(i + 1, fence_ranges):
                        m_under = SETEXT_UNDERLINE_RE.match(lines[i + 1])
                        if m_under and line.strip() != "":
                            is_heading = ATX_HEADING_RE.match(line) is not None
                            is_fence = FENCE_OPEN_RE.match(line) is not None
                            is_list = UL_ITEM_RE.match(line) is not None or OL_ITEM_RE.match(line) is not None
                            if not is_heading and not is_fence and not is_list:
                                underline_char = m_under.group(1)[0]
                                level = 1 if underline_char == "=" else 2
                                heading_text = line.strip()
                                new_lines.append("#" * level + " " + heading_text)
                                applied_fixes.append(f"MD003: converted heading on line {i + 1} from setext to atx")
                                skip_next = True
                                continue
                    new_lines.append(line)
                text = "\n".join(new_lines)
                if had_trailing_newline:
                    text += "\n"

            elif heading_style == "setext":
                lines = text.splitlines()
                new_lines = []
                fence_ranges = self._parse_fence_ranges(lines)
                for i, line in enumerate(lines):
                    if self._is_in_fence(i, fence_ranges):
                        new_lines.append(line)
                        continue
                    m = ATX_HEADING_RE.match(line)
                    if m:
                        hashes = m.group(1)
                        heading_text = m.group(3).strip()
                        level = len(hashes)
                        if level == 1:
                            new_lines.append(heading_text)
                            new_lines.append("=" * len(heading_text))
                            applied_fixes.append(f"MD003: converted heading on line {i + 1} from atx to setext")
                            continue
                        elif level == 2:
                            new_lines.append(heading_text)
                            new_lines.append("-" * len(heading_text))
                            applied_fixes.append(f"MD003: converted heading on line {i + 1} from atx to setext")
                            continue
                    new_lines.append(line)
                text = "\n".join(new_lines)
                if had_trailing_newline:
                    text += "\n"

        # --- Pass 6: MD009 - collapse trailing blank lines ---
        if self.config.is_rule_enabled("MD009"):
            lines = text.splitlines()
            # Count trailing blank lines
            trailing_blank = 0
            for i in range(len(lines) - 1, -1, -1):
                if lines[i].strip() == "":
                    trailing_blank += 1
                else:
                    break
            if trailing_blank > 1:
                # Remove extra trailing blank lines, keep just one
                non_blank_end = len(lines) - trailing_blank
                lines = lines[:non_blank_end]
                # Append one blank line (the trailing newline will add it)
                lines.append("")
                applied_fixes.append(f"MD009: removed {trailing_blank - 1} trailing blank line(s)")
                text = "\n".join(lines)
                if not text.endswith("\n"):
                    text += "\n"
            else:
                # Preserve trailing newline status
                pass

        # Final trailing newline preservation
        if had_trailing_newline:
            if not text.endswith("\n"):
                text += "\n"
        else:
            # If MD009 didn't run, don't add trailing newline
            md009_ran = any(f.startswith("MD009:") for f in applied_fixes)
            if not md009_ran:
                text = text.rstrip("\n")

        return text, applied_fixes

    def fix_file(self, path: str) -> list[str]:
        with open(path, "r", encoding="utf-8-sig") as f:
            text = f.read()
        # Strip BOM
        if text.startswith("\ufeff"):
            text = text[1:]
        fixed_text, applied_fixes = self.fix_text(text)
        if applied_fixes:
            with open(path, "w", encoding="utf-8") as f:
                f.write(fixed_text)
        return applied_fixes

    @staticmethod
    def _parse_fence_ranges(lines: list[str]) -> list[tuple[int, int]]:
        ranges = []
        i = 0
        while i < len(lines):
            m = FENCE_OPEN_RE.match(lines[i])
            if m:
                fence_stripped = lines[i].lstrip()
                fence_char = fence_stripped[0]
                fence_len = 0
                for ch in fence_stripped:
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
                        remainder = close_stripped[close_count:]
                        if close_count >= fence_len and remainder.strip() == "":
                            ranges.append((open_idx, j))
                            i = j + 1
                            closed = True
                            break
                    j += 1
                if not closed:
                    ranges.append((open_idx, len(lines) - 1))
                    break
            else:
                i += 1
        return ranges

    @staticmethod
    def _is_in_fence(line_idx: int, fence_ranges: list[tuple[int, int]]) -> bool:
        for open_idx, close_idx in fence_ranges:
            if open_idx <= line_idx <= close_idx:
                return True
        return False
