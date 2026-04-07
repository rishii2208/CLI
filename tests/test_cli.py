"""Tests for mdlint.cli (main entry point and collect_files)."""
import pytest
import json
import os

try:
    from click.testing import CliRunner
    from mdlint.cli import main, collect_files
except ImportError:
    CliRunner = None
    main = None
    collect_files = None


class TestCollectFiles:

    def test_importable(self):
        assert collect_files is not None, (
            "collect_files should be importable from mdlint.cli"
        )

    def test_single_file(self, tmp_path):
        assert collect_files is not None, "collect_files not importable"
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n", encoding="utf-8")
        result = collect_files([str(md_file)])
        assert len(result) >= 1
        assert any("test.md" in r for r in result)

    def test_directory_collects_md_and_markdown(self, tmp_path):
        assert collect_files is not None, "collect_files not importable"
        (tmp_path / "a.md").write_text("# A\n", encoding="utf-8")
        (tmp_path / "b.markdown").write_text("# B\n", encoding="utf-8")
        (tmp_path / "c.txt").write_text("not markdown\n", encoding="utf-8")
        result = collect_files([str(tmp_path)])
        names = [os.path.basename(r) for r in result]
        assert "a.md" in names
        assert "b.markdown" in names
        assert "c.txt" not in names

    def test_missing_path_no_raise(self, tmp_path, capsys):
        assert collect_files is not None, "collect_files not importable"
        result = collect_files([str(tmp_path / "nonexistent")])
        assert isinstance(result, list)

    def test_missing_path_exact_format(self, tmp_path, capsys):
        """Stderr uses exact format: mdlint: error: path not found: {path}."""
        assert collect_files is not None, "collect_files not importable"
        missing = str(tmp_path / "ghost")
        collect_files([missing])
        captured = capsys.readouterr()
        assert f"mdlint: error: path not found: {missing}" in captured.err

    def test_result_sorted(self, tmp_path):
        assert collect_files is not None, "collect_files not importable"
        (tmp_path / "z.md").write_text("# Z\n", encoding="utf-8")
        (tmp_path / "a.md").write_text("# A\n", encoding="utf-8")
        result = collect_files([str(tmp_path)])
        assert result == sorted(result)

    def test_deduplicated(self, tmp_path):
        assert collect_files is not None, "collect_files not importable"
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n", encoding="utf-8")
        path = str(md_file)
        result = collect_files([path, path])
        # Each resolved path should appear only once
        assert len(result) == len(set(result))

    def test_glob_expansion(self, tmp_path):
        assert collect_files is not None, "collect_files not importable"
        (tmp_path / "one.md").write_text("# One\n", encoding="utf-8")
        (tmp_path / "two.md").write_text("# Two\n", encoding="utf-8")
        pattern = str(tmp_path / "*.md")
        result = collect_files([pattern])
        names = [os.path.basename(r) for r in result]
        assert "one.md" in names
        assert "two.md" in names

    def test_recursive_directory_collects_nested(self, tmp_path):
        assert collect_files is not None, "collect_files not importable"
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "nested.md").write_text("# Nested\n", encoding="utf-8")
        result = collect_files([str(tmp_path)])
        names = [os.path.basename(r) for r in result]
        assert "nested.md" in names


class TestCLIMain:

    def test_importable(self):
        assert main is not None and CliRunner is not None, (
            "main and CliRunner should be importable"
        )

    def test_exit_0_no_errors(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "clean.md"
        md_file.write_text("# Hello\n\nWorld\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, [str(md_file)])
        assert result.exit_code == 0

    def test_exit_1_with_errors(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "bad.md"
        md_file.write_text("## Not h1\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, [str(md_file)])
        assert result.exit_code == 1

    def test_exit_2_config_not_found(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(
            main, ["--config", "/nonexistent/config.yaml", str(md_file)]
        )
        assert result.exit_code == 2

    def test_warnings_only_exit_0(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "warn.md"
        # Line of 100 chars triggers MD007 (warning by default)
        md_file.write_text(
            "# Title\n\n" + "x" * 100 + "\n", encoding="utf-8"
        )
        runner = CliRunner(mix_stderr=False)
        # Disable all error-severity rules to isolate warnings
        args = ["--format", "json"]
        for rid in [
            "MD001", "MD002", "MD003", "MD004", "MD005", "MD006",
            "MD008", "MD015", "MD016",
        ]:
            args.extend(["--disable", rid])
        args.append(str(md_file))
        result = runner.invoke(main, args)
        assert result.exit_code == 0, "Warnings alone should yield exit code 0"

    def test_summary_line_in_text_format(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n\nWorld\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, [str(md_file)])
        assert "violation(s) found:" in result.output
        assert "error(s)" in result.output
        assert "warning(s)" in result.output
        assert "file(s)" in result.output

    def test_json_output_structure(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n\nWorld\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, ["--format", "json", str(md_file)])
        data = json.loads(result.output)
        assert "violations" in data
        assert "summary" in data
        assert isinstance(data["violations"], list)
        assert "total" in data["summary"]
        assert "errors" in data["summary"]
        assert "warnings" in data["summary"]
        assert "files" in data["summary"]

    def test_disable_option(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "bad.md"
        md_file.write_text("## Not h1\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(
            main, ["--format", "json", "--disable", "MD002", str(md_file)]
        )
        data = json.loads(result.output)
        md002_viols = [v for v in data["violations"] if v["rule_id"] == "MD002"]
        assert len(md002_viols) == 0, "MD002 should be disabled"

    def test_enable_option_does_not_crash(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n\nWorld\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, ["--enable", "MD001", str(md_file)])
        assert result.exit_code in (0, 1)

    def test_line_length_option(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "wide.md"
        # 85 chars exceeds 80 but not 100
        md_file.write_text(
            "# Title\n\n" + "a" * 85 + "\n", encoding="utf-8"
        )
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(
            main,
            ["--format", "json", "--line-length", "100", str(md_file)],
        )
        data = json.loads(result.output)
        md007_viols = [v for v in data["violations"] if v["rule_id"] == "MD007"]
        assert len(md007_viols) == 0, "Line should not exceed --line-length 100"

    def test_fix_mode_modifies_file(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "fix_me.md"
        md_file.write_text("# Hello   \n\nWorld  \n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, ["--fix", str(md_file)])
        content = md_file.read_text(encoding="utf-8")
        for line in content.splitlines():
            assert line == line.rstrip(), (
                f"Trailing whitespace should be fixed: {line!r}"
            )

    def test_fix_mode_prints_fixed_lines(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "fix_me.md"
        md_file.write_text("# Hello   \n\nWorld  \n", encoding="utf-8")
        runner = CliRunner()
        result = runner.invoke(main, ["--fix", str(md_file)])
        assert "Fixed" in result.output

    def test_zero_violations_still_prints_summary(self, tmp_path):
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "perfect.md"
        md_file.write_text("# Hello\n\nWorld\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, [str(md_file)])
        assert "0 violation(s) found:" in result.output

    def test_enable_overrides_disable(self, tmp_path):
        """--enable applied after --disable re-enables the rule."""
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "bad.md"
        md_file.write_text("## Not h1\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(
            main,
            ["--format", "json", "--disable", "MD002", "--enable", "MD002", str(md_file)],
        )
        data = json.loads(result.output)
        md002 = [v for v in data["violations"] if v["rule_id"] == "MD002"]
        assert len(md002) > 0, "MD002 should be re-enabled by --enable"

    def test_fix_mode_relints_after_fix(self, tmp_path):
        """After fixing, remaining violations are reported."""
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "fixme.md"
        # "## Not h1  " has MD002 (unfixable) and MD008 (fixable trailing ws)
        md_file.write_text("## Not h1  \n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, ["--fix", "--format", "json", str(md_file)])
        data = json.loads(result.output)
        # MD002 should still be in violations (not auto-fixable)
        md002 = [v for v in data["violations"] if v["rule_id"] == "MD002"]
        assert len(md002) > 0, "Unfixable violations should remain after fix"

    def test_json_key_ordering(self, tmp_path):
        """JSON violations have keys in the expected order."""
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "bad.md"
        md_file.write_text("## Not h1\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, ["--format", "json", str(md_file)])
        data = json.loads(result.output)
        if data["violations"]:
            v = data["violations"][0]
            keys = list(v.keys())
            expected_keys = ["file_path", "line", "column", "rule_id", "severity", "message"]
            assert keys == expected_keys
        summary_keys = list(data["summary"].keys())
        expected_summary = ["total", "errors", "warnings", "files"]
        assert summary_keys == expected_summary

    def test_json_indent(self, tmp_path):
        """JSON output uses indent=2."""
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "clean.md"
        md_file.write_text("# Hello\n\nWorld\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, ["--format", "json", str(md_file)])
        # indent=2 means nested keys are indented with 2 spaces
        assert '  "violations"' in result.output or '  "summary"' in result.output

    def test_config_option_affects_linting(self, tmp_path):
        """--config loads custom values that affect linting behavior."""
        assert main is not None and CliRunner is not None, "Imports failed"
        config_file = tmp_path / "custom.yaml"
        config_file.write_text("line_length: 200\n", encoding="utf-8")
        md_file = tmp_path / "test.md"
        md_file.write_text("# Title\n\n" + "a" * 100 + "\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(
            main, ["--format", "json", "--config", str(config_file), str(md_file)]
        )
        data = json.loads(result.output)
        md007 = [v for v in data["violations"] if v["rule_id"] == "MD007"]
        assert len(md007) == 0, "--config should set line_length to 200"

    def test_fix_json_stdout_valid_json(self, tmp_path):
        """--fix --format json outputs valid JSON to stdout."""
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "fix_me.md"
        md_file.write_text("# Hello   \n\nWorld  \n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, ["--fix", "--format", "json", str(md_file)])
        data = json.loads(result.output)
        assert "violations" in data
        assert "summary" in data

    def test_multiple_files_linted(self, tmp_path):
        """Multiple files are all linted."""
        assert main is not None and CliRunner is not None, "Imports failed"
        f1 = tmp_path / "one.md"
        f2 = tmp_path / "two.md"
        f1.write_text("## Bad one\n", encoding="utf-8")
        f2.write_text("## Bad two\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, ["--format", "json", str(f1), str(f2)])
        data = json.loads(result.output)
        paths = {v["file_path"] for v in data["violations"]}
        assert len(paths) >= 2, "Both files should produce violations"

    def test_exit_2_on_yaml_parse_error(self, tmp_path):
        """Invalid YAML in config file causes exit code 2."""
        assert main is not None and CliRunner is not None, "Imports failed"
        config_file = tmp_path / "bad.yaml"
        config_file.write_text("invalid: [unterminated\n", encoding="utf-8")
        md_file = tmp_path / "test.md"
        md_file.write_text("# Hello\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(
            main, ["--config", str(config_file), str(md_file)]
        )
        assert result.exit_code == 2

    def test_fix_json_fix_descriptions_on_stderr(self, tmp_path):
        """--fix --format json prints fix descriptions to stderr, not stdout."""
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "fix_me.md"
        md_file.write_text("# Hello   \n\nWorld  \n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(
            main, ["--fix", "--format", "json", str(md_file)]
        )
        # stdout must be valid JSON
        data = json.loads(result.output)
        assert "violations" in data
        # stderr should contain fix descriptions
        assert "Fixed" in result.stderr

    def test_text_format_violation_lines(self, tmp_path):
        """Text format prints each violation using Violation.format() style."""
        assert main is not None and CliRunner is not None, "Imports failed"
        md_file = tmp_path / "bad.md"
        md_file.write_text("## Not h1\n", encoding="utf-8")
        runner = CliRunner(mix_stderr=False)
        result = runner.invoke(main, [str(md_file)])
        lines = result.output.strip().splitlines()
        # At least one violation line before the summary line
        # Violation lines contain the file path and rule ID in colon-separated format
        violation_lines = [l for l in lines if "MD" in l and ":" in l and "violation(s)" not in l]
        assert len(violation_lines) > 0, "Text output should have violation lines"
