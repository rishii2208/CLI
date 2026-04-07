# Rubric for: Build a Configurable Command-Line Markdown Linter (`mdlint`)

## Instruction Following

1. [Weight 5] A `pyproject.toml` file exists at the project root and declares `[project.scripts]` with the entry `mdlint = "mdlint.cli:main"`, `[build-system]` with `requires = ["setuptools>=68"]` and `build-backend = "setuptools.build_meta"`, `name = "mdlint"`, `version = "0.1.0"`, `requires-python = ">=3.11"`, and runtime dependencies `click>=8,<9` and `PyYAML>=6,<7`.

2. [Weight 5] `mdlint/__init__.py` contains only the single line `__all__ = []` and performs no side-effect imports or any other executable code.

3. [Weight 5] `mdlint/rules/__init__.py` contains only the single line `__all__ = []` and performs no side-effect imports or any other executable code.

4. [Weight 3] The `Violation` class is defined using the `@dataclass(frozen=True)` decorator from the `dataclasses` module, rather than manually implementing immutability or hashability.

5. [Weight 3] The linter splits input text into lines using Python's `str.splitlines()` method as specified, rather than an alternative splitting approach such as `str.split('\n')`.

## Code Correctness

6. [Weight 5] `Linter.lint_file` reads the file at the given path and internally delegates to `Linter.lint_text` to perform the actual linting logic, rather than reimplementing the linting pipeline separately.

7. [Weight 5] `Fixer.fix_text` applies fixes in the exact deterministic order specified: MD008 (strip trailing whitespace) → MD016 (heading hash spacing) → MD015 (list marker spacing) → MD004 (unordered list markers) → MD003 (heading style conversion) → MD009 (trailing blank lines), with each pass operating on the output of the previous pass.

8. [Weight 3] The fixer skips a consistent-style rule (MD003, MD004) when the document contains no occurrences from which a target style can be inferred, producing no fix entries for that rule.

9. [Weight 3] The closing fence line itself counts as "inside the fence" for rules that skip fenced content (MD007, MD012), and only the line after the closing fence is treated as "outside."

10. [Weight 3] A setext heading underline (`===` or `---`) is not recognized as a heading when the preceding line is a heading, a fence line, or a list item, in addition to the blank-line exclusion.

11. [Weight 3] The `{files}` count in the summary line reflects the number of files that produced at least one violation, not the total number of files inspected.

12. [Weight 3] CLI overrides are applied in the exact specified order: `--line-length` is applied first, then every `--disable`, then every `--enable`, so that `--enable` can re-enable a rule previously disabled by `--disable` in the same invocation.

13. [Weight 3] In text format with `--fix`, applied-fix description lines (`Fixed {file_path}: {description}`) appear after the violation list and before the final summary line.

14. [Weight 3] Fix description line numbers reference the position in the pre-fix text at the moment that particular fix pass runs (i.e., after earlier passes have modified the text but before the current pass modifies it).
