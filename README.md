# A Configurable Command-Line Markdown Linter (`mdlint`)

## Description

 a command-line Markdown linter named `mdlint` that analyzes Markdown files for style consistency and common errors. The tool MUST report violations with the file path, line number, rule identifier, and descriptive message. The rule engine MUST implement a configurable set of checks, each of which can be individually enabled, disabled, and assigned a severity. The tool MUST support a fix mode that automatically corrects deterministic violations, load configuration from YAML, accept CLI overrides, process single files/glob patterns/directories recursively, and exit with a non-zero status code when any error-severity violation is found so it integrates with CI pipelines.

## Tech Stack

You MUST use the following exact technologies. Do not substitute any item.

- Language: Python 3.11
- CLI framework: `click` (version >=8.0,<8.2)
- YAML parsing: `PyYAML` (version >=6.0,<7.0)
- Testing framework: `pytest` (version >=8.0,<9.0)
- Standard library modules: `re`, `pathlib`, `glob`, `os`, `sys`, `dataclasses`, `enum`, `typing`
- Packaging: a `pyproject.toml` file configured with a console script entry point named `mdlint` that invokes `mdlint.cli:main`

## Current State

Empty repository with test files only. The repository contains pre-written `pytest` test suites that validate all public interfaces described in the Expected Interface section below. Tests import directly from `mdlint.violation`, `mdlint.config`, `mdlint.linter`, `mdlint.fixer`, `mdlint.cli`, and `mdlint.rules.builtin`. The implementation MUST pass all existing tests without modification to any test file.

## Required Implementation

### 1. Project Layout

You MUST create the following files and directories exactly:

```
mdlint/
├── __init__.py
├── cli.py
├── config.py
├── linter.py
├── violation.py
├── fixer.py
├── rules/
│   ├── __init__.py
│   └── builtin.py
pyproject.toml
```

`mdlint/__init__.py` MUST contain only the single line `__all__ = []`. It MUST NOT execute any import that has side effects.

`mdlint/rules/__init__.py` MUST contain only the single line `__all__ = []`. It MUST NOT execute any import that has side effects.

### 2. Violation Data Model

You MUST implement a `Violation` dataclass in `mdlint/violation.py` with these exact fields:

- `file_path: str`
- `line: int` (1-indexed)
- `column: int` (1-indexed; use `1` when no specific column applies)
- `rule_id: str` (e.g. `"MD001"`)
- `severity: str` (the string literal `"error"` or the string literal `"warning"`)
- `message: str`

You MUST implement a method `Violation.format() -> str` that returns a single-line string in the exact format:

```
{file_path}:{line}:{column}: {severity} {rule_id} {message}
```

### 3. Rule Identifiers and Semantics

You MUST implement the following rules with these exact identifiers, default severities, and semantics. Every rule MUST be individually toggleable via configuration.

| ID    | Name                    | Default Severity | Description                                                                                                                                                                                                                                                                                                                                                                   |
| ----- | ----------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MD001 | heading-increment       | error            | Heading levels MUST increment by exactly one when increasing (h1 → h2 is valid; h1 → h3 is a violation). Decreasing heading levels by any amount is permitted.                                                                                                                                                                                                                |
| MD002 | first-heading-h1        | error            | The first heading that appears in the document MUST be level 1.                                                                                                                                                                                                                                                                                                               |
| MD003 | heading-style           | error            | All headings in a document MUST use one consistent style. The enforced style is determined by the configuration value `heading_style`, which MUST be one of `"atx"`, `"setext"`, or `"consistent"`. When set to `"consistent"`, the style of the first heading encountered sets the required style for the rest of the document.                                              |
| MD004 | ul-style                | error            | All unordered list items in a document MUST use one consistent marker. The enforced marker is determined by the configuration value `ul_style`, which MUST be one of `"dash"`, `"asterisk"`, `"plus"`, or `"consistent"`. When set to `"consistent"`, the marker of the first unordered list item encountered sets the required marker for the rest of the document.          |
| MD005 | ol-style                | error            | All ordered list items in a document MUST use one consistent numbering style. The enforced style is determined by `ol_style`, which MUST be one of `"ordered"` (items numbered sequentially starting from 1 within a contiguous list block), `"one"` (every item numbered `1.`), or `"consistent"` (the style of the first ordered list encountered sets the required style). |
| MD006 | code-fence-style        | error            | All fenced code blocks in a document MUST use one consistent fence character. The enforced style is determined by `code_fence_style`, which MUST be one of `"backtick"`, `"tilde"`, or `"consistent"`. When set to `"consistent"`, the fence character of the first fenced code block encountered sets the required character.                                                |
| MD007 | line-length             | warning          | Lines MUST NOT exceed a maximum length. The maximum is determined by `line_length` (default `80`). Lines inside fenced code blocks MUST be exempt. A line MUST be exempt when it contains a URL (matched by the bare URL regex or a Markdown link target) and removing all such URLs from the line would bring its length at or below the maximum.                            |
| MD008 | no-trailing-whitespace  | error            | No line may end with whitespace characters (spaces or tabs) before its newline.                                                                                                                                                                                                                                                                                               |
| MD009 | no-trailing-blank-lines | warning          | The document MUST NOT end with more than one trailing blank line. A single trailing newline at end-of-file is permitted.                                                                                                                                                                                                                                                      |
| MD010 | blanks-around-headings  | warning          | Every heading MUST be surrounded by blank lines above and below, except when the heading is at the very start of the document (no blank line above required) or the very end of the document (no blank line below required).                                                                                                                                                  |
| MD011 | blanks-around-fences    | warning          | Every fenced code block MUST be preceded and followed by a blank line, except when the fence is at the very start or very end of the document.                                                                                                                                                                                                                                |
| MD012 | no-bare-urls            | warning          | URLs in the text MUST be wrapped in proper Markdown link syntax `[text](url)` or angle-bracket autolink syntax `<url>`. A bare URL such as `https://example.com` appearing directly in prose MUST be flagged. URLs inside code spans, fenced code blocks, link definitions, and existing link/autolink syntax MUST be exempt.                                                 |
| MD013 | no-duplicate-headings   | warning          | Two headings at the same level in the same document MUST NOT have identical text content (case-sensitive, after stripping leading/trailing whitespace).                                                                                                                                                                                                                       |
| MD014 | unused-link-refs        | warning          | Link reference definitions of the form `[label]: url` that are defined but never referenced anywhere in the document body MUST be flagged. The violation MUST be reported on the line of the definition.                                                                                                                                                                      |
| MD015 | list-marker-space       | error            | Every list marker (`-`, `*`, `+`, or `N.`) MUST be followed by exactly one space before the item content.                                                                                                                                                                                                                                                                     |
| MD016 | heading-hash-space      | error            | Every ATX heading hash sequence (`#`, `##`, ...) MUST be followed by exactly one space before the heading text.                                                                                                                                                                                                                                                               |

Rule IDs MUST be uppercase strings exactly as listed above. The `rule_id` field on every `Violation` MUST use these identifiers.

#### 3.1 Exact Violation Messages

To guarantee deterministic output, every violation MUST use the exact `message` string template listed below. Placeholders in curly braces are substituted by the rule implementation. No other text may appear in the `message` field.

| ID    | Message Template                                                    |
| ----- | ------------------------------------------------------------------- |
| MD001 | `Heading level jumps from h{prev} to h{curr}; expected h{expected}` |
| MD002 | `First heading must be level 1, found level {level}`                |
| MD003 | `Heading style must be {expected}, found {actual}`                  |
| MD004 | `Unordered list marker must be '{expected}', found '{actual}'`      |
| MD005 | `Ordered list numbering must be {expected}, found '{actual}'`       |
| MD006 | `Code fence style must be {expected}, found '{actual}'`             |
| MD007 | `Line length {length} exceeds maximum {limit}`                      |
| MD008 | `Trailing whitespace`                                               |
| MD009 | `Document has {count} trailing blank lines; expected at most 1`     |
| MD010 | `Heading must be surrounded by blank lines`                         |
| MD011 | `Fenced code block must be surrounded by blank lines`               |
| MD012 | `Bare URL '{url}' must be wrapped in a Markdown link or autolink`   |
| MD013 | `Duplicate heading '{text}' at level {level}`                       |
| MD014 | `Unused link reference definition '{label}'`                        |
| MD015 | `List marker must be followed by exactly one space`                 |
| MD016 | `Heading hash sequence must be followed by exactly one space`       |

For MD003, `expected` and `actual` MUST be one of `"atx"` or `"setext"`. For MD005, `expected` and `actual` MUST be one of `"ordered"` or `"one"`. For MD006, `expected` and `actual` MUST be one of `"backtick"` or `"tilde"`. For MD004, `expected` and `actual` MUST be one of the literal marker characters `-`, `*`, or `+`.

#### 3.2 Column Semantics

Unless otherwise noted, the `column` field MUST be `1`. Rule-specific column rules:

- **MD007**: `column` MUST be `{limit} + 1` (the first column that exceeds the limit).
- **MD008**: `column` MUST be the 1-indexed position of the first trailing whitespace character.
- **MD015**: `column` MUST be the 1-indexed position of the character immediately following the list marker.
- **MD016**: `column` MUST be the 1-indexed position of the character immediately following the hash sequence.
- **MD012**: `column` MUST be the 1-indexed position of the first character of the bare URL.

#### 3.3 Bare URL Pattern (MD012)

A "bare URL" MUST be detected with the regular expression:

```
\bhttps?://[^\s<>()\[\]`]+
```

A URL match MUST be exempt when any of the following is true:

1. The match is inside a backtick-delimited code span on the same line.
2. The match is inside a fenced code block.
3. The match is immediately preceded by `<` and immediately followed by `>` (autolink).
4. The match lies inside the parentheses of a Markdown inline link of the form `[text](url)`, detected by the regular expression `\[[^\]]*\]\([^)]*\)`.
5. The line is a link reference definition matching `^\s*\[[^\]]+\]:\s*\S+`.

#### 3.4 Heading Detection

An **ATX heading** is a line matching the regular expression `^(#{1,6})(\s*)(.*?)\s*#*\s*$` where the first capture group yields the heading level.

A **setext heading** is a non-empty, non-blank text line immediately followed by a line matching `^(=+|-+)\s*$`. `=` underlines indicate level 1; `-` underlines indicate level 2. A setext underline MUST NOT be recognized when the preceding line is blank, a heading, a fence, or a list item.

#### 3.5 Fence Detection

A **fence open** is a line whose leading whitespace is followed by three or more backticks or three or more tildes. A **fence close** is the next subsequent line whose leading whitespace is followed by the same fence character repeated the same-or-greater number of times and nothing else (trailing whitespace permitted). The closing fence line itself counts as "inside the fence" for rules that skip fenced content; the line after the close is "outside".

#### 3.6 List Marker Detection

An **unordered list item** is a line matching `^(\s*)([-*+])(\s+)(.*)$`.

An **ordered list item** is a line matching `^(\s*)(\d+)([.)])(\s+)(.*)$`.

Two consecutive ordered list items are in the same "contiguous list block" when they share the same leading-whitespace width and are separated by zero blank lines, or by exactly one blank line with no intervening non-list content.

### 4. Configuration

You MUST implement configuration loading in `mdlint/config.py`.

#### 4.1 Config Data Model

Implement a `Config` dataclass with the following fields and defaults:

- `rules: dict[str, RuleConfig] | None` — keyed by rule ID (e.g. `"MD001"`), value is a `RuleConfig` dataclass with fields `enabled: bool = True` and `severity: str` (defaulting to the rule's default severity listed in Section 3). Defaults to `None`; `__post_init__` populates it with all sixteen rule IDs when `None`.
- `heading_style: str = "consistent"`
- `ul_style: str = "consistent"`
- `ol_style: str = "consistent"`
- `code_fence_style: str = "consistent"`
- `line_length: int = 80`

#### 4.2 Config File Format

The YAML schema MUST be:

```yaml
line_length: 100
heading_style: atx
ul_style: dash
ol_style: ordered
code_fence_style: backtick
rules:
  MD007:
    enabled: true
    severity: warning
  MD012:
    enabled: false
```

Any rule not listed under `rules:` MUST retain its default enabled state and default severity. Any top-level key not listed above MUST be ignored.

#### 4.3 Config Resolution Order

Implement `Config.load(explicit_path: str | None = None) -> Config` with this exact precedence (highest wins):

1. If `explicit_path` is not `None`, load that file. If it does not exist, raise `FileNotFoundError`.
2. Otherwise, if a file named `.mdlint.yaml` exists in the current working directory, load it.
3. Otherwise, if a file named `.mdlint.yaml` exists in `~/.config/mdlint/`, load it.
4. Otherwise, return the default `Config()`.

CLI overrides (see Section 6) MUST be applied on top of the loaded `Config` by mutating the returned object.

### 5. Linter Engine

You MUST implement the linter engine in `mdlint/linter.py` as a class `Linter`.

- `Linter(config: Config)` — constructor storing the configuration.
- `Linter.lint_file(path: str) -> list[Violation]` — reads the file at `path`, runs every enabled rule against its contents, and returns all violations found in ascending order of `(line, column, rule_id)`.
- `Linter.lint_text(text: str, file_path: str) -> list[Violation]` — same behavior as `lint_file` but takes the source text directly. `lint_file` MUST internally delegate to `lint_text`.

The linter MUST parse the document line-by-line, tracking whether the current line is inside a fenced code block per Section 3.5. Rules that operate on prose (MD007 line-length, MD012 no-bare-urls) MUST skip lines inside fenced code blocks. Rules that operate on structure (MD001, MD002, MD003, MD010, MD011) MUST still recognize the fences themselves.

The linter MUST split the input text into lines using `str.splitlines()` and MUST treat both `\n` and `\r\n` line endings as identical for rule purposes. A UTF-8 BOM at the start of the file MUST be stripped before line splitting. An empty document produces zero violations.

The ordering key for sorting violations is `(line, column, rule_id)` compared lexicographically; `rule_id` is compared as a Python string (so `"MD002"` sorts before `"MD010"`).

### 6. Command-Line Interface

You MUST implement the CLI in `mdlint/cli.py` using `click`. The entry point MUST be a function named `main`.

#### 6.1 Invocation

```
mdlint [OPTIONS] PATH [PATH ...]
```

Each `PATH` argument MUST be interpreted as follows:

1. If the path contains any of the glob metacharacters `*`, `?`, or `[`, expand it via `glob.glob(..., recursive=True)`.
2. Otherwise, if the path is an existing directory, recursively collect every file under it whose name ends with `.md` or `.markdown`.
3. Otherwise, if the path is an existing file, use it directly.
4. Otherwise, print an error to stderr and treat it as producing no files.

#### 6.2 Options

You MUST implement these exact options:

- `--config PATH` — explicit path to a YAML configuration file.
- `--fix` — a boolean flag. When present, the tool MUST run in fix mode (see Section 7).
- `--disable RULE_ID` — multiple allowed; each sets `rules[RULE_ID].enabled = False` on the loaded `Config`. Unknown rule IDs MUST be silently ignored.
- `--enable RULE_ID` — multiple allowed; each sets `rules[RULE_ID].enabled = True` on the loaded `Config`. Unknown rule IDs MUST be silently ignored.
- `--line-length INTEGER` — sets `config.line_length` to the given integer.
- `--format FORMAT` — output format; MUST be one of `"text"` (default) or `"json"`.

#### 6.3 Output

When `--format=text`, the tool MUST print one violation per line using `Violation.format()`, in the order files are returned by `collect_files`, and within each file in `(line, column, rule_id)` order. After processing all files, it MUST print a final summary line to stdout in the exact format:

```
{total} violation(s) found: {errors} error(s), {warnings} warning(s) in {files} file(s)
```

Where `{files}` is the count of files that produced at least one violation (not the count of files inspected). When `--fix` is passed, the counts in the summary MUST reflect violations remaining **after** fixes are applied. When there are zero violations, the tool MUST still print the summary line with zero counts.

When `--format=json`, the tool MUST print a single JSON document to stdout with this exact shape, using `json.dumps(..., indent=2, sort_keys=False)` and a trailing newline:

```json
{
  "violations": [
    {
      "file_path": "...",
      "line": 1,
      "column": 1,
      "rule_id": "MD001",
      "severity": "error",
      "message": "..."
    }
  ],
  "summary": { "total": 0, "errors": 0, "warnings": 0, "files": 0 }
}
```

Each object in `violations` MUST list its keys in the exact order `file_path`, `line`, `column`, `rule_id`, `severity`, `message`. The `summary` object MUST list its keys in the exact order `total`, `errors`, `warnings`, `files`. When `--fix` is passed together with `--format=json`, the applied-fix descriptions MUST additionally be printed to stderr (one `Fixed {file_path}: {fix_description}` line per fix) so the stdout JSON document remains a single valid JSON value.

#### 6.4 Exit Codes

- Exit code `0` when no error-severity violations are found.
- Exit code `1` when at least one violation with severity `"error"` is found.
- Exit code `2` when the tool fails to run (e.g., configuration file not found, invalid YAML).

Warnings alone MUST NOT cause a non-zero exit.

### 7. Fix Mode

You MUST implement fix mode in `mdlint/fixer.py` as a class `Fixer`.

- `Fixer(config: Config)` — constructor.
- `Fixer.fix_text(text: str) -> tuple[str, list[str]]` — returns a tuple of `(fixed_text, applied_fixes)` where `applied_fixes` is a list of human-readable strings describing each applied fix, one entry per fix occurrence.
- `Fixer.fix_file(path: str) -> list[str]` — reads the file, applies fixes, writes the file back to disk, and returns the list of applied fix descriptions.

The fixer MUST deterministically correct the following rules and only these rules:

- **MD008 no-trailing-whitespace** — strip trailing spaces and tabs from every line.
- **MD009 no-trailing-blank-lines** — collapse multiple trailing blank lines so the document ends with exactly one trailing newline.
- **MD004 ul-style** — when `ul_style` resolves to `"dash"`, `"asterisk"`, or `"plus"` (including via `"consistent"` resolution from the first marker encountered), rewrite every unordered list marker to the enforced character.
- **MD003 heading-style** — when `heading_style` resolves to `"atx"`, convert any setext headings (`===` / `---` underlines) into ATX headings (`# ` and `## ` respectively). When it resolves to `"setext"`, convert any ATX level-1 headings into `===`-underlined setext and any ATX level-2 headings into `---`-underlined setext. ATX headings of level 3+ MUST remain unchanged in both cases.
- **MD015 list-marker-space** — collapse or expand whitespace after any list marker so exactly one space separates the marker from the content.
- **MD016 heading-hash-space** — collapse or expand whitespace after any ATX heading hash sequence so exactly one space separates the hashes from the heading text.

Rules not listed above MUST NOT be auto-fixed. When `--fix` is passed, the tool MUST apply all applicable fixes, then re-lint the fixed content and report any remaining violations using the same output and exit-code rules as non-fix mode. The tool MUST also print, after the violation list and before the summary, one line per applied fix in the exact format:

```
Fixed {file_path}: {fix_description}
```

#### 7.1 Fix Application Order

`Fixer.fix_text` MUST apply fixes in this exact deterministic order, each pass operating on the output of the previous pass:

1. MD008 (strip trailing whitespace from every line)
2. MD016 (normalize ATX heading hash spacing)
3. MD015 (normalize list marker spacing)
4. MD004 (rewrite unordered list markers)
5. MD003 (convert between ATX and setext heading styles)
6. MD009 (collapse trailing blank lines)

A rule MUST be skipped when its configuration entry is `enabled=False`. A rule MUST also be skipped when its resolved style is `"consistent"` but the document contains no occurrences from which a target style could be inferred.

#### 7.2 Exact Fix Descriptions

Every entry in the returned `applied_fixes` list MUST use one of these exact templates (one list entry per fix occurrence, not per file):

| Rule  | Fix Description Template                                                  |
| ----- | ------------------------------------------------------------------------- |
| MD008 | `MD008: stripped trailing whitespace on line {line}`                      |
| MD009 | `MD009: removed {count} trailing blank line(s)`                           |
| MD004 | `MD004: rewrote list marker on line {line} to '{marker}'`                 |
| MD003 | `MD003: converted heading on line {line} from {from_style} to {to_style}` |
| MD015 | `MD015: normalized list marker spacing on line {line}`                    |
| MD016 | `MD016: normalized heading hash spacing on line {line}`                   |

Line numbers in fix descriptions refer to line numbers in the **pre-fix** text at the moment that fix runs (i.e., after earlier passes but before the current pass modifies the text).

#### 7.3 Preserving Trailing Newline

`Fixer.fix_text` MUST preserve the presence or absence of a single trailing newline in the input, subject to MD009 collapsing. Specifically: if the input had any trailing newline, the output MUST end with exactly one `\n`; if the input had no trailing newline and MD009 did not run, the output MUST NOT have a trailing newline.

## Expected Interface

### File: `mdlint/violation.py`

- **Path:** `mdlint/violation.py`
- **Name:** `Violation`
- **Type:** class (dataclass)
- **Bases / Overrides:** bases: none; `@dataclass(frozen=True)` auto-generates `__init__`, `__repr__`, `__eq__`, `__hash__` and disables `__setattr__`, `__delattr__` (instances are immutable and hashable)
- **Annotations / Decorators:** `@dataclass(frozen=True)`
- **Input:** `file_path: str, line: int, column: int, rule_id: str, severity: str, message: str`
- **Output:** N/A
- **Description:** Frozen dataclass representing one lint violation. Fields are exactly `file_path`, `line`, `column`, `rule_id`, `severity`, `message`, declared in that order. `severity` MUST be either the string `"error"` or the string `"warning"`. `line` and `column` are 1-indexed integers. Because the dataclass is frozen, instances are hashable and immutable.

- **Path:** `mdlint/violation.py`
- **Name:** `Violation.format`
- **Type:** method
- **Input:** `self`
- **Output:** `str`
- **Description:** Returns a single-line string in the exact format `"{file_path}:{line}:{column}: {severity} {rule_id} {message}"` with no trailing newline. Implemented as a regular instance method (not overriding `__format__`).

### File: `mdlint/config.py`

- **Path:** `mdlint/config.py`
- **Name:** `RuleConfig`
- **Type:** class (dataclass)
- **Bases / Overrides:** bases: none; `@dataclass` auto-generates `__init__`, `__repr__`, `__eq__`
- **Annotations / Decorators:** `@dataclass`
- **Input:** `enabled: bool = True, severity: str = "error"`
- **Output:** N/A
- **Description:** Per-rule configuration record with fields `enabled` and `severity` in that order. `severity` MUST be either `"error"` or `"warning"`. The default `severity="error"` is a placeholder that `Config.__post_init__` overrides with the per-rule default from Section 3 when constructing the default `rules` dict.

- **Path:** `mdlint/config.py`
- **Name:** `Config`
- **Type:** class (dataclass)
- **Bases / Overrides:** bases: none; overrides: `__post_init__` (populates the `rules` dict with all sixteen rule IDs and their default severities when `rules` is `None`)
- **Annotations / Decorators:** `@dataclass`
- **Input:** `rules: dict[str, RuleConfig] | None = None, heading_style: str = "consistent", ul_style: str = "consistent", ol_style: str = "consistent", code_fence_style: str = "consistent", line_length: int = 80`
- **Output:** N/A
- **Description:** Full linter configuration. `rules` is keyed by rule ID (e.g. `"MD001"`). When `rules` is `None`, `__post_init__` MUST populate it with a `RuleConfig` entry for every rule listed in Section 3, each with its default severity and `enabled=True`. All sixteen rule IDs from MD001 through MD016 MUST be present in the dict after initialization.

- **Path:** `mdlint/config.py`
- **Name:** `Config.load`
- **Type:** classmethod
- **Annotations / Decorators:** `@classmethod`
- **Input:** `cls, explicit_path: str | None = None`
- **Output:** `Config`
- **Description:** Returns a `Config` instance using the resolution order defined in Section 4.3. Raises `FileNotFoundError` when `explicit_path` is given and does not exist. Raises `yaml.YAMLError` (or a subclass) when the YAML file cannot be parsed. Unknown top-level keys in the YAML document MUST be silently ignored. Unknown rule IDs under `rules:` MUST be silently ignored.

- **Path:** `mdlint/config.py`
- **Name:** `Config.is_rule_enabled`
- **Type:** method
- **Input:** `self, rule_id: str`
- **Output:** `bool`
- **Description:** Returns `True` when the rule is enabled in the configuration, `False` otherwise. Returns `False` for unknown rule IDs.

- **Path:** `mdlint/config.py`
- **Name:** `Config.severity_of`
- **Type:** method
- **Input:** `self, rule_id: str`
- **Output:** `str`
- **Description:** Returns the configured severity string (`"error"` or `"warning"`) for the given rule ID. Raises `KeyError` for unknown rule IDs.

### File: `mdlint/linter.py`

- **Path:** `mdlint/linter.py`
- **Name:** `Linter`
- **Type:** class
- **Bases / Overrides:** bases: none
- **Annotations / Decorators:** none
- **Input:** `config: Config`
- **Output:** N/A
- **Description:** Lint engine that runs all enabled rules from the configuration against Markdown content. Stores the `Config` as `self.config` for rule functions to read.

- **Path:** `mdlint/linter.py`
- **Name:** `Linter.lint_text`
- **Type:** method
- **Input:** `self, text: str, file_path: str`
- **Output:** `list[Violation]`
- **Description:** Runs every enabled rule (in rule-ID order) against `text` and returns the resulting violations, sorted ascending by `(line, column, rule_id)`. `file_path` is attached to each `Violation` as-is. Rules that operate on prose (MD007, MD012) MUST skip lines inside fenced code blocks. The severity on each returned `Violation` MUST be taken from `self.config.severity_of(rule_id)` at the time the violation is constructed (not the rule's default severity).

- **Path:** `mdlint/linter.py`
- **Name:** `Linter.lint_file`
- **Type:** method
- **Input:** `self, path: str`
- **Output:** `list[Violation]`
- **Description:** Reads the file at `path` with UTF-8 encoding (stripping a leading BOM if present) and returns all violations found, sorted ascending by `(line, column, rule_id)`. Raises `OSError` (or a subclass such as `FileNotFoundError`) when the file cannot be read.

### File: `mdlint/fixer.py`

- **Path:** `mdlint/fixer.py`
- **Name:** `Fixer`
- **Type:** class
- **Bases / Overrides:** bases: none
- **Annotations / Decorators:** none
- **Input:** `config: Config`
- **Output:** N/A
- **Description:** Applies deterministic fixes for the rule set listed in Section 7 using the configuration to decide resolved styles. Stores the `Config` as `self.config`.

- **Path:** `mdlint/fixer.py`
- **Name:** `Fixer.fix_text`
- **Type:** method
- **Input:** `self, text: str`
- **Output:** `tuple[str, list[str]]`
- **Description:** Returns `(fixed_text, applied_fixes)`. `fixed_text` is the Markdown with all auto-fixable violations corrected, applied in the order specified in Section 7.1. `applied_fixes` is a list of one human-readable description per fix occurrence, using the templates in Section 7.2. The list is empty when no fixes were applied. Trailing-newline behavior MUST follow Section 7.3.

- **Path:** `mdlint/fixer.py`
- **Name:** `Fixer.fix_file`
- **Type:** method
- **Input:** `self, path: str`
- **Output:** `list[str]`
- **Description:** Reads the file with UTF-8 encoding (stripping a leading BOM if present), calls `fix_text`, writes the fixed content back to the same path with UTF-8 encoding (no BOM), and returns the list of applied fix descriptions. When `applied_fixes` is empty, the file on disk MUST NOT be rewritten.

### File: `mdlint/cli.py`

- **Path:** `mdlint/cli.py`
- **Name:** `main`
- **Type:** function (decorated with `click.command`)
- **Bases:** N/A (module-level function)
- **Annotations / Decorators:** `@click.command()` with `@click.argument` and `@click.option` decorators for each CLI argument and option defined in Section 6.2
- **Input:** CLI arguments and options bound to Python parameters: `paths: tuple[str, ...]`, `config_path: str | None`, `fix: bool`, `disable: tuple[str, ...]`, `enable: tuple[str, ...]`, `line_length: int | None`, `output_format: str`
- **Output:** `None` (terminates the process via `sys.exit`)
- **Description:** Entry point for the `mdlint` console script. Loads configuration per Section 4.3, applies CLI overrides (`--disable`, `--enable`, `--line-length`) by mutating the returned `Config` object, expands `paths` per Section 6.1 using `collect_files`, runs the `Linter` (and `Fixer` when `--fix` is set) on every collected file, prints output per Section 6.3, and exits per Section 6.4. Exit code `0` when no error-severity violations remain, `1` when at least one error-severity violation remains, `2` on configuration/IO failure (for example `FileNotFoundError` or `yaml.YAMLError` during config load). CLI overrides MUST be applied in this order: `--line-length` first, then every `--disable`, then every `--enable`.

- **Path:** `mdlint/cli.py`
- **Name:** `collect_files`
- **Type:** function
- **Bases:** N/A (module-level function)
- **Annotations / Decorators:** none
- **Input:** `paths: list[str]`
- **Output:** `list[str]`
- **Description:** Expands each entry in `paths` per Section 6.1: glob expansion for entries containing `*`, `?`, or `[`; recursive directory walk collecting files ending in `.md` or `.markdown` for directory entries; direct file use for regular files. Returns a deduplicated, sorted list of relative file paths (or absolute paths when the caller passed absolute paths). Sorting MUST use Python's default string comparison on the path strings. Deduplication MUST preserve only the first occurrence of each resolved path. Missing paths (paths that are neither an existing file, nor an existing directory, nor a non-empty glob match) MUST cause an error message on stderr in the exact format `mdlint: error: path not found: {path}` but MUST NOT raise.

### File: `mdlint/rules/builtin.py`

- **Path:** `mdlint/rules/builtin.py`
- **Name:** `RULES`
- **Type:** module-level constant (dict)
- **Bases:** N/A
- **Annotations / Decorators:** none
- **Input:** N/A
- **Output:** `dict[str, Callable[[list[str], Config, str], list[Violation]]]`
- **Description:** A module-level dictionary keyed by rule ID (e.g. `"MD001"`) whose values are the corresponding rule-check functions. Each function receives the list of source lines (already split, no trailing newlines), the active `Config`, and the `file_path` string, and returns a list of `Violation` instances. The dictionary MUST contain exactly the sixteen keys `"MD001"` through `"MD016"` in insertion order. Tests import this dict directly to invoke a single rule in isolation.

- **Path:** `mdlint/rules/builtin.py`
- **Name:** `check_md001`, `check_md002`, `check_md003`, `check_md004`, `check_md005`, `check_md006`, `check_md007`, `check_md008`, `check_md009`, `check_md010`, `check_md011`, `check_md012`, `check_md013`, `check_md014`, `check_md015`, `check_md016`
- **Type:** function (one per rule, sixteen total)
- **Bases:** N/A (module-level functions)
- **Annotations / Decorators:** none
- **Input:** `lines: list[str], config: Config, file_path: str`
- **Output:** `list[Violation]`
- **Description:** Each `check_mdNNN` function implements exactly one rule from Section 3 using the message templates in Section 3.1, the column semantics in Section 3.2, and (where applicable) the patterns defined in Sections 3.3–3.6. Each function MUST populate `severity` on every returned `Violation` from `config.severity_of("MDNNN")`. Each function MUST return an empty list when `config.is_rule_enabled("MDNNN")` is `False`. The sixteen functions MUST be registered in `RULES` under their matching rule ID.

### File: `mdlint/__init__.py`

- **Path:** `mdlint/__init__.py`
- **Name:** package marker
- **Type:** module (package `__init__`)
- **Bases:** N/A
- **Annotations / Decorators:** none
- **Input:** N/A
- **Output:** N/A
- **Description:** Marks `mdlint/` as a Python package. The file MUST contain only `__all__ = []`. It MUST NOT perform side-effectful imports so that test suites can import submodules in any order.

### File: `mdlint/rules/__init__.py`

- **Path:** `mdlint/rules/__init__.py`
- **Name:** package marker
- **Type:** module (package `__init__`)
- **Bases:** N/A
- **Annotations / Decorators:** none
- **Input:** N/A
- **Output:** N/A
- **Description:** Marks `mdlint/rules/` as a Python package. The file MUST contain only `__all__ = []`. It MUST NOT perform side-effectful imports.

### File: `pyproject.toml`

- **Path:** `pyproject.toml`
- **Name:** console script entry point
- **Type:** configuration file
- **Input:** N/A
- **Output:** N/A
- **Description:** Declares the package `mdlint`, its runtime dependencies (`click>=8,<9`, `PyYAML>=6,<7`), a `requires-python = ">=3.11"` marker, and a `[project.scripts]` entry `mdlint = "mdlint.cli:main"` so the `mdlint` command is installed on `pip install .`. The `[build-system]` table MUST declare `requires = ["setuptools>=68"]` and `build-backend = "setuptools.build_meta"`. The `[project]` table MUST set `name = "mdlint"` and `version = "0.1.0"`.

## Deliverables / Acceptance Criteria

1. Running `mdlint path/to/file.md` prints violations in the text format defined in Section 6.3 and exits `0` or `1` per Section 6.4.
2. Running `mdlint --format=json path/to/file.md` prints a single valid JSON document matching the exact shape in Section 6.3.
3. Running `mdlint --fix path/to/file.md` rewrites the file on disk with all auto-fixable rules applied, prints `Fixed {path}: {description}` for every applied fix, then prints any remaining violations and the summary line.
4. Running `mdlint docs/` recursively collects every `.md` and `.markdown` file under `docs/` and lints all of them.
5. Running `mdlint "docs/**/*.md"` expands the glob recursively and lints every match.
6. Running `mdlint --disable MD007 file.md` disables the line-length rule for that invocation regardless of the YAML config.
7. A `.mdlint.yaml` file in the working directory is loaded automatically when `--config` is not provided.
8. The exit code is `1` whenever any violation with severity `"error"` is reported, `0` otherwise, and `2` on configuration failure.
