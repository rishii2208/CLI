import glob
import json
import os
import sys
from collections import OrderedDict
from pathlib import Path

import click
import yaml

from mdlint.config import Config
from mdlint.fixer import Fixer
from mdlint.linter import Linter
from mdlint.violation import Violation


def collect_files(paths: list[str]) -> list[str]:
    """Expand paths per Section 6.1 and return deduplicated, sorted list."""
    collected: list[str] = []
    seen: set[str] = set()

    for p in paths:
        # Check for glob metacharacters
        if any(c in p for c in ("*", "?", "[")):
            matches = glob.glob(p, recursive=True)
            if not matches:
                print(f"mdlint: error: path not found: {p}", file=sys.stderr)
            for match in sorted(matches):
                if os.path.isfile(match):
                    norm = os.path.normpath(match)
                    if norm not in seen:
                        seen.add(norm)
                        collected.append(match)
        elif os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs.sort()
                for fname in sorted(files):
                    if fname.endswith(".md") or fname.endswith(".markdown"):
                        fpath = os.path.join(root, fname)
                        norm = os.path.normpath(fpath)
                        if norm not in seen:
                            seen.add(norm)
                            collected.append(fpath)
        elif os.path.isfile(p):
            norm = os.path.normpath(p)
            if norm not in seen:
                seen.add(norm)
                collected.append(p)
        else:
            print(f"mdlint: error: path not found: {p}", file=sys.stderr)

    # Sort using default string comparison
    collected.sort()
    return collected


@click.command()
@click.argument("paths", nargs=-1, required=True)
@click.option("--config", "config_path", default=None, type=click.Path(), help="Path to YAML configuration file.")
@click.option("--fix", is_flag=True, default=False, help="Run in fix mode.")
@click.option("--disable", multiple=True, help="Disable a rule by ID.")
@click.option("--enable", multiple=True, help="Enable a rule by ID.")
@click.option("--line-length", type=int, default=None, help="Set maximum line length.")
@click.option("--format", "output_format", type=click.Choice(["text", "json"]), default="text", help="Output format.")
def main(paths, config_path, fix, disable, enable, line_length, output_format):
    """Markdown linter that checks files for style consistency and common errors."""
    # Load configuration
    try:
        cfg = Config.load(explicit_path=config_path)
    except (FileNotFoundError, yaml.YAMLError) as e:
        print(f"mdlint: error: {e}", file=sys.stderr)
        sys.exit(2)

    # Apply CLI overrides in order: --line-length first, then --disable, then --enable
    if line_length is not None:
        cfg.line_length = line_length

    for rule_id in disable:
        if rule_id in cfg.rules:
            cfg.rules[rule_id].enabled = False

    for rule_id in enable:
        if rule_id in cfg.rules:
            cfg.rules[rule_id].enabled = True

    # Collect files
    file_list = collect_files(list(paths))

    linter = Linter(cfg)
    fixer = Fixer(cfg)

    all_violations: list[tuple[str, list[Violation]]] = []
    all_fix_descriptions: list[tuple[str, list[str]]] = []

    for fpath in file_list:
        if fix:
            fix_descs = fixer.fix_file(fpath)
            if fix_descs:
                all_fix_descriptions.append((fpath, fix_descs))
            # Re-lint after fix
            violations = linter.lint_file(fpath)
        else:
            violations = linter.lint_file(fpath)
        if violations:
            all_violations.append((fpath, violations))

    # Compute summary
    total = sum(len(vs) for _, vs in all_violations)
    errors = sum(1 for _, vs in all_violations for v in vs if v.severity == "error")
    warnings = sum(1 for _, vs in all_violations for v in vs if v.severity == "warning")
    files_with_violations = len(all_violations)

    if output_format == "text":
        # Print violations
        for fpath, violations in all_violations:
            for v in violations:
                print(v.format())

        # Print fix descriptions
        if fix:
            for fpath, descs in all_fix_descriptions:
                for desc in descs:
                    print(f"Fixed {fpath}: {desc}")

        # Print summary
        print(f"{total} violation(s) found: {errors} error(s), {warnings} warning(s) in {files_with_violations} file(s)")

    elif output_format == "json":
        violations_list = []
        for fpath, violations in all_violations:
            for v in violations:
                # Use OrderedDict to preserve key order
                obj = OrderedDict([
                    ("file_path", v.file_path),
                    ("line", v.line),
                    ("column", v.column),
                    ("rule_id", v.rule_id),
                    ("severity", v.severity),
                    ("message", v.message),
                ])
                violations_list.append(obj)

        summary = OrderedDict([
            ("total", total),
            ("errors", errors),
            ("warnings", warnings),
            ("files", files_with_violations),
        ])

        output = OrderedDict([
            ("violations", violations_list),
            ("summary", summary),
        ])

        print(json.dumps(output, indent=2, sort_keys=False))

        # Print fix descriptions to stderr when --fix and --format=json
        if fix:
            for fpath, descs in all_fix_descriptions:
                for desc in descs:
                    print(f"Fixed {fpath}: {desc}", file=sys.stderr)

    # Exit code
    if errors > 0:
        sys.exit(1)
    else:
        sys.exit(0)
